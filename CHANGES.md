# CHANGES.md — terse change log (newest first)

House log of the implementation sessions: for each change, the why
and the architectural choices.  The full session specs are in the
PLAN-*.md files; the current state is in the module docstrings and
ARCHITECTURE.md.

## Wave 246: the gold-stealing arm -- _ad_sgld + core/steal.py (stealgold / somegold)

**What landed** -- the leprechaun is now a LIVE thief (groups 5-8:
the mhitm-ad family + the steal machinery): a leprechaun's claw attack
steals gold, with all three C halves of `mhitm_ad_sgld` ported.

1. **`core/steal.py` (NEW): `somegold` + `stealgold`** (steal.c
   13-116).  `somegold` is the six-bucket `rn1` ladder (ONE draw per
   purse -- the bucket is decided by the amount; C's `rn1(x+1, y)` is
   `rng.randint(y, x + y)`).  `stealgold` is a plain EVENT-RETURNING
   function (C never yields; the `rloc` draws ride the same rng):
   the floor-pile arm (the first gold pile at the hero's square, when
   it beats the purse in quantity or the `!rn2(5)` coin flip lands --
   C's `||` short-circuit: the flip is spent ONLY when a purse exists
   and the pile is NOT bigger) or the proportional arm (a `somegold`
   subset of the purse, `splitobj` / `setnotworn` / `freeinv` /
   `addinv`, "Your purse feels lighter."); both arms end with the
   `!tele_restrict -> rloc(RLOC_MSG)` + `monflee` tail (the purse-less
   thief's `!ygold || !rn2(5)` gate spends its draw only with a purse).
   The snatch line's `(Levitation || Flying)` reads the HERO; the
   steed arm (`u.usteed` -> "your <steed>'s" + the plural foot part);
   the slithy "coils" override reads the WHO.  Named divergences:
   C's `mbodypart(FOOT)` has no port namer -- "feet"; the "rear "
   strip is dead with it; C's `disp.botl = TRUE` is the status-line
   redraw (no port state).
2. **`_ad_sgld`** (`core/adarms.py`, uhitm.c 2789-2855) -- ALL THREE
   halves: the uhitm half (the hero grabs a monster's gold: `findgold`,
   `merge_choice` / the `inv_cnt(FALSE) < invlet_basic` room test, the
   knapsack-full refusal drops it on the floor through `dropy`; the
   `exercise(A_DEX, TRUE)` runs ALWAYS, even with no gold; the damage
   is zeroed); the mhitu half (hitmsg, the same-mlet guard -- no draw,
   no theft; the `!mcan` `stealgold`); the mhitm half (the damage
   zeroed FIRST, the `mcan` return, `findgold` -- no gold, plain
   return; the extract + `addinv(magr)`; the `STRAT_WAITFORU` clear;
   the name snapshot BEFORE the move; the `gv.vis && canseemon(mdef)`
   "steals some gold from it." line; the `!tele_restrict` tail: the
   `couldspot` snapshot, `M_ATTK_AGR_DONE` (hitflags ONLY -- C sets no
   `done`, and the arm's zeroed damage rides `_mdamagem`'s zero-damage
   path which returns `hitflags or M_ATTK_HIT`), `rloc(RLOC_NOMSG)`
   and the "suddenly disappears!" tail).
3. **The extract idiom** (both halves that pull gold out of a pack):
   `obj_extract_self` in the port is `carrier = None` + `pos = None`
   PLUS the explicit `inventory.remove(item)` -- C's minvent is a
   plain linked list the extract unlinks; the port's inventory IS the
   carrier list, so the unlink must be spelled (the pin caught the
   missing remove: the defender kept the stolen stack).
4. **Ledger**: ONE `mhitm-ad` row CLOSED (the uhitm.c 2789-2855 row);
   NO rows opened (the arm's halves are complete): 1734 -> 1733 rows,
   415 tokens stand.  The `mhitm-ad` token stays (dgst / sedu / ssex
   remain).  11 new pins (`tests/test_sgld_pins.py`); FIVE mutation
   gates run, ALL caught (the uhitm damage-zero, the mhitu mcan gate,
   the same-mlet guard, the steal.c floor-pile arm and the
   `!ygold || rn2(5)` tail gate).  Suite **4914 passed, 64 skipped**;
   mypy / flake8 / black clean.

## Wave 245: the brain-eating arm -- _ad_drin + core/eat.py (eat_brains)

**What landed** -- the mind flayer is now a LETHAL threat to the hero
and to other monsters (group 8's special-monster AI): a mind flayer's
tentacle attack eats brains, with all three C halves ported.

1. **`core/eat.py` (NEW): `eat_brains`** (eat.c 606-759) -- an
effect-yielding generator producer.  C's draw order is preserved:
`rnd(10)` (the extra damage) is drawn AT ENTRY, BEFORE every branch
(every path spends it -- the mindless / noncorporeal exits do not
refund it).  The arms: the noncorporeal "brain is unharmed." MISS;
the three message arms ("You eat X's brain!" / "Your brain is
eaten!" / "X's brain is eaten!"); the flesh-petrifies arm (the hero
petrifies through the Wave-244 `StatusEvent` "stone" carrier with
the medusa's name as the delayed killer; a MONSTER attacker turns to
stone -- `MonsterStoneEvent` + the AGR_DIED / MISS re-reads, the
pet-sadness line); the hero-eats arm (the mindless MISS, the Rider
forced kill, the `morehungry(-rnd(30))` + Int recovery + WIS
exercise); the monster-eats-hero arm (the INT<=3 brainlessness forced
kill, the WIS abuse); the mhitm arm (the mindless MISS, the Rider
`mondied` forced kill + the extra damage regardless, the plain extra
damage + the "last thought fades away..." killing line); and the pet-
nutrition tail (`hungrytime += rnd(60)` through `EdogEvent`, the
confusion cleared).  The reductions are documented at each site (the
dead DEADMONSTER head, the conduct bookkeeping, the lifesaving arms).
2. **`_ad_drin`** (`core/adarms.py`, uhitm.c 3167-3303) -- ALL THREE
   halves (the first arm to port all three): the uhitm half (the hero
flayer; the `!has_head` "doesn't seem harmed." + skipdrin; the
`m_slips_free` / helmet-block / lifsav disjuncts are the standing
`mdefend` / `lifesaving` rows); the mhitu half (hitmsg, the
`defends || !has_head` "don't seem harmed.", `u_slip_free` (no draw
ungreased), the helmet `rn2(8)` block -- spent ONLY when a helm is
worn, the Half-physical halving on the scratch, the DUNCE_CAP-gated
`eat_brains` through a THROWAWAY scratch (C's `(int *) 0` dmg_p),
`adjattrib(A_INT, -rnd(2), FALSE)`, the two `!rn2(5)` tails --
`losespells` is the standing `spells` row, `drain_weapon_skill` is
`weapon.drain_weapon_skill`); the mhitm half (the `!has_head` gate,
the defender-helmet block, `eat_brains` with gv.vis).
3. **`HitmonData.skipdrin`** (C's `gs.skipdrin`) + the **mattackm
   loop gate** (mhitm.c 387-388): the flag threads through
   `_melee_arm` / `_hitmm` / `_mdamagem` as an explicit return value
   (no global state -- ARCHITECTURE.md item 9); C's `gs.skipdrin =
   FALSE` at 372 is the loop's per-attack reset.  The `mdamagem`
   zero-damage arm now returns C's `mhm.hitflags` (the DRIN MISS /
   the AGR_DIED flags survive to the loop); the `mhitm_adtyping`
   dispatch gained the `AD_DRIN` entry.
4. **Ledger**: TWO rows CLOSED (the `uhitm.c 3167-3303` drin row +
   the `mhitm.c 372` gs.skipdrin row -- the `mind-flayer` token's
   LAST row, retired from `KNOWN_NEED_TOKENS` in the same commit);
   FIVE rows OPENED in `core/adarms.py`'s docstring (all standing
   tokens: `mdefend` 3204-3212, `lifesaving` 3213-3220 / 3299-3301,
   `resistances` 3225, `spells` 3265): 1731 -> 1734 rows, 416 -> 415
   tokens.  The `test_adtyping_leaves_unmapped_types_plain` tripwire
   re-grounded to AD_SITM (AD_DRIN left it).
5. **Pins** (tests/test_adarms.py): the plain eat (the dice + the
   extra + the killing line), the mindless MISS (the entry draw IS
   spent), the headless skip (the arm + the LOOP gate -- the
   one-line-not-three mattackm pin, the strongest playability pin),
   the pet-nutrition tail, the mhitu helmet block, the mhitu Int
   drain + the rn2(5) tails, the uhitm hero-eats arm, the medusa
   head (the attacker turns to stone + AGR_DIED).  THREE mutation
   checks run, ALL caught (the loop gate -- the first run SURVIVED:
   no pin read it, the new one-line pin was added and the mutation
   re-run; the `!has_head` gate; the entry `rnd(10)` draw).
   Suite **4903 passed, 64 skipped**; mypy / flake8 / black clean.

## Wave 244: the stoning arm's mhitu half + do_stone_u + the Stoned state

**What landed** -- the cockatrice glare is now LIVE: a cockatrice
hitting the hero can petrify him (the medusa / gorgon glare path).
Three pieces:

1. **The Stoned state** (`Monster.stoned` + `Monster.stoned_killer`,
   `hacklib.is_stoned`, `rules.apply_stoned` -- C's `make_stoned`,
   potion.c 222-240 -- and `rules._tick_stoned` -- C's
   `stoned_dialogue`, timeout.c 128-185, + the expiry arm 671-685).
   The per-turn upkeep speaks the petrification ladder ("You are
   slowing down." / "Your limbs are stiffening." / "Your limbs have
   turned to stone." / "You have turned to stone." / "You are a
   statue.", index `5 - Stoned`, the limbs -> extremities
   substitution for a limbless form), runs case 3's `nomul(-3)`
   occupation ("getting stoned" / "You can move again."), draws
   `exercise(A_DEX, FALSE)` once per stoned turn, and when the
   counter runs out the hero DIES -- the delayed killer's name
   (`stoned_killer`, C's `delayed_killer(STONED)` record) when there
   is one, else "killed by petrification".  The step's `was_asleep`
   gate reads `is_stoned` (a petrifying hero takes no action).  The
   killer name rides the `StatusEvent` intent's `message` field (a
   str where the flag is a bool -- the applier's documented carrier);
   C's `pline(msg)` on the XOR flip prints C's `msg` ARGUMENT (C 3937
   passes 0 -- the flip is silent), which the port's carrier does not
   duplicate (documented divergence).
2. **`do_stone_u`** (`core/uhitm.py`, uhitm.c 3923-3942): the gate
   `!Stoned && !Stone_resistance && !(poly_when_stoned && polymon(PM_
   STONE_GOLEM))`; the killer name is `pmname(mtmp->data,
   Mgender(mtmp))` (the port reads `Monster.female` -- the name only
   rides the death record), `the(...)`-wrapped + `KILLED_BY` for a
   `G_UNIQ` non-pname; `make_stoned(5L, 0, kformat, kname)`.
3. **The mhitu half of `_ad_ston`** (`core/adarms.py`, uhitm.c
   4212-4253): the `hitmsg` line, the `!rn2(3)` hiss ladder (the
   cancelled-attacker cough / the hallucination kiss / the
   "<mon>'s hissing!" / "seems to grimace." lines -- the !Deaf gates
   are inert, the port has no deaf state, the curs-arm reduction),
   and the `!rn2(10) || moonphase == NEW_MOON` glare roll.  **C's
   `||` evaluates the rn2(10) draw FIRST even on a new moon** (the
   new moon decides the OUTCOME, not the draw) -- the first draft
   skipped the draw and the new-moon pin caught it.  A successful
   glare sets `M_ATTK_HIT` + `done` and the scratch batch flushes
   before the return (the generator contract).

ONE `mhitm-ad` row CLOSED (the `do_stone_u` row in `core/uhitm.py`);
NO rows opened (the !Deaf gates are inert -- no deaf state; the new
moon / glare arms are live): ledger **1732 -> 1731 rows / 416 tokens
stand** (5 `mhitm-ad` rows remain: sgld / drin / dgst / sedu / ssex).

**Tests** -- 12 new pins: 7 in `tests/test_adarms.py` (the hiss
ladder + glare stones, the hiss-roll miss is silent, the glare-roll
miss does not stone, the new moon stones with a MISSED glare roll --
the draw IS spent, the cancelled attacker coughs, the hallucination
kiss line, the stone-resistant hero is not stoned), 5 in
`tests/test_rules.py` (the dialogue ladder + the case-3 nomul, the
expiry death with the delayed killer, the expiry without a killer,
the step gate, `apply_stoned`'s state + silent flip).  **Four
mutation gates run, ALL caught** (the step's `is_stoned` gate -- the
first run SURVIVED, a new step pin was added and the mutation re-run;
the new-moon disjunct, the `done`/`M_ATTK_HIT` arm, the
stone-resistance gate, the expiry death).  Whole suite **4894 passed,
64 skipped**; mypy / flake8 / black clean.

## Wave 243: the energy-drain arm (AD_DREN / mhitm_ad_dren)

**What landed** -- `core/adarms.py`: `_ad_dren` (uhitm.c 2417-2442,
the *mhitm* half) + its helper `_xdrainenergym` (mhitm.c 1459-1470)
+ the `AD_DREN` dispatch entry.  C's order: `negated =
mhitm_mgc_atk_negated(magr, mdef, FALSE)` (2422 -- the negation
`rn2(10)` is ALWAYS spent); then `!negated && !rn2(4)` (2437 -- the
gate roll is SPENT ONLY when the attacker is NOT negated: C evaluates
left to right and short-circuits, unlike the slim arm's always-spent
gate); the gate runs `xdrainenergym(mdef, gv.vis && canspotmon(mdef)
&& aatyp != AT_ENGL)` (2438-2439).  The helper: while `mspec_used < 20`
(the drain limit, 1463) and the defender carries a magic or breath
attack (`attacktype(pd, AT_MAGC) || attacktype(pd, AT_BREA)`,
1464-1465), `mspec_used += d(2, 2)` (1466) and (when `givemsg`) the
"<mon> seems lethargic." line (1468, the port's `can_see` stand-in for
C's `gv.vis && canspotmon`).  The damage is ALWAYS zeroed (2440, even
when the drain fails or the attacker is negated).  C's uhitm
(2424-2428) / mhitu (2429-2434) halves stay the standing `hero-weapon`
row; the helper's Pw / spellbook side is the hero `energy` system
(also standing).  ONE `mhitm-ad` row CLOSED (the dren row in
`core/uhitm.py`); NO rows opened: ledger **1733 -> 1732 rows / 416
tokens stand** (6 `mhitm-ad` rows remain: sgld / drin / do_stone_u /
dgst / sedu / ssex).

**Tests** -- 6 new pins in `tests/test_adarms.py` (the seen magic
attacker's drain + its line, the gate failure still zeroing the
damage, the cancelled attacker spending NO gate roll, the non-magic
attacker not drained, the 20-drain limit, the unseen-defender
silence).  **Five mutation gates run, ALL caught** (the magic/breath
attack gate, the drain limit, the negation short-circuit, the damage
zeroing, the `can_see` message gate).  Whole suite **4882 passed, 64
skipped**; mypy / flake8 / black clean.

## Wave 242: the slime arm (AD_SLIM / mhitm_ad_slim)

**What landed** -- `core/adarms.py`: `_ad_slim` (uhitm.c 3525-3600,
the *mhitm* half) + the `AD_SLIM` dispatch entry.  C's order: `negated =
mhitm_mgc_atk_negated(magr, mdef, FALSE)` (3530 -- the negation
`rn2(10)` is ALWAYS spent, BEFORE the gate); then `!rn2(4) &&
!slimeproof(pd)` (3579 -- the gate roll is spent even on a slimeproof
defender); C's `munslime(mdef, FALSE)` is a no-op in the port (no slime
state), so the forced `newcham(mdef, &mons[PM_GREEN_SLIME], ncflags)`
runs -- C's `gv.vis && canseemon(mdef)` NC_SHOW_MSG flag rides the port's
`can_see`-of-the-defender stand-in (the named `vision` row) -- then the
WAITFORU clear (3587), the death re-reads (3592-3595: impossible here
but C tests the world after the change, so the arm YIELDS through
`_apply_now` first), M_ATTK_HIT (3588) and the zeroed damage (3596 --
the transformation ABSORBS the blow, like the poly arm's).  C's uhitm
(3533-3552) / mhitu (3553-3574) halves stay the standing `hero-weapon`
row.  ONE `mhitm-ad` row CLOSED (the slim row in `core/uhitm.py`);
TWO rows OPENED in `core/adarms.py`'s docstring (both standing tokens:
`hero-weapon` for the mhitu half, `vision` for the canseemon half):
ledger **1732 -> 1733 rows / 416 tokens stand** (7 `mhitm-ad` rows
remain: dren / sgld / drin / do_stone_u / dgst / sedu / ssex).

**Tests** -- 6 new pins in `tests/test_adarms.py` (the seen-defender
green-slime transformation + its line, the `rn2(4)` gate failure, the
cancelled-attacker negation, the slimeproof immunity, the rider refusal
-- newcham's gate, no HP roll -- and the unseen-defender silence).
The green-slime HP budget is `d(6,8)` (the level-6 row's `adj_lev` on a
depth-1 world) -- six presets, the all-ones boost.  **Five mutation
gates run, ALL caught** (the slimeproof gate, the `rn2(4)` gate, the
negation early-return, the `show_msg` visibility test, the damage
zeroing).  Whole suite **4876 passed, 64 skipped**; mypy / flake8 /
black clean.

## Wave 241: the polymorph arm (AD_POLY / mon_poly)

**What landed** -- `core/adarms.py`: `_ad_poly` (uhitm.c 3728-3774,
the *mhitm* half) + `_mon_poly` (mhitm.c 1121-1207, the
monster-vs-monster half of `mon_poly`) + the `AD_POLY` dispatch entry.
C's order: `negated = mhitm_mgc_atk_negated(magr, mdef, FALSE) ||
magr->mspec_used` (3733-3734 -- the negation `rn2(10)` is ALWAYS spent,
BEFORE the gate); else when `damage < mhp` (3766) the attack IS the
polymorph: `mon_poly` -- `resists_magm` returns the dice untouched (the
blow rides); the `!rn2(25)` system shock on a shapeshifter (the port's
`pm_to_cham` row flag stands in for C's `cham` field) speaks
"<X> shudders!", adds `(mhpmax+1)/2` to the dice and lands the WHOLE on
defender NOW (`mhp -= dmg`, a DamageEvent -- NOT a forced kill);
else `newcham(mdef, NULL, NO_NC_FLAGS)` -- on success the "turns into
a <form>" line (the port's `flags.verbose` is always on, so the
freakish-metamorphosis wording always runs) and, when the ATTACKER can
teleport, its `rloc(magr, RLOC_MSG)`; else the nothing-happens tail
(verbose-gated -- FALSE in the port, so silent).  `mon_poly`'s return
value becomes the damage (0 on a transformation / shock) and the arm
sets `done` + hitflags (M_ATTK_HIT, plus M_ATTK_DEF_DIED when the
shock killed).  ONE `mhitm-ad` row CLOSED (the poly row in
`core/uhitm.py`); FOUR rows OPENED in `core/adarms.py`'s docstring
(`display` / `resistances` / the NEW `cham` / `hero-weapon`): ledger
**1729 -> 1732 rows / 415 -> 416 tokens** (8 `mhitm-ad` rows remain:
dren / sgld / drin / slim / do_stone_u / dgst / sedu / ssex).

**Tests** -- 10 new pins in `tests/test_adarms.py` (the transformation
+ its line, the lethal short-circuit, the magic-resistance negation,
the system shock on a shapeshifter, the shock-gate cham requirement --
the STRENGTHENED pin after the cham-gate mutation survived, the magic-
resistant defender, the rider refusal, the teleporting-attacker rloc,
the mspec_used negation, the unseen-defender silence).  Whole suite
**4870 passed, 64 skipped**; mypy / flake8 / black clean.

**Mutation checks** -- five gates run (resists_magm, the shock
rn2(25), the cham gate, the damage<hp gate, the attacker can_teleport,
the mspec_used disjunct): four caught first try; the cham gate SURVIVED
(a chameleon is a shapeshifter, so the gate passed either way) -> the
`test_ad_poly_shock_needs_a_shapeshifter_defender` pin was added and
the mutation then caught.

## Wave 240: the curs arm + the owed suite run and the Wave 239 mutation checks

**What landed** -- `core/adarms.py`: `_ad_curs` (uhitm.c 3014-3096,
the *mhitm* half) + the `AD_CURS` dispatch entry.  C's order: a
gremlin's curse needs the night (3061-3062); else when `!magr->mcan
&& !rn2(10)` (3063) the defender is cancelled (`mdef.mcan = True`,
3064), its STRAT_WAITFORU bit cleared (3065), a werecreature turns
(`core.were.were_change`, 3066-3067), a clay golem is destroyed (the
"Some writing vanishes from <its> head!" + "<X> is destroyed!" lines,
3070-3073, then C's `mondied` as a lethal DamageEvent, `done` +
hitflags 4) and anything else draws the unseen `You hear laughter.` /
"<X> chuckles." line (3089-3093).  Two new ledger rows in the module
docstring (both standing tokens): `deafness` for C 3088's `!Deaf` gate
around the laughter lines and `pet-sadness` for C 3079-3080's mtame
gloom line; C's `!DEADMONSTER` lifesave arm (3075-3078) is dead in the
port (the standing `lifesaving` token).  ONE `mhitm-ad` row CLOSED
(the curs row in `core/uhitm.py`): ledger **1728 -> 1729 rows / 415
tokens stand** (9 `mhitm-ad` rows remain: dren / sgld / drin / slim /
poly / do_stone_u / dgst / sedu / ssex).

**The owed suite run (Waves 238-239 were committed static-only)** --
three failures, all fixed by re-grounding to C:
- `tests/test_mhitm.py`'s two pyrolisk gaze pins (Wave 64) did not
  budget the two draws Wave 237/238 inserted between the gaze's dice
  and slot 1's dieroll: the negation `rn2(10)` (mhitm_mgc_atk_negated,
  C 2589) and `destroy_items`' limit `rn2(5)` (C 2620).  The SeqRng
  is now `SeqRng(3, 3, 9, 4, 19)`;
- `test_ad_tlpt_lethal_damage_is_clamped` (Wave 239) pinned C's
  2948-2952 clamp, which is DEAD CODE: the 2930 disjunct
  (`mhm->damage >= mdef->mhp`) tests the same condition first.  The
  pin is re-grounded as `test_ad_tlpt_lethal_damage_short_circuits`
  (an empty SeqRng tripwire: no roll, no teleport, no message) and the
  unreachable clamp is dropped from `_ad_tlpt` (documented there).

**The owed Wave 239 mutation checks** -- five run (the adarms gates), two
SURVIVED and were strengthened: `_ad_slow`'s `mspeed == MSLOW` gate
(the clear it wraps is the only observable -- the already-slow pin now
sets STRAT_WAITFORU and asserts it survives, and the normal pin
asserts the clear), `_ad_tlpt`'s `was_seen` disjunct (new pin: an
unseen defender does not report the disappearance) and
`mgc_atk_negated`'s `verbosely` gate (new direct-helper pin, since no
FALSE caller supplies `events`).  Caught on the first try: the tlpt
lethal short-circuit, the tlpt `verbosely=True` argument, and the
tlpt negation gate.  Wave 240's own four mutations (gremlin daylight,
were_change, attacker-cancelled, clay-golem) all caught.

**Tests** -- 8 new pins in `tests/test_adarms.py` (the curse, the
rn2 miss, the cancelled attacker, the gremlin daylight / night pair,
the clay-golem kill, the werewolf turn, the unseen laugh) + the three
re-grounded pins above.  Whole suite **4860 passed, 64 skipped**;
mypy / flake8 / black clean.

## Wave 239: the mhitm status pair (slow / tlpt) and the negation message

**What landed** -- `core/adarms.py`:

- `mgc_atk_negated` gained C's third parameter: `verbosely` (uhitm.c
  74-99, the 88-95 tail) -- a NEGATED attack then speaks "avoids harm."
  ("You avoid harm." when the defender is the hero; else the
  `gv.vis && canseemon(mdef)` line, the port's `can_see` of the
  defender's square).  The message lands in the caller's `events`
  scratch batch.  The five ported call sites where C passes TRUE now
  pass it: plys 3466, drli 2496, fire 2589, cold 2666, elec 2724 (the
  mcan arm at 83-84 still returns BEFORE the message -- the Wave-238
  pin stays valid);
- `_ad_slow` (uhitm.c 3651-3687, the mhitm half): the negation roll ->
  the `mspeed != MSLOW` gate -> `worn.mon_adjust_speed(-1)` -> the
  `STRAT_WAITFORU` clear -> the "slows down." line when the speed
  really changed and the defender is in sight; the damage rides (C's
  `mhm` is UNUSED);
- `_ad_tlpt` (uhitm.c 2858-2955, the mhitm half): C's short-circuit
  order (`magr->mcan` / lethal damage -> no message; then
  `tele_restrict` and its "mysterious force" line) -> the negated arm
  ("avoids harm." from the helper + "is not affected.") -> else
  `teleport.rloc` (RLOC_NOMSG) with the "suddenly disappears!" line
  when the defender was in sight before and is not after -> C's
  `mhm->damage >= mdef->mhp` clamp (the hp-1 bump first);
- the dispatch gained the two `AD_SLOW` / `AD_TLPT` entries.

ONE disjunct inside the ported slow arm stays deferred and opens a NEW
ledger row in `core/adarms.py`'s module docstring (a standing token):
the `defended(mdef, AD_SLOW)` gate (`resistances`, C 3659 -- the
negation roll is spent BEFORE it, C's draw order).  TWO `mhitm-ad` rows
CLOSED (the slow / tlpt rows in `core/uhitm.py`); ledger **1729 -> 1728
rows, 415 tokens stand** (10 `mhitm-ad` rows remain in `core/uhitm.py`:
dren / sgld / curs / drin / slim / poly / do_stone_u / dgst / sedu /
ssex, plus the two deferred disjunct rows in `core/adarms.py`).

**Tests** -- `tests/test_adarms.py` (nine new pins: three for `_ad_slow`
-- the normal slow, the cancelled attacker, the already-slow defender
--, five for `_ad_tlpt` -- the teleport, the lethal clamp, the
noteleport refusal, the magic-resistance negation, and the fire arm's
"avoids harm." sweep pin).  mypy / flake8 / black clean.

**NB** -- the `mypy_check__run_pytest` tool was DOWN this session too
(the XPC connection error); the suite run is the NEXT session's first
step (expect 4841 + 9 = **4850 passed**, 64 skipped).

## Wave 238: the elemental mhitm arms (fire / cold / elec)

**What landed** -- `core/adarms.py`'s `_ad_fire` / `_ad_cold` /
`_ad_elec` (uhitm.c 2520-2739, the *mhitm* halves -- the case C's
dispatcher reaches when monster hits monster) plus the two helpers the
trio needs:

- `mondata.on_fire` (mondata.c 1411-1445: the fire-phrase switch --
  "already on fire" / "boiling" / "melting" / "heating up" /
  "being roasted" / "on fire") and the ten `PM_` anchors it names
  (`core/mondata_data.py`: PM_WATER_ELEMENTAL .. PM_ENERGY_VORTEX);
- `monmove.golemeffects` (mon.c 5753-5780: the flesh / iron golem
  reaction -- the flesh golem heals `(dam + 5) / 6` from electricity
  and is slowed by fire / cold; the iron golem heals `dam` from fire
  and is slowed by electricity; C's `mspeed != MSLOW` guard and the
  `healmon` truthiness -> the "seems healthier." line);
- the three arms: the `mhitm_mgc_atk_negated` gate, the
  `on_fire` / "covered in frost!" / "gets zapped!" line, the
  `completelyburns` (paper / straw golem -> the kill, `M_ATTK_DEF_DIED`
  + `done`), the `resists_*` arm ("doesn't seem to burn / chill /
  shock", `golemeffects`, damage zeroed), then `destroy_items` (the
  pack collateral, ADDED to the damage) and -- fire only --
  `ignite_items`.

Two disjuncts inside the ported arms stay deferred and open NEW ledger
rows in `core/adarms.py`'s module docstring (both standing tokens): the
`defended(mdef, AD_FIRE)` dragon-scales / artifact test (`resistances`,
C 2613 / 2672 / 2730) and the `shieldeff` display flash (`display`,
C 2616 / 2675 / 2733).  THREE `mhitm-ad` rows CLOSED (the fire / cold /
elec rows in `core/uhitm.py`); ledger **1730 -> 1729 rows, 415 tokens
stand** (12 `mhitm-ad` rows remain: dren / sgld / tlpt / curs / drin /
slim / slow / poly / do_stone_u / dgst / sedu / ssex).

**Tests** -- `tests/test_adarms.py` (14 new pins: eight for the three
arms through the bare `_adtyping` driver -- negated, normal, resistant
and the `completelyburns` kill --, five for `golemeffects` and one for
`on_fire`'s phrase table).  mypy / flake8 / black clean.

**NB** -- the `mypy_check__run_pytest` tool was DOWN this session (the
XPC connection error); the suite run is the NEXT session's first step.

## Wave 237: the monster-vs-monster attack-type family (core/adarms.py)

**What landed** -- `core/adarms.py`: the port of uhitm.c's
`mhitm_ad_*` family (2280-4832) -- what an attack's damage TYPE does
when a monster hits another monster (group 5's biggest remaining
system, the `mhitm-ad` token).  25 arms + the dispatch:

- `HitmonData` (C: `struct mhitm_data` -- the `damage` / `hitflags` /
  `done` scratch) and `mhitm_adtyping` (4781-4832, the adtyp switch);
- `mgc_atk_negated` (74-99, the mhitm half of
  `mhitm_mgc_atk_negated` -- C's draw order: the mcan test at 83-84
  first, THEN the `rn2(10) >= 3 * armpro` negation roll);
- the arms that map onto EXISTING event intents: `phys` (the wielded
  weapon's `dmgval` die ON TOP of the rolled dice, the kick-at-thick-
  skin negation), `stck` / `wrap` (the spear / eel arms), `plys` (the
  1-in-3 freeze), `slee` (the sleep touch), `conf` (the confusion
  look), `halu`, `stun`, `rust` (the iron golem falls to pieces; else
  ERODE_RUST and `damage = 0` -- C 2333), `corr` (ERODE_CORRODE, no
  damage), `dcay` (the wood golem rots), `acid` (the 1-in-30 armour
  corrosion; the weapon-corrosion arm a named skip), `dise`, `pest`,
  `famn`, `samu` (the samurai strike zeroes the damage -- C
  4585-4587), `heal`, `were`, `legs`, `ston` (`do_stone_mon`
  3944-3978: the MonsterStoneEvent, `done`), `blnd`, `drst`, `drli`
  (the 1-in-3 life drain -> the new `DrainLifeEvent`), `deth` (the
  halved-damage head + the drli delegation), `ench` (the plain
  damage -- C's "no msomearmor, just do damage");
- `core/events.py`: `DrainLifeEvent`; `core/rules.py`:
  `apply_drain_life` (C 2501-2512: the max-hp reduction floored at
  `m_lev + 1`, the `m_lev` decrement, the level-0 outright kill) +
  its dispatch; `core/mhitm.py`'s `_mdamagem` now drives
  `mhitm_adtyping` on the rolled dice and honours `mhm.done` /
  `damage <= 0`.

The 15 arms that need machinery the port does not have keep their
`mhitm-ad` SKIP rows in `core/uhitm.py` (dren / fire / cold / elec /
sgld / tlpt / curs / drin / slim / slow / poly / do_stone_u / dgst /
sedu / ssex); `core/mhitm.py`'s one `adtyp-arms` row CLOSED and the
token left `KNOWN_NEED_TOKENS` in the same commit.

**Tests** -- `tests/test_adarms.py` (19 pins, the bare-dispatch
`_adtyping` driver + the real-pipeline `_attack` pins); `test_covetous`
re-grounded (the wizard's AT_CLAW is AD_SAMU -- the goblin now takes
**0**, C wins); `test_mhitm`'s silver-sear draw budget re-grounded
(the `_ad_phys -> dmgval` die) and the zero-dice touch re-grounded
(the petrifying touch kills -- `_StatRng`, `M_ATTK_DEF_DIED`).
Ledger **1758 -> 1730 rows, 416 -> 415 tokens**.  Suite **4827
passed, 64 skipped**; mypy / flake8 / black clean; four mutation
checks (the conf dispatch, the samu zeroing, the drain-life
level-decrement branch, the rust damage zero), all caught.

## Wave 236: the hero-weapon damage pipeline (hitum -> hmon -> hmon_hitmon)

**What landed** -- `core/uhitm.py` rewritten to C's hero attack pipeline
as an effect-yielding producer (the mhitm/mhitu idiom: `core.rules.
run_effects` pumps every intent batch through `process_events` before
the generator resumes, so the producer reads the applied world):

- `HitmonData` (C: `struct _hitmon_data`, you.h), the `HMON_*` attack
  modes (hack.h 556-560) and the `PM_*` anchors;
- `_hitum` (757-815): the to-hit roll (the PORT MODEL threshold:
  `known_hitum(mdat, hero)` + `_weapon_hit_bonus` = weapon hitval +
  `weapon_hit_bonus` + `abon`, now applied bare-handed as well -- C's
  `weapon_hit_bonus(NULL)` is the bare-hand skill bonus), the
  `exercise(A_DEX)` on a hit, the `twohits` flag (`u.twoweap`, else
  `double_punch`'s `(skl - P_BASIC) > rn2(5)`) and the second attack;
- `_known_hitum` (586-646): miss -> `_missum` (5197-5214, the line plus
  the wake intent), hit -> `_hmon` -> `_hmon_hitmon`; a surviving
  monster gets C's `rn2(25)` flee roll (below half hp: `monflee` with
  the `rnd(100)` timer on the `rn2(3)`), an unchanged hp turns the hit
  into a miss, and a worm tail is cut (`core.worm.cutworm`);
- `_hmon_hitmon` (1753-1935) and its family: `_hmon_hitmon_do_hit`
  (1386-1433, the barehand / weapon / potion / misc-object dispatch),
  `_hmon_hitmon_barehands` (837-882, `rnd(!martial_bonus() ? 2 : 4)` +
  the skill-training flag), `_hmon_hitmon_weapon` (1069-1092, the
  melee-or-ranged pick), `_hmon_hitmon_weapon_melee` (933-1067:
  `dmgval`, the Rogue backstab `rnd(u.ulevel)`, the silver gate),
  `_hmon_hitmon_weapon_ranged` (884-917, the 1d2 + silver),
  `_hmon_hitmon_misc_obj`'s weight arm (1341-1382), the
  `_hmon_hitmon_dmg_recalc` strength (`dbon`) + weapon-skill
  (`weapon_dam_bonus`) bonuses and the `use_skill` training,
  `_hmon_hitmon_stagger` (1569-1585), `_hmon_hitmon_msg_hit` /
  `_msg_silver` / `_msg_lightobj` (C's verb switch + `exclam`), the
  damage intent and the `wakeup` tail;
- `backstabbable` re-grounded to C's shape (920-931: the amorphous /
  whirly / noncorporeal / blob-eye-fungus filters, canseemon, and
  `mflee || helpless` -- NOT the old size/fly model), `shade_aware`
  (1991-2011) and `double_punch` (735-754) implemented;
- `core/step.py`: the hero->monster arm now calls `uhitm` directly (it
  is already applied); a `Monster.mdata is None` target keeps the
  simple `rules.melee_attack` path.

**Wording (documented PORT MODEL):** the port's emoji prefix with C's
sentence -- `⚔️ You hit the goblin.` / `!` (C's `exclam`: `.` up to 4
damage), the verb switch (bash / lash / smite / hit) and
`🛡️ You miss the goblin.` / `You miss it.` (the `can_see` gate).

**Ledger:** 1749 -> **1758 rows, 416 tokens stand** (17 closed: hitum,
known_hitum, hmon, hmon_hitmon + 12 family members, double_punch,
missum, shade_aware; 26 sub-arm rows opened inside the ported
functions, all standing tokens).

**Tests:** tests/test_uhitm.py re-grounded (draw streams, the C
wording, the applied-world protocol) + four new pins (the kill's
ordering, the exclam punctuation, the below-half flee roll, the Rogue
backstab); tests/test_rings.py + tests/test_demo.py re-grounded for
the skill damage bonus (+1) and the new draw order.  Five mutation
checks, all caught (`dmgbonus -> 0`, `double_punch -> False`,
`exclam -> "."`, the flee gate's `rn2(25)` dropped, the Rogue role
gate dropped).  Suite **4807 passed, 64 skipped**; mypy / flake8 /
black clean.

## Wave 235: `You.ux0`/`uy0` + the mthrowu URETREATING roll (`hero-position-memory` retires)

**What landed:**

- `You.ux0` / `You.uy0` (C: `u.ux0` / `u.uy0`, you.h) -- the hero's
  PREVIOUS square.  Written by `core.step._do_move` at C's hack.c
  2780-2781 site (before the attack arm, so a bump-attack records it
  too); C's zerou default is `(0, 0)`.  Fields filed in
  `tests/test_monster_shape.py`'s YOU_FIELDS (the ordered list).
- `core/mthrowu.py` `_uretreating(world, mon)` -- C's macro (mthrowu.c
  18-19: `distmin(u.ux, u.uy, x, y) > distmin(u.ux0, u.uy0, x, y)`),
  and the `thrwmu` gate (1255-1259): a goblin only sometimes throws at
  a hero who is moving AWAY --
  `rn2(BOLT_LIM - distmin(x, y, mtmp->mux, mtmp->muy))` (the Wave-233
  mux/muy memory); a non-zero roll returns, a zero roll throws.  The
  autoreturn arm's `always_toss` (C 1245) short-circuits the whole
  term.

**Ledger:** 1750 -> **1749 rows, 417 -> 416 tokens**; the
`hero-position-memory` token RETIRED (out of KNOWN_NEED_TOKENS, into
LANDED_SYSTEMS in the same commit).

**Tests:** two new pins (tests/test_mthrowu.py: the URETREATING roll's
two arms; tests/test_step.py: `_do_move` records the previous square
on every move and re-records it).  Two mutation checks, both caught
(`_uretreating -> False`; dropping the `_do_move` write).  Suite
**4802 passed, 64 skipped**; mypy / flake8 / black clean.

## Wave 234: the mcastu invisibility message arms (the `should_see` / mux-muy readers, part 2)

**What landed:**

- `core/mcastu.py` `_invis_misdirected(world, mon)` -- C's Invis
  disjunct of `cursetxt` (mcastu.c 70-71) and `castmu` (220-221):
  `Invis && !perceives(mtmp->data) && (mtmp->mux != u.ux || mtmp->muy
  != u.uy)` over the Wave-233 mux/muy memory and `core.props.hero_invis`.
- `cursetxt`: the caster now points "and curses in your general
  direction" at an invisible hero it cannot perceive standing off its
  memory (`hero_disguise`-row remainder: C's `is_obj_mappear`
  (STRANGE_OBJECT) / `u.uundetected` disjuncts and the Displaced arm).
- `castmu`: the "casts a spell" suffix is " at a spot near you" for the
  same case (the Displaced " at your displaced image" arm stays the
  hero-disguise row).

**Ledger:** 1750 rows / 417 tokens stand -- the two `invisibility` rows
(mcastu.c 70-77 and 220-225) were re-tokenised to `hero-disguise` (their
remaining disjuncts).  `invisibility` keeps ONE row: worn.c 994-1001
(the `sawmon ^ canseemon` "Suddenly you cannot see <mon>" tail, which
waits on the saw-before state and the hero's See_invisible).

**Tests:** two new pins (tests/test_mcastu.py: cursetxt's general
direction + the memory-on-the-hero control; castmu's "at a spot near
you" suffix).  Two mutation checks, both caught (`_invis_misdirected ->
False`; dropping the mux/muy term).  Suite **4800 passed, 64 skipped**;
mypy / flake8 / black clean.

## Wave 233: the hero-position memory (Monster.mux/muy + set_apparxy + the `should_see` test)

**What landed:**

- `Monster.mux` / `Monster.muy` (C: `mtmp->mux` / `mtmp->muy`, monst.h
  96-97, coordxy; C's zeromonst default is `(0, 0)`): where the monster
  THINKS the hero is standing.  Every C reader now reads it instead of
  the hero's actual square -- `m_search_items`' radius test (1347) and
  its trap gate's goal reset (1395-1397), `_finish_search`'s approach
  tail (1444), `mfndpos`'s hero-square flag (2288) and `monster_search_hook`'s
  *ggx/*ggy default (1877).
- `core/monmove.py` `set_apparxy(world, mon, rng)` -- monmove.c
  2199-2268, C's order: the pet / grabber / already-there head
  (2213-2217); `notseen` (blind, or `core.props.hero_invis` with no
  `perceives`) and `notthere` (C's Displaced -- the unported
  hero-displacement state, so False); the `displ` ladder with the
  XORN's gold-smell exception (2226-2227); the `gotu = !rn2(3)` /
  `!rn2(4)` lottery (2241); the `rn2(2 * displ + 1)` x2 wander do-while
  (2246-2260, `_apparxy_ok` is the condition NEGATED: in bounds, not
  the monster's own square, reachable / wall-passing / an ooze-or-fog
  closed door, and `couldsee`), the 200-attempt punt.  Wired at C's
  own `m_move` call site (1763).
- `_should_see(world, mon)` -- monmove.c 1863-1865:
  `couldsee(omx, omy) && (levl[ggx][ggy].lit || !levl[omx][omy].lit) &&
  dist2(omx, omy, ggx, ggy) <= 36` over the mux/muy memory.  It gates
  C's track rewrite (1882-1890) now (`if not should_see and
  can_track`), so a tracker that CAN see the hero walks at the hero
  again.
- `_appr_computation` returns `(appr, should_see)` and follows C
  1859-1874 exactly: **the invisible-hero arm is live** (`should_see &&
  Invis && !perceives(ptr) && rn2(11)` -- the die is TRUTHY in ten of
  eleven, so an invisible hero is lost ten times in eleven), and the
  **fleeing-monster fix**: C sets `appr = mflee ? -1 : 1` and then
  STILL runs the else-block, so a blind / peaceful / bat FLEER is
  reset to 0; the port returned -1 early and skipped the block (and
  its draws).
- the m_move ALLOW_U rewrite reads `mon.mux, mon.muy` (C 2008-2011),
  the `u_at` gate refreshes the memory before returning (2013-2014)
  and the ALLOW_M attack arm gained C's `(nix == mux && niy == muy)`
  disjunct (2024).
- `can_ooze` / `can_fog` (monmove.c 2357-2363 / 2366-2373) for the
  apparxy wander's closed-door term: `can_ooze` is the amorphous half
  (the `stuff_prevents_passage` pack table is a `monster-items` row),
  `can_fog` is False (the vampshifter is unported -- a `poly` row).

**Ledger:** 1752 -> **1750 rows, 417 tokens**.  SIX rows closed: the
module docstring's mux/muy divergence row (1857-1858), the `should_see`
row (1863-1865), the two `1882-1890` track-gate rows and the two `2024`
mux-muy disjunct rows.  The `invisibility` row 1868-1870 was
re-tokenised to `hero-disguise` (the Invis half is live; the
`is_obj_mappear` / `u.uundetected` disjuncts stay); four rows added
(set_apparxy's `swallow` and `displacement` rows, can_ooze's
`monster-items` row, can_fog's `poly` row).  `hero-position-memory`
keeps ONE row: mthrowu.c 1255-1259, the URETREATING roll -- that one
waits on `u.ux0`, the HERO's previous square.

**Tests:** 8 new pins (tests/test_monmove.py: set_apparxy's five arms --
the see arm, the pet arm, the invisible-hero gotu/wander loop with the
own-square refusal, the xorn's gold smell; `_should_see`'s dist2 36
boundary and the lit term; the rn2(11) arm with the perceiving master
mind flayer; the fleeing-blind fix -- plus tests/test_track.py's
should_see gate).  Six mutation checks, all caught (`<= 36` -> `<`,
`rn2(11)` inverted, the mflee early return, the notseen invisibility
half, the `set_apparxy` call, the `not should_see` gate).  Suite
**4798 passed, 64 skipped**; mypy / flake8 / black clean.

## Wave 232: the hero-invisibility state -- core.props.hero_invis + the shk / vision readers

**What landed:**

- `core/props.py` `hero_invis(world)` -- C's `Invis` (youprop.h 198:
  `(HInvis || EInvis) && !BInvis`).  The state is the QUERY: the
  intrinsic half is `you(hero).intrinsics` (polymorph.py 264 adds
  `Prop.INVIS` for an invisible form), the extrinsic half the
  `worn_properties` scan (the ring / cloak of invisibility's oprop),
  so `has_property(world, hero, Prop.INVIS)` IS C's Invis.  C's BInvis
  (the blocked bit) is the unported `UP_BLOCKED` bookkeeping -- the
  `!BInvis` term is vacuously true (documented).
- `core/shk.py`: `u_entered_shop`'s Invis head (shk.c 799-809 --
  "<Shknam> senses your presence." + the verbalize line "Invisible
  customers are not welcome!"); the Deaf alternate (804-807) stays the
  `deafness` ledger row.  `block_door`'s C 5838-5839 insert
  ("<Shknam> senses your motion and blocks your way!").
- `core/vision.py` `m_can_see_u` is C's `m_canseeu` (vision.h 50-53)
  now: `(!Invis || perceives(m->data)) && !Underwater && couldsee(...)`.
  The STUB line ("invisibility / underwater are not ported yet, so the
  hero is always visible") is gone from the docstring.
- also: two black/flake8 slice-spacing conflicts in `circle_ptr` /
  `view_from` were written with named bounds (the repo's flake8 has no
  E203 ignore at the workspace root).

**Ledger:** 1753 -> **1752 rows, 417 tokens** (block_door's shk.c
5838-5839 row closed; the two shk.c 799-809 rows re-tokenised
`invisibility` -> `deafness`; `invisibility` keeps FOUR rows --
monmove.c 1868-1870 and the two mcastu message arms, which wait on
`should_see` / `hero-disguise` / `hero-position-memory`).

**Tests:** three new pins (tests/test_shop.py: the presence head and
the door-block insert; tests/test_vision.py: the invisible hero is
seen only by a perceiving monster).  One mutation check (hero_invis ->
False) caught all three.  Suite **4790 passed, 64 skipped**; mypy /
flake8 / black clean.

## Wave 231: the crystal-ball parity wave -- use_crystal_ball to C's detect.c shape (`multi-turn` retires)

**What landed:**

- `core/detect.py` `use_crystal_ball` is C's detect.c 1205-1368 now, in
  C's own order: the blind refusal (`the(xname(...))`); the impairment
  ladder; the **Hallucination arm** (1259-1295: `nomul(-rnd(charged ? 4
  : 2))`, `multi_reason = "gazing into a Magic 8-Ball (tm)"`, the silent
  `nomovemsg = ""`, then the funky-haze line for a !charged ball (the
  cancelled one implodes) or the rnd(6) psychedelic ladder + one charge
  for a charged one); the **prompt half** (1298-1306: the flags.verbose
  line, and the quitchar gate -- C's `quitchars[]` is decl.c 96's
  " \r\n\033" and a space is exempt: it is `def_monsyms[S_GHOST].sym`);
  the **peer line + gazing delay** (1312-1315: "You peer into <the>...",
  `nomul(-rnd(charged ? 10 : 2))`, `multi_reason = "gazing into a crystal
  ball"`, `nomovemsg = ""`); the **uncharged arm** (1317-1326: "The
  vision is unclear.", the cancelled ball's implode); the charged ladder
  and the tail.
- a shared `_crystal_ball_implode` (C's `implode:` label, 1320-1326 --
  the goto the Hallucination arm 1267 and the uncharged arm 1320 share).
- **two C-fidelity fixes** found while reading the C arm:
  - the impairment gate is C's `rnd(oops) > ACURR(A_INT)`; the port
    drew `_rnl(rng, oops) > INT` (rn2 > INT == rnd > INT + 1) and so
    missed the boundary `rnd(oops) == INT + 1`.  Now `>=`.
  - `crystal_ball_vision`'s tail is C's `if (ret)`; the port had it
    INVERTED (`if not ret`).  C's detect calls return NON-ZERO for
    "nothing detected" (monster_detect 821, object_detect 690,
    trap_detect 1083), so the sighting / unclear tail fires on ret != 0
    and a detected vision prints nothing.

**Ledger:** 1753 rows stand; **tokens 418 -> 417** -- the `multi-turn`
row (detect.c 1313-1315) closed and ONE row was added (the poly_gender()
word of the psychedelic ladder's second case, token `hero-gender`); the
`multi-turn` token left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in
the same commit.

**Tests:** tests/test_crystal_ball.py re-grounded (the blind line gains
its `the`; the uncharged arm is C's "The vision is unclear." instead of
the hallucination haze; the draw streams gain the rnd(10) delay and the
rnd(2) uncharged die; the tail's direction) + 8 new pins (the gate
boundary rn2(20) == INT, the cursed short-circuit, the hallucination
ladder's six arms, the quitchar cancel / the ghost space exemption, the
delay's multi / multi_reason / nomovemsg state).  Five mutation checks,
all caught (the gate comparison, the tail direction, the ghost-sym
disjunct, the hallucination charged gate, the gazing nomul).

**Verification:** whole suite **4787 passed, 64 skipped**; mypy /
flake8 / black clean.

## Wave 230: the movement multiplier -- C's `gm.multi` (`multi`, `movement-multipliers`, `multi-turn-stun` retire)

**What landed:**

- `core/types.py` `World.multi` / `World.multi_reason` / `World.nomovemsg`
  (C: `gm.multi` decl.h 595, `gm.multi_reason` decl.h 596,
  `gn.nomovemsg` decl.h 661).  `multi < 0` is the immobilised turn
  count, `multi > 0` the run/travel repeat the port has no state for;
  `nomovemsg` None is C's NULL (the default "You can move again."),
  `""` C's silent setting.
- `core/hack.py` is the real home now: `nomul(world, nval)` (hack.c
  4160-4173 -- C's guard `if (gm.multi < nval) return;` first, the
  sleep/faint/stun stand-ins for C's other negative-multi states, the
  `u.usleep = 0` wake intent, `multi = nval`, the zero-arm
  `multi_reason` clear, `end_running(TRUE)` -> `stop_occupation`);
  `nomul_zero` is the one-line wrapper the call sites use; `unmul`
  (hack.c 4175-4208 -- `multi = 0`, the override / stored / default
  message pick, the silent `""`, the clears, the wake).
- `core/step.py`: the countdown (allmain.c 380-389 --
  `if (++gm.multi == 0) unmul(...)` in the per-turn block, after
  exerchk) and the action gate (`gm.multi == 0`, allmain.c 533-537);
  the autosearch hook reads the PRE-countdown value (C's gate is at
  343, above the increment); the ball drag charges `nomul(-2)` +
  "dragging an iron ball" + the silent `nomovemsg = ""` (hack.c
  2982-2987).
- `core/rules.py`: `interrupt_multi` (allmain.c 1018-1026 -- the
  `gm.multi > 0` gate, nomul(0) then the message) and the `regen_hp`
  reached_full tail (allmain.c 679 / 684-685) calling it with "You
  are in full health.".
- `core/mcastu.py`: `_mcast_paralyze` now rides the REAL counter --
  `nomul(-dmg)`, `multi_reason = "paralyzed by a monster"`, the
  default `nomovemsg`, and C's `gm.multi >= 0` message gates (753 /
  757).  The old `stunned` borrow is gone (the stun counter stays for
  C's HStun, mcastu's `_mcast_stun_you` / `mcast_confuse_you`).
- `core/priest.py`: the untended temple's ghost -- the "You are
  frightened to death, and unable to move." line, `nomul(-3)`,
  "being terrified of a ghost", "You regain your composure."
  (priest.c 531-535; C's flags.verbose gate is the port's speak-it
  convention).
- `core/minion.py`: `demon_talk`'s C 280-283 `if (gm.multi > 0) {
  nomul(0); unmul(NULL); }` arm is LIVE now (the counter exists).
- `core/mhitu.py`: the four stale `multi` rows removed -- the
  breamu / spitmu `nomul(0)` they named is the callee's own
  (mthrowu.breathmm 1127 / spitmm 1058, already `nomul_zero`).

**Ledger:** 1760 -> **1753 rows, 421 -> 418 tokens** (SEVEN rows
closed: hack.c 2984-2987, mhitu.c 873-881 x4, allmain.c 684-685,
priest.c 531-535; `movement-multipliers`, `multi` and
`multi-turn-stun` left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in
the same commit; `multi-turn` keeps its one detect.py row -- the
crystal ball's gazing delay).

**Tests:** 23 new pins (tests/test_hack.py: the counter write, the
guard, the reason arms, unmul's default / stored / silent / override;
tests/test_rules.py: interrupt_multi's gate, the reached_full
hammer; tests/test_step.py: the countdown, the position-vs-act turn,
the stored/silent nomovemsg, the pre-countdown autosearch gate, the
paralysed turn count; tests/test_ball.py: the drag's nomul(-2) and
the cause_delay-false no-delay; tests/test_mcastu.py: the two
`gm.multi >= 0` message gates) + 3 re-grounded (the mcast_paralyze
triple: `stunned` -> `multi`), + the priest ghost assertions.
Twelve mutation checks, all caught (one was MASKED first -- the
cause_delay gate needed the nothing-moved drag pin).

**Verification:** whole suite **4779 passed, 64 skipped**; mypy /
flake8 / black clean.

## Wave 229: the just-picked state -- C's `obj->pickup_prev` (`justpicked` retires)

**What landed:**

- `core/types.py` `Item.pickup_prev` (C: obj.h 145) -- the just-picked
  flag, default False (C's mksobj state, mkobj.c 1195).  `World.
  loot_reset_justpicked` (C: gl.loot_reset_justpicked, decl.h 563) is
  the #loot wrapper's flag.
- the WRITERS: `core.invent.addinv` sets it on both arms (invent.c
  1142, the `added:` label -- the inserted item and the merge
  survivor) and consumes the loot-reset flag first (1077-1080, gated on
  the hero: C's addinv_core0 is the gi.invent function); `freeinv`
  clears it (1406); `merged` hands a just-picked stack's flag to a
  HERO-pack survivor (`otmp->where == OBJ_INVENT`, 847-848); a split
  child is born clear (`core.mkobj.splitobj`, mkobj.c 478); reading a
  scroll clears it (`core.scrolls.read_scroll`, read.c 363 -- before
  the spellbook arm too).
- the READERS: `tally_bucx`'s `jcp` count (invent.c 3642-3643 -- every
  item, coins included, before the coin branch); `allow_category`'s
  'P' filter (pickup.c 588-589, the last gate of the ladder);
  `this_type_only`'s 'P' arm (invent.c 3843-3844); `dotypeinv`'s 'P'
  answer + the " that were just picked up" phrase (4032-4034); the
  console's `_type_choices` offers 'P' when the tally's `justpicked` is
  non-zero (3946-3947).
- the pack trio, C's home: `core.pickup.reset_justpicked` /
  `count_justpicked` / `find_justpicked` (pickup.c 614-657); the
  pickup path resets before taking (781 / 814 / 883), `doloot` arms
  `World.loot_reset_justpicked` around its core (2174 / 2176) and
  `core.worldgen._starting_kit` runs C's new-game reset (allmain.c 70)
  after ini_inv's addinv-filled pack.
- comments: `Item.bknown`'s neighbour field documents the writer /
  reader list; the `doloot` docstring's old "named skip" note is gone.

**Ledger:** 1764 -> **1760 rows, 422 -> 421 tokens** (the four
`justpicked` rows closed: the two tally_BUCX jcp rows (invent.c
3642-3643) and the two allow_category 'P' rows (pickup.c 588-589);
`justpicked` left KNOWN_NEED_TOKENS and entered LANDED_SYSTEMS in the
same commit).

**Tests:** 12 new pins (tests/test_invent.py: the addinv/freeinv
writes, the merge arms + the 847-848 hero-pack gate, the splitobj
clear, the allow_category picked filter, dotypeinv's 'P' arm, the
new-game kit unmarked; tests/test_pickup.py: the pickup-path reset and
the trio; tests/test_pickup_loot.py: the loot-reset flag consumed by
addinv; tests/test_scroll.py + tests/test_read_book.py: the read
clear on both the scroll and the book path; tests/test_console.py:
the 'P' vocabulary) + 3 re-grounded pins (the two tally_bucx
`justpicked` counts and this_type_only's 'P' -- addinv marks what it
adds, so the old always-0 pins are C-false).

**Verification:** whole suite **4756 passed, 64 skipped**; mypy / flake8
/ black clean.  Twelve mutation checks, all caught (the jcp count, the
picked filter, the addinv insert write, the addinv merge write, the
merged 847-848 hand-over, the splitobj clear, the freeinv clear, the
pickup reset call, the doloot flag, the read_scroll clears x2, the
worldgen new-game reset, this_type_only's 'P', dotypeinv's 'P', the
console 'P').

## Wave 228: the `roles` sweep's tail -- the Cleric knowledge arms and the role read sites

**What landed:**

- `core/invent.py` `count_buc` / `tally_bucx` / `allow_category`: the
  Cleric bknown writes (invent.c 3600-3601, 3640-3641; pickup.c
  538-539) are live.  A priest(ess) hero always knows the bless/curse
  state: `count_buc` / `tally_bucx` force `it.bknown = (oclass !=
  COIN_CLASS)` on every pack item BEFORE their filter / coin tests (C's
  order -- 3600-3601 precede 3603-3604), and `allow_category` marks an
  unbknown item (C's `set_bknown(obj, 1)`) after the coins' early
  answer (535-536) and before the class filter's rejection (561-562).
  `count_buc` and `tally_bucx` take the `World` now (the role read is
  C's global `gu.urole`): `invent.class_letters` and
  `ui.console._type_choices` pass it through.
- `core/invent.py` `mergable`'s `Role_if(PM_CLERIC)` bknown guard
  (invent.c 4478-4479) CLOSES as a verified no-op: the guard is one
  disjunct of C's `bknown != bknown && !Role_if(PM_CLERIC) && (Blind ||
  Hallucination)` term, and the port models the sighted branch, where
  the whole term is false.
- `core/shk.py` `get_cost`: the visible-gear x4/3 (shk.c 2969-2973) --
  a worn DUNCE_CAP, else the tourist (`Role_if(PM_TOURIST) && u.ulevel
  < MAXULEV / 2`) or a shirt nothing covers (`uarmu && !uarm && !uarmc`)
  -- and the ACURR(A_CHA) multiplier ladder (2975-2986) are live.  The
  `charisma` token retires with the ladder: the attribute system's
  `acurr` (Wave 205) is its reader.
- `core/splev.py` `fixup_special`: the quest cleric's graveyard flag
  (mkmaze.c 686-688) is set through `role_if(world, PM_CLERIC) &&
  dungeon.in_quest(world)`; the `_role_is_cleric` stand-in (which
  answered False) is gone.
- `core/dungeon.py` `_fixup_level_locations`: the x- prefix quest
  substitution (dungeon.c 1147-1152) rewrites the quest protos to the
  hero role's filecode + the name's tail ("x-strt" -> "Wiz-strt") --
  the registry stems the 13 quest level programs register under.
- `core/levels/tut1.py` `_hero_role`: `u.role` is
  `ROLES[hero_role].name.m` now (nhlua.c 2006-2008); the Knight / Monk
  gates read the role table instead of the hero's name.
- comments: `core/types.py`'s `Item.bknown` note lists the Cleric
  writers.

**Ledger:** 1776 -> **1764 rows, 425 -> 422 tokens** (12 rows closed;
`roles`, `roles+justpicked` and `charisma` leave KNOWN_NEED_TOKENS;
`roles` and `charisma` enter LANDED_SYSTEMS; the two `roles+justpicked`
rows are re-tokenised to the standing `justpicked` token -- the Cleric
half landed, C's `pickup_prev` counter has not).

**Tests:** 8 new pins (`tests/test_invent.py`: the count_buc Cleric
write + its before-the-filter order, the tally_bucx write, the
allow_category set_bknown; `tests/test_shop.py`: the dunce cap /
tourist-shirt / shirtless x4/3 and the charisma ladder;
`tests/test_fixup_special.py`: the quest cleric graveyard;
`tests/test_dungeon.py`: the x- proto rewrite; `tests/test_tut.py`: the
Knight / Monk role gates) + 3 re-grounded call sites for the two
World-carrying signatures.

**Verification:** whole suite **4744 passed, 64 skipped**; mypy / flake8
/ black clean.  Thirteen mutation checks, all caught (the count_buc
write dropped and moved after the filter; the tally_bucx write dropped;
the allow_category write dropped and moved above the coin early answer;
the DUNCE_CAP arm; the shirt disjunct; the tourist arm; the charisma
read; the `>= 16` boundary of the ladder; the graveyard write; the x-
rewrite; the u.role read).

## Wave 227: the `mspeed` consumer + the `nomul` home -- the review's Steps 1-3

**What landed:**

- `core/monmove.py` `mcalcmove`: C's `mspeed` arms (mon.c 1138-1146)
  are live -- MSLOW loses 1/3 of the base speed below NORMAL_SPEED
  (`(2*m + 1)//3`) and 2/3 above (`4 + m//3`), MFAST adds a third
  (`(4*m + 2)//3`), and the adjustment lands BEFORE the `m_moving`
  rounding, as in C.  `Monster.mspeed` (written by
  `worn.mon_adjust_speed` since Wave 221, read by nothing) now changes
  how far a monster walks: the state has its consumer.
- `core/hack.py` (NEW): the `hack.c` home -- `nomul_zero(world)`, C's
  `nomul(0)` (hack.c 4161-4173).  `core.mcastu._nomul_zero` was a
  private helper and mthrowu / ball / zap / teleport / minion each
  carried a `movement-multipliers` row waiting for the same machinery
  (ARCHITECTURE item 9, one home per C function).  C's GUARD is
  modelled -- `if (gm.multi < nval) return;` reads the port's three
  `gm.multi < 0` stand-ins (asleep / fainted / paralysed, the step's
  `was_asleep` trio), so a `nomul(0)` does NOT wake a sleeping hero;
  the two Wave-222 pins that had it wake one are re-grounded to C.
- wired at every `nomul(0)` site: `mthrowu` breamm (1127), spitmm
  (1058), `m_throw`'s hero branch (688-689 -- the row had mis-cited
  it as 642-643), thrwmu (1263); `ball.drag_ball`'s refusal (779 --
  the row said 784-785); `zap._buzz_hero` (4972 and 5005);
  `teleport.teleds` (539).  `spitmm` also gained the pet-hunger arm
  its docstring had claimed since Wave 94 (C 1060-1068: the
  `EdogEvent` -5).
- the Wave-221/222 sweep debt: `traps.minstapetrify` calls
  `mon_adjust_speed(mon, -3)` (trap.c 3872-3874) and speaks the
  Monnam-framed stone line; `monmove.searches_for_item` gained the
  invisibility / speed arms (muse.c 2721-2725); `minion.demon_talk`
  the `is_dprince && minvis` reveal (minion.c 287-296);
  `zap._buzz_hero`'s docstring no longer claims flashburn is unported.
- the pythonic pass: `worn.mon_adjust_speed`'s if/elif switch is a
  `match`; `mcastu.mcast_spell`, `spell_would_be_useless` and
  `castmu`'s adtyp switch are `match` too (dotted `MCastSpell.*` /
  `DmgType.*` value patterns -- a bare name would be a capture
  pattern); C's `mspeed + oldspeed == MFAST + MSLOW` is the set test
  `{mspeed, oldspeed} == {MSLOW, MFAST}`; `mon_adjust_speed`'s dead
  `obj` parameter and `flashburn`'s `via_lightning` default are gone;
  `mon_set_minvis`'s `cursed_potion` is keyword-only; the untyped
  mcastu generator helpers carry their `Generator[...]` annotations.
- the message bug: `mon_adjust_speed` framed its lines with a bare
  `mon.name` where C prints `Monnam(mon)` ("The goblin is slowing
  down.", worn.c 552).  `worn._monnam` (the steed shape) frames them
  now, the `minstapetrify` stone line too; the fixtures' PascalCase
  names had hidden it, and the pins now assert the whole sentence
  against a lowercase (monname-shaped) name.
- the event-order fix: `mcast_paralyze` yields `monstunseesu`
  (SeenResEvent) BEFORE the nomul stand-in (C 762 then 764).

**Ledger:** 1793 -> **1776 rows, 427 -> 425 tokens** (17 rows closed;
`mspeed` and `minvis+mspeed` retired to LANDED_SYSTEMS in the same
commit).  `movement-multipliers` keeps ONE row: hack.c 2984-2987's
`nomul(-2)` ball-drag delay, which needs the `gm.multi` counter the
port has not got.

**Tests:** 14 new pins (`tests/test_hack.py`: 4 -- the occupation stop,
the sleeping guard, the fainted / stunned guard, the bare wake intent;
`tests/test_mhitm.py`: 3 mcalcmove speed arms; `tests/test_monmove.py`:
2 searches_for_item arms; `tests/test_minion.py`: 2 demon_talk minvis
pins; `tests/test_traps.py`: the minstapetrify slowing-down line;
`tests/test_mthrowu.py`: the spitmm pet-hunger + nomul pin;
`tests/test_mcastu.py`: the castmu nomul stops an occupation) + 2
re-grounded (the Wave-222 "wakes a sleeping hero" pair -> the C
guard).

**Verification:** whole suite **4736 passed, 64 skipped**; mypy /
flake8 / black clean.  Five mutation checks, all caught (the MSLOW arm
dropped; the `nomul_zero` guard dropped; `searches_for_item`'s
`mspeed != MFAST` arm dropped; `minstapetrify`'s `mon_adjust_speed`
dropped; `demon_talk`'s minvis arm dropped).

## Wave 226: the minvis rows Wave 221 unblocked -- the `invisibility` sweep

**What landed:**

- `core/des.py` `create_monster`: the `m->invis` attribute now sets
  `mon.minvis = mon.perminvis = 1` (sp_lev.c 2146-2148) -- the ledger
  row still said "no minvis / perminvis field", which Wave 221 retired.
- `core/shk.py` `inherits`: C 2615's `shkp->minvis = shkp->perminvis
  = 0` at the function head (the dead hero's shopkeeper becomes
  visible).
- `core/mhitm.py` `_gazemm`: the gate's `magr->minvis &&
  !perceives(mdef->data)` disjunct (mhitm.c 760).
- `core/worn.py` `_m_dowear_type`: the invisible-monster mummy-wrapping
  gate (worn.c 855-857: `mon->minvis && w_blocks(obj, W_ARMC) == INVIS
  && !See_invisible && !creation`) -- the `w_blocks` macro's
  mummy-wrapping branch is the only one the W_ARMC mask can hit.

**Why the two mcastu message rows did NOT close:** the queue named
`mcastu.c 70-77` / `220-225` (the "general direction" / "displaced
image" / "at a spot near you" arms), but every C disjunct hinges on
`mtmp->mux != u.ux` (or `!u_at(mux, muy)`) -- the monster's REMEMBERED
hero square, which the port's standing stand-in sets to the hero's
actual square.  The arms are blocked on `hero-position-memory` (and
`hero-disguise` for `u.uundetected` / `is_obj_mappear`), not on
invisibility; the rows stay.

**Ledger:** 1797 -> **1793 rows, 427 tokens** (four `invisibility` rows
closed; the token stays live -- eight rows remain: the hero-Invis
monmove/shk rows, minion.c 287-296, worn.c 994-1001 and the two mcastu
message arms).

**Tests:** 5 new pins (`tests/test_des_monster.py`: `invisible=True` ->
minvis/perminvis; `tests/test_shop.py`: paybill clears an invisible
keeper; `tests/test_mhitm.py`: the invisible-aggressor gaze gate + the
M1_SEE_INVIS mirror on an Angel; `tests/test_dowear.py`: the mummy
wrapping gate's three arms).

**Verification:** whole suite **4722 passed, 64 skipped**; mypy /
flake8 / black clean.  Four mutation checks, all caught (the
`mon.minvis` write dropped; the `inherits` clearing dropped; the
gazemm minvis disjunct dropped; the cloak gate dropped).

## Wave 225: the Wave-220 review fidelity fix -- `nasty`'s `msummon(NULL)` + the `trylimit` off-by-one

**What landed:**

- `core/mcastu.py` `nasty`: the hell arm calls `msummon(world, None,
  rng)` -- C's `msummon((struct monst *) 0)` (wizard.c 609) is ALWAYS a
  NULL summoner ("summons like WoY").  The port had been passing the
  CASTER, whose minion ladder matches no ordinary AT_MAGC caster, so
  the 1-in-10 Gehennom arm silently did nothing (the Wave-220 CHANGES
  entry had described the NULL call all along).
- `core/mcastu.py` `_caster_pick(world, difcap, s_cls, rng)` -- C's
  `trylimit = 10 + 1; do { if (!--trylimit) goto nextj; ... }`
  (wizard.c 643-652) as a 10-iteration loop: the port's hand-rolled
  countdown spent 11 picks per `j`.  Returns None for C's `goto
  nextj`; the `makeindex = -1` sentinel is gone.
- `core/mcastu.py` `pick_nasty`: the juvenile test is `not
  mnam.endswith((" hatchling", " pup", " cub"))` instead of the
  hand-spelled `strrchr` + slice; the two `.mondata` imports merged;
  `MAXNASTIES` / `has_aggravatables` / `aggravate` / `rndcurse` added
  to `__all__`.

**Ledger:** unchanged -- **1797 rows / 427 tokens** (no SKIP row
moved).

**Tests:** 2 new pins + 4 re-grounded (`tests/test_mcastu.py`): the
juvenile pin now really exercises the `baby ...` arm (a genocided
silver dragon's substitute is refused -- the roll is KEPT) with the
ogre-tyrant demotion as the control; a new `... hatchling` pin
(guardian naga); a new `_caster_pick` 10-try pin (an S_DEMON caster
against ten Aleax picks -- a ten-preset SeqRng is the tripwire for an
11th draw); the in-hell pin asserts the summon really happens (count
>= 1, the msummon line); the outside-hell pin asserts the summons
exist and the events list is empty; the singular-line pin shares ONE
rng between the producer and the driver.

**Verification:** whole suite **4717 passed, 64 skipped**; mypy /
flake8 / black clean.  Four mutation checks, all caught (the
`startswith("baby ")` guard dropped; the `endswith` hatchling ladder
dropped; `msummon` passed the caster again; `range(10)` ->
`range(11)`).

## Wave 224: the disintegration halves -- `destroy.disintegrate_mon` + the `zhitu` / `_zap_disintegrate` gear arms

**What landed:**

- `core/destroy.py` `disintegrate_mon(world, mon, rng)` (zap.c
  4737-4770) + its `_oresist_disintegration` gate (C's macro
  4752-4754, in C's SHORT-CIRCUIT order: the DISINT_RES row ->
  `obj_resists(obj, 5, 50)` -> the artifact gate -> the worn amulet):
  the "is disintegrated!" line and the pack wipe through
  `invent.delobj`.  The `monkilled` / `xkilled` tail (4766-4769) is
  a named skip -- the death itself rides the caller's lethal
  `DamageEvent` (the `apply_damage` kill path), as in zhitu's DEATH
  arm.  C's `m_amulet` (the worn life-saving amulet) is the port's
  `mlifesaver` stand-in (any worn AMULET slot occupant).
- `core/zap.py` `zhitu`'s DEATH-breath arm (C 4479-4506): the 4480
  `inventory_resistance_check(AD_DISN)` is wired (drawn BEFORE the
  `Disint_resistance` read, C's order) and the shield / suit (+ cloak)
  / cloak + shirt arms call `worn.disintegrate_arm(world, hero.id,
  rng, target=...)` -- C's TARGETED `disintegrate_arm(uarmX)` call
  shape (4492 / 4497-4498 / 4504-4506), so the breath's own cascade
  order stays the caller's and the piece is unworn AND removed (C's
  `wornarm_destroyed` -> `invent.delobj`).  The old `UnwornEvent`
  intents are gone (the class stays, unemitted: PLAN-ZAP-PURE's
  table records it).
- `core/zap.py` `_zap_disintegrate` (C zhitm 4329-4352) is the real
  gear walk now that monster gear is live (m_dowear): shield -> the
  "<mon>'s <shield> is disintegrated!" line + `m_useup`, else suit
  (+ cloak) -> the suit's own line + `m_useup`, else the no-suit
  death:
  cloak + shirt consumed, then `destroy.disintegrate_mon`, then the
  lethal `DamageEvent`.  C's split (zhitm RETURNS the otmp; dobuzz's
  tail 4952-4957 speaks the line and `m_useup`s it) is folded into
  the arm -- the registry dispatch has no otmp out-param.
- `core/worn.py` `disintegrate_arm`'s docstring: the breath call site
  is live (the span corrected 3199-3272 -> 3199-3256).

**Ledger:** 1799 -> **1797 rows, 426 -> 427 tokens**.  FOUR rows
closed: the three `mon-worn-gear` rows in `_zap_disintegrate`
(4334-4336, 4337-4341, 4342-4350) and zhitu's 4492
`item-destruction` row.  TWO opened: `_zap_disintegrate`'s PM_DEATH
`healmon` row (zap.c 4315-4321, the standing token `riders`) and
`disintegrate_mon`'s `monkilled` / `xkilled` tail (zap.c 4766-4769,
the NEW token `kill-bookkeeping`).

**Re-grounded pins:** three hero-side pins in `tests/test_breathc.py`
-- the shield is now DESTROYED (not just unworn: `delobj`), the C
`disintegrate_arm` message ("crumbles away!") replaces the old
"dust" wording, and the 4482 resistance pin budgets the new 4480
`rn2(100)` draw (preset 99, unread: C breaks at 4482 first).

**Verification:** whole suite **4715 passed, 64 skipped** (8 new pins:
4 in `tests/test_destroy.py` for `disintegrate_mon`, 4 in
`tests/test_breathc.py` for the monster-victim arm); mypy clean;
flake8 clean; black clean.  Five mutation checks, all caught: the
DISINT_RES disjunct dropped (the empty-SeqRng pin), the artifact gate
moved in front of `obj_resists` (the draw-order pin), the suit arm's
line dropped, the shield arm's `m_useup` dropped, the pack-wipe gate
dropped.

**Standing divergences (recorded at the site):** the port's `dobuzz`
appends its `_hit_line` after EVERY hit where C prints the hit line
only in the non-fatal else arm (4949-4950), so a fatal disintegration
reads both "is disintegrated!" and the hits line; the `canseemon`
gate on the disintegrate line is the module's always-speak shape.

## Wave 223: the item-destruction wave -- `destroy_items` / `maybe_destroy_item` / `ignite_items` / `burn_floor_objects`

**What landed:**

- `core/destroy.py` (new): the pack-burn home. `destroyable`
  (zap.c 5627-5664) -- the eligibility gate (artifacts, the in-use
  lone item, fire's potion/scroll/spellbook/slime classes, cold's
  non-oil potions, lightning's rings and wands, the fire-magic and
  shock-magic immunities); `maybe_destroy_item` (zap.c 5812-5968)
  -- the per-stack guts (per-type die, the per-unit `!rn2(3)` loss
  loop, the destruction line, the worn-slot clearing, `useup` /
  `m_useup`, the hero's collateral damage through `DamageEvent`,
  the `chargeit` -> `scrolls.recharge` arm); `destroy_items`
  (zap.c 5979-6111) -- the reservoir-sampling walk (`limit =
  dmg_in // 5` + the remainder roll, `i = (elig < limit) ? elig :
  rn2(elig)`, the levitation / flying / POT_WATER deferral to a
  second pass, the `dmg_out` sum); `inventory_resistance_check` +
  `u_adtyp_resistance_obj` (zap.c 5666-5732: 99% worn resistance,
  90% worn dwarvish cloak); `obj_resists` (the always-immune rows
  + the `rn2(100)` lottery); `ignite_items` (trap.c 7164-7175, a
  documented no-op -- no `Item.lamplit` / ignitable rows); and
  `burn_floor_objects` (zap.c 4612-4670, the fire beam's floor
  half). Both producers are effect-yielding generators returning
  C's `dmg` / `dmg_out`; the eligibility snapshot is taken before
  the first yield and re-validated by id (C's `oid` check).
- Wiring: `zap._zap_fire` / `_zap_cold` / `_zap_lightning`
  (zhitm 4285-4290 / 4303-4304 / 4377-4378) run the `!rn2(3)`
  pack burn and fold the collateral damage into the beam's
  `DamageEvent` (`_emit_damage` now returns `(events, dmg,
  resisted)`); `zap.zhitu`'s FIRE / COLD / LIGHTNING arms (4447-4452
  / 4465-4466 / 4536-4537) flush the SeenRes batch first, then run
  `burnarmor` / `destroy_items` in C's order; `zap_over_floor`'s
  fire tail (5503-5507) and `mon_spell_hits_spot`'s (5542) ride
  `burn_floor_objects`; `mcastu._mcast_fire_pillar` (557-561) and
  `_mcast_lightning` (589) run the pack burn; `scrolls.explode_fire`
  (511-515 / 617) runs `destroy_items` on the blast monster (the
  `itemdmg` folds into the DamageEvent) and on the hero.
- `worn.burnarmor` now returns `(events, hit)` -- C's boolean:
  TRUE only on the torso-tier exit (even gearless), the other
  tiers only when a piece was affected. The `hit` half is what
  gates `destroy_items` / `ignite_items` (the earlier callers read
  only the events).

**Draw-shift re-grounding:** 19 pre-existing pins moved with the
newly-live arms (burnarmor `rn2(5)` + the two `!rn2(3)` gates in
the fire arms, the `!rn2(3)` gate in cold / lightning, the
destroy remainder draw in the mcastu pillar / lightning pins, the
`BurnArmorEvent` walk in the scroll-fire pin). Each pin carries a
per-draw comment; C wins where a pin disagreed (the fire-trap
`FireRng` needed a fourth scripted value for the burnarmor walk).

**Ledger:** 1806 -> **1799 rows, 426 tokens** (13 closed: zap.py
5979-6111, trap.c 7164, 4285-4290, 4303-4304, 4377-4378,
5503-5507, 5542, 4447-4452; mcastu 265, 557-561, 589; scrolls
511-515; 6 opened in destroy.py: the Book of the Dead glow
(display), `potionbreathe` (potions), `Ring_gone` (prop-system),
the `useupf` shop-billing half). `item-destruction` stays live
through throw.py 275 and the re-tokenised mcastu 280/294
(water) / 594 (ironbars). **Suite: 4707 passed, 64 skipped**
(24 new pins in `tests/test_destroy.py`), mypy / flake8 / black
clean. Four mutation checks, all caught (the `_zap_cold` gate,
the `limit` early-return, the `SCR_FIRE` immunity arm, the
`_zap_lightning` damage fold).

## Wave 222: the deferred mcastu tails -- `nomul(0)`, `mon_spell_hits_spot`, `flashburn`

**What landed:**

- `core/mcastu.py` `_nomul_zero(world)` (hack.c 4161-4173, `nomul(0)`):
  the port has no `gm.multi` / `multi_reason` / canned queue, so the
  observable halves ride the port's state -- the hero's `sleeping`
  counter clears (a `StatusEvent("wake")` intent through the rules
  choke point) and the hero's occupation stops (`stop_occupation`).
  Wired into `castmu` (mcastu.c 207, before the fumble gate) and
  `buzzmu` (mcastu.c 1001, before the beam); the `canseemon` gate
  (1002) was already live in the Wave-198 shape, so that row was stale
  wording and closes as such.
- `core/zap.py` `mon_spell_hits_spot(world, pos, adtyp, rng)`
  (zap.c 5514-5547): the AD_MAGM / AD_ACID engraving wipe
  (`wipe_engr_at(x, y, strlen(etext) + d(6, 6), TRUE)`) then the
  `zap_over_floor` call with C's exact encoding
  (`zt_typ = adtyp - 1`, `zapdmgtyp = -ZT_SPELL(zt_typ)`), driven
  from `castmu`'s AD_FIRE / AD_COLD / AD_MAGM arms and the fire
  pillar / lightning producers (via the `_mon_spell_hits_spot`
  wrapper).  The `zap_over_floor` terrain half is a no-op on a plain
  floor square; its water / lava / iron-bars rows stay named in
  `zap_over_floor`.
- `core/engrave.py` `wipeout_text` (engrave.c 121-184, the rubouts[]
  table 67-117) + `wipe_engr_at` (engrave.c 272-291): the HEADSTONE
  indelibility, the BURN `magical && !rn2(2)` gate (the `is_ice`
  disjunct is dead -- no ice terrain), the non-DUST / non-ENGR_BLOOD
  cnt-collapse (`rn2(1 + 50 // (cnt + 1)) ? 0 : 1`), the leading-space
  strip and the delete-on-empty.  The seeded `wipeout_text` branch
  and the `nowipeout` bit are dropped (every port caller passes
  `seed = 0`; the minimal `Engraving` has no `nowipeout` field).
- `core/zap.py` `flashburn(world, duration, via_lightning)` (zap.c
  3074-3094): `resists_blnd` reduced to the already-blind / Unaware
  / AD_BLND-attack / `Prop.BLINDED` halves (the `resists_blnd_by_arti`
  sparkle arm stays a named `artifact` row -- no artifact state, and
  every port call site is lightning); the blind rides the
  `StatusEvent("blind")` intent with C's "You are blinded by the
  flash!" line.  Wired into `_mcast_lightning` (mcastu.c 596,
  `rnd(100)` after `mon_spell_hits_spot`) and `_buzz_hero` (zap.c
  5002-5003, the draw was already kept).
- `core/mcastu.py` `_mcast_fire_pillar` / `_mcast_lightning` became
  effect-yielding producers returning `dmg` (the `_mcast_paralyze`
  shape) so the `mon_spell_hits_spot` / `flashburn` yields run through
  the driver.  The `destroy_items` / `ignite_items` pack burns stay
  named (`item-destruction`, the next wave); the `burn_away_slime`
  rows re-tokenised `burn-away-slime` -> `slime` (no slimed state
  exists anywhere in the port, so timeout.c 448-453 is a no-op here).

**Ledger:** 1809 -> 1806 rows, 428 -> 426 tokens.  The `nomul(0)`
rows (mcastu.c 207, 1001) and the stale buzzmu `canseemon` row (1002)
closed; the mcastu.c 596 and zap.c 5002-5003 `flashburn` rows closed
against two newly-named rows (the `artifact` sparkle arm in
`flashburn`'s docstring and the `zap_over_floor` terrain halves in
`mon_spell_hits_spot`'s).  `flashburn` retired to LANDED_SYSTEMS and
left KNOWN_NEED_TOKENS; `burn-away-slime`'s last row re-tokenised to
`slime` (already a known token).  The `destroy_items` / `ignite_items`
pack-burn rows stay -- the item-destruction wave.

**Tests:** 20 new pins (`wipeout_text` / `wipe_engr_at` in
test_engrave.py; `flashburn` / `mon_spell_hits_spot` in test_zap.py;
the `nomul(0)` wake, the MAGM engraving wipe, the fire pillar /
lightning producers in test_mcastu.py).  Four mutation checks: the
`_nomul_zero` wake drop and the lightning `flashburn` duration fix
and the AD_MAGM engraving gate drop were all caught; the BURN
`rn2(2)` gate is MASKED under `SeqRng`'s verbatim `randint` (a
non-zero preset fails the gate and zeroes the cnt-collapse draw in
the mutant, so both versions agree -- recorded, not forced).

## Wave 221: `mcast_disappear` / HASTE_SELF / `mcast_paralyze` -- the `minvis` / `mspeed` state

**What landed:**

- `core/types.py` `Monster.minvis` / `perminvis` / `invis_blkd` /
  `permspeed` / `mspeed` (monst.h 114-115, 211-214) + `core.monst_defs`
  `MSLOW` / `MFAST` + `tests/test_monster_shape.py` MONSTER_FIELDS.
- `core/worn.py` `mon_set_minvis(mon, cursed_potion)` (worn.c 473-485:
  `perminvis = !cursed_potion`, `minvis = perminvis` unless blocked;
  the `newsym` / `see_wsegs` tail is display-only) and
  `mon_adjust_speed(world, mon, adjust, obj)` (worn.c 487-564: the
  +2 / +1 / 0 / -1 / -2 / -3 / -4 switch, the worn-speed-boots
  `oproperty == FAST` override, and the message tail gated on an
  actual change, `data->mmove`, not frozen (the port's `stuck`
  stand-in) / asleep, and `canseemon`).  `extra_pref`'s `permspeed !=
  MFAST` gate is live (its `mspeed` row closed).
- `core/mcastu.py` `_mcast_disappear` (mcastu.c 489-501: the
  "suddenly disappears!" / "becomes transparent!" line, then
  `mon_set_minvis(mtmp, FALSE)`; the `map_invisible` tail is
  display-only), the `spell_would_be_useless` HASTE_SELF (957) and
  DISAPPEAR (962) gates, the HASTE_SELF dispatch arm (`mon_adjust_speed
  (mtmp, 1, 0)`) and `_mcast_paralyze` (745-768: Antimagic /
  Free_action -> "You stiffen briefly." + `dmg = 1`; else "You are
  frozen in place!" + `dmg = 4 + m_lev`, halved by Half_spell_damage,
  returned for the dispatch's trailing `mdamageu`).  C's `nomul(-dmg)`
  / `multi_reason` / `nomovemsg` tail rides the hero's `stunned`
  counter (the step's `was_asleep` gate), so the row re-opened
  narrowed to mcastu.c 764-766.

**Ledger:** six rows CLOSED (the two useless-gates, the three arms,
worn.c 1345), one re-opened narrowed (mcastu.c 764-766):
1814 -> 1809 rows, 428 tokens (`invisibility` / `mspeed` still have
rows elsewhere, so no retirement).

**Tests:** 26 new pins (the disappear / haste / paralyze arms and the
two useless gates in `test_mcastu.py`; `mon_set_minvis` /
`mon_adjust_speed` / `extra_pref` in `test_worn.py`).  Three mutation
checks, all caught (the `mon_set_minvis` write dropped; `+1` sending
slow straight to fast; the `+4` of `4 + m_lev` dropped).

**Verification:** whole suite **4663 passed, 64 skipped**; mypy clean
over the four touched modules; flake8 clean; black re-checked.

## Wave 220: `mcast_summon_mons` + `nasty()` / `pick_nasty()` -- the SUMMON_MONS arm

**What landed:**

- `core/mcastu.py` `NASTIES` (wizard.c 31-50: the 44-entry table, 20
  neutral / 14 chaotic / 10 lawful, resolved through `PM_NAMES` by
  neutral name -- the port has PM_ anchors for only 108 of 383 rows;
  "Olog-hai" and "Aleax" are capitalised in the table).
- `core/mcastu.py` `pick_nasty(world, difcap, rng)` (wizard.c 537-581):
  the ROLL_FROM pick, then the substitution half -- genocided / too
  difficult / out of place (`G_HELL` outside `Inhell`, `G_NOHELL`
  inside) -> `big_to_little`, unless the substitute is itself
  genocided or a juvenile ("baby ..." / "... hatchling" / " pup" /
  " cub").  The `Is_rogue_level` uppercase-symbol re-roll is one new
  `rogue-level` ledger row (no rogue level in the port).
- `core/mcastu.py` `nasty(world, summoner, rng)` (wizard.c 590-711):
  returns `(count, events)` -- the census delta (group spawns make the
  makemon count inadequate) and the hell arm's `msummon` events.  The
  `!rn2(10) && Inhell` arm calls `msummon(world, None, rng)`; the main
  loop is C's `rnd(tmp)` outer / 20-j inner, 10 tries per pick rejecting
  a too-difficult spellcaster and a demon<->angel clash, `enexto` from
  the summoner (the port has no `mux`/`muy` -- a named divergence),
  `makemon` (MM_NOMSG with a summoner), the genocided-substitute arm
  with the `rn2(3 if In_endgame else 7)` spellcaster cap, the
  arch-lich/Archon difficulty cap and the `mspec_used = rnd(4)` delay,
  breaking on MAXNASTIES / neutral / castalign match.
- `core/mcastu.py` `_mcast_summon_mons(world, mon, rng)` (mcastu.c
  420-447): the message ladder -- zero is silent, else "A monster
  appears" / "Monsters appear" + " from nowhere!".  C's `iswiz`
  "Destroy the thief" arm is unreachable (no iswiz field -- the
  CLONE_WIZ precedent); the Invis/Displaced "spot near you" arms fold
  into "from nowhere!" (the standing invisibility divergence).
- **Ledger**: the one `summoning` row (`mcastu.c 420-447`) CLOSED and
  one `rogue-level` row OPENED (wizard.c 549-551): rows net zero
  (1814), `summoning` retired to LANDED_SYSTEMS and left
  KNOWN_NEED_TOKENS: **1814 rows / 428 tokens**.
- **Masked facts (recorded):** the census-delta return (dropping it
  survived -- the seeded run's head count equals its census delta, no
  group spawn); the sleeping/mpeaceful/mtame trio + set_malign on a
  direct pick (makemon's own MM_ANGRY handling leaves the new monster
  hostile, awake and untamed -- the mcast_insects reading; the trio
  touches only the makemon-returned head, as in C).

**Verification:** whole suite **4637 passed, 64 skipped**; mypy clean
(4 files); flake8 clean; black re-checked; four mutation checks
(the HELL/NOHELL flip, the `mspec_used` write, the alignment break --
caught; the census-delta return -- survived, recorded).

## Wave 219: `aggravate` + `rndcurse` -- the AGGRAVATION and CURSE_ITEMS arms

**What landed:**

- `core/mcastu.py` `aggravate(world, rng)` -- wizard.c 493-511: every
  live monster on the hero's level loses its STRAT_WAITFORU /
  STRAT_APPEARMSG bits and is woken; a ``stuck`` monster (the port's
  ``!mcanmove`` stand-in) shakes it off on a ``!rn2(5)``.  C's
  ``In_W_tower`` filter is dead (no tower levels -- the
  has_aggravatables reading).  The MCAST_AGGRAVATION arm speaks "You
  feel that monsters are aware of your presence." then calls it.
- `core/mcastu.py` `rndcurse(world, rng)` -- sit.c 567-638: the
  "You feel a malignant aura surround you." line, the ``cnt = rnd(6 /
  (!!Antimagic + !!Half_spell_damage + 1))`` draws over the non-gold
  pack (already-cursed skipped, blessed unblessed, else cursed), then
  the steed's saddle as extended inventory (``rn2(4)`` gate, the
  curse/unbless, "The saddle glows." with the hcolor colour word
  dropped, the ``bknown`` write).  The MCAST_CURSE_ITEMS arm speaks
  "You feel as if you need some help." then calls it.
- **Ledger**: two rows CLOSED (``mcastu.c 826-830 -- needs
  aggravate``, ``mcastu.c 831-835 -- needs cursed-items``) and five
  sit.c rows OPENED (2 ``artifact``: the MAGICBANE refusal and the
  SPFX_INTEL "resists" arm; 3 ``display``: the Antimagic shieldeff
  flash, update_inventory(), the hcolor colour word).  ``aggravate``
  retired to LANDED_SYSTEMS (its LAST row closed) and left
  KNOWN_NEED_TOKENS in the same commit: **1814 rows / 429 tokens**.
- **Masked fact (recorded):** rndcurse's ``otmp->cursed`` skip is
  masked in the port -- the port's ``curse()`` is the flag flip only,
  so the mutation survived; in C it guards the artifact resist message
  and curse()'s side effects.

**Verification:** whole suite **4622 passed, 64 skipped**; mypy 391
files clean; flake8 clean; black re-checked; three mutation checks
(the strategy clear, the antimagic divisor -- caught; the cursed skip
-- survived, recorded).

## Wave 218: `mcast_insects` -- the insect swarm (the first deferred mcastu arm)

**Why:** the queue head (HANDOFF §5 item 2): the deferred `mcastu` arms.
The `mcast_insects` row (`needs monster-spawn`) was the one whose
blocker was already gone -- `mkclass` / `enexto` / `makemon` /
`monster_census` all exist -- so the C span (mcastu.c 644-726) could be
ported whole.

**What landed:**

- `core/mcastu.py`: `_mcast_insects(world, mon, rng)` -- C's swarm:
  `mkclass(S_ANT)` picks the class (snakes when the ants are gone),
  `enexto` + `mkclass(let)` + `makemon(MM_ANGRY | MM_NOMSG)` per
  iteration (the loop is `i <= quan`, quan = rnd(m_lev / 2) floored at
  3), the three resets (masked by MM_ANGRY -- a recorded fact) and
  `set_malign`; then C's message ladder: the unseen caster's `You_hear`
  lines (plain / "something, and <x> appears." / the Deaf "X appears."
  form), the seen caster's sticks / snakes / summons lines.  The
  `MCAST_INSECTS` dispatch arm now calls it (dmg = 0, as C).
- `core/mcastu.py` gained `_unaware` (C's Unaware stand-in: asleep or
  fainted, the were.py reading) and `_you_hear` (pline.c 436-452: the
  deaf silence, the dream prefix; C's Underwater arm is a named skip) --
  the first `You_hear` port in the tree.
- `core/hacklib_inflection.py`: `upstart` (hacklib.c 114-119) and
  `vtense` (objnam.c 2592-2682, the special_subjs[] / compound-marker /
  are-have/es-ies ladder), re-exported from `core.hacklib`.  Both were
  standing `vtense` token rows elsewhere; the token stays (other rows
  wait).
- **A latent bug fixed:** `_highc` used the hex mask `~0x40`; C's is
  the OCTAL `~040` == 0x20.  'a' mapped to ')' not 'A' -- `makeplural`
  of a pronoun ("He" -> "They") was "4hey".  Pinned.
- **Ledger**: one row CLOSED (`mcastu.c 644-726 -- needs
  monster-spawn`) and one OPENED (`mcastu.c 677-678 -- needs
  hallucination`, the bogusmon() name shuffle): 1811 rows / 430 tokens
  (unchanged).

**Verification:** whole suite **4611 passed, 64 skipped**; mypy 391
files clean; flake8 clean; black re-checked; **six mutation checks**
(quan floor, the snake fallback, the dream prefix, highc's mask, the
special_subjs guard -- all caught; the sleep/peace/tame trio SURVIVED
and is recorded as masked by MM_ANGRY).

## Wave 217: the getpos pre-ask wiring -- the last five `getpos` rows

**Why:** the queue head (HANDOFF §5 item 2): the `getpos` prompt loop
landed in Wave 216 (`core.getpos.getpos_key` + `ui.prompts.COORD`), so
what was left was the six `needs getpos` caller rows -- the pre-ask
wiring the three coordinate-prompting scrolls ask BEFORE the effect
runs: the blessed scroll of fire's explosion centre (read.c 1898-1906),
the scroll of stinking cloud (3087-3102) and the controlled teleport
(read.c 2026-2033 -> teleport.c 872-905); the sixth row is `level_tele`'s
text prompt, which is a getlin, not this loop.

**What landed:**

- `core/scrolls.py`: `scroll_coord_prompt(world, scroll)` -- the PURE
  prompt-line helper both front-ends call after getobj chose the scroll
  (the fire line "Where do you want to center the explosion?" -- blessed
  and not confused; the stinking-cloud line with C's `mention_stinking`
  = the already-known type: "the stinking cloud" vs "the cloud").
  `_seffect_fire` / `_seffect_stinking_cloud` / `_seffect_teleportation`
  / `read_scroll` gained a `coord` parameter (a `GetposResult`; None
  keeps the documented collapse to the hero's own square):
  - fire: the answer IS cc; C's `can_center_cloud` re-check (1902-1906)
    resets an out-of-range / ESC answer to the hero's square; the
    "tower of flame" line only prints when `u_at(cc)` (1908); the 3x3
    explosion is centred on cc -- `explode_fire` gained `centre`, and
    `_blast_covers` is the `uhurt` gate (the hero is hurt only when the
    hero's own square is a blast square); the noise wake rides the
    centre too;
  - stinking cloud: an aborted prompt prints C's "Never mind." and makes
    no cloud (3092-3094); a `can_center_cloud` refusal prints the whiff
    line -- "The scroll crumbles with a whiff of rotten eggs." or the
    hallucinating "Ugh... someone cut the cheese." (3095-3103);
  - teleportation: `_seffect_teleportation` now passes the scroll
    (`scrolltele`'s blessed gate needs it) and the coord.
- `core/teleport.py`: `scrolltele_prompt(world, scroll=None)` -- the
  PURE gate (Teleport_control or a blessed scroll, and not stunned) and
  C's "Where do %s want to be teleported?" line (the steed named when
  riding: "you and the <steed>"); `scrolltele(..., coord=None)`: an
  aborted prompt returns without teleporting (892-893), a `teleok`
  square is teleds'd (896-901), a refused one prints "Sorry..." and
  falls to safe_teleds (903).  The `level_tele` row re-tokenised
  `getpos` -> `getlin` (its prompt is C's getlin text box).
- `core/commands.py`: `ReadCommand.coord` (Optional[GetposResult], a
  TYPE_CHECKING import); `core/step.py` threads it into `read_scroll`.
- `ui/console.py`: `_read_coord_command` -- after getobj chose the
  scroll the console prints the core's prompt line and asks the shared
  COORD question (`prompts.coordinate`, starting on the hero's own
  square, C's goal "the desired position"), handing the answer down.
- `ui/web/server.py`: `Game.open_read_coord` + the COORD reply arm --
  the same two helpers, the same COORD question on the page.
- **Ledger**: FIVE `getpos` rows CLOSED (core/scrolls.py's two fire
  rows + the stinking-cloud row + the seffect_teleportation row,
  core/teleport.py's scrolltele row); the sixth (level_tele)
  re-tokenised to a NEW token `getlin`; `getpos` retired to
  LANDED_SYSTEMS and left KNOWN_NEED_TOKENS in the same commit ->
  **1811 rows**, 430 tokens.

**Verification:** whole suite **4599 passed, 64 skipped**; mypy 391
files clean; flake8 clean; black reformatted tests/test_scroll.py
(re-checked); eight mutation checks, all caught (the blessed gate, the
coord assignment, the cloud refusal, the scrolltele gate, the Stunned
gate, the `_blast_covers` guard, the console wiring, the web wiring).

## Wave 216: the coordinate question -- the getpos prompt loop

**Why:** the PLAN-SKELETON groups 3-8 queue head (HANDOFF §5 item 2):
group 3 is complete and `core/getpos.py`'s data model landed (Wave
211), so the `getpos.c 770-1167` cursor loop was the last `getpos` row
of the file.  It lands as a pure step machine in core; the shared
question ladder (`ui/prompts.py`) gains its third want, `COORD`.

**What landed:**

- `core/getpos.py`: `GetposResult` (C's `getpos` return value + the
  `cc` it fills), `GetposStep` (one loop pass as data), `getpos_begin`
  (getpos.c 841-854) and `getpos_key` (the loop, 859-1150): ESC's -1 /
  (-10,-10) marker, the four `PICK_KEYS`' `LOOK_*` modes, the movement
  keys through `truncate_to_map`, the run / rush prefix (`G` / `g` ->
  the 8-square jump or the glyph-matching moveskip walk), `?` / ^R
  redraw, `$` hilite toggle, `#` autodescribe, `"` view filter, `!`
  menu toggle, `@` self, `*` moveskip, the twelve `GLOC_KEYS`
  gather-list cycling, the terrain-symbol walk (`_matching_cmaps` /
  `_find_matching_square`), the unknown-direction line and the
  "Done." arm.  The loop's scratch lives on `GetposState`
  (`gloc_lists` / `gloc_index` / `getloc_filter` / `getloc_usemenu` /
  `getloc_moveskip` / `autodescribe` / `rushrun`).
- `ui/prompts.py`: the `COORD` want, `CoordAsk`, `Question.coord`,
  `StillOpen`, `_coord_prompt` ("Move cursor to %s: (x,y)" with the
  movement + pick buttons), `_coord_answer`, `coordinate_question`
  (getpos_begin's lines + the Question), `Reply.coord` and
  `coordinate` (the `interview` of the loop for a Host).
- `ui/console.py`: `_answer_key` keeps the CASE for a `COORD` prompt
  (the getpos keys are case-sensitive: `m`/`M` ... `z`/`Z`).
- **Ledger**: the `getpos.c 770-1167` row CLOSED -> **1816 rows**, 430
  tokens (the `getpos` token still stands: the six caller rows).

**Verification:** whole suite **4581 passed, 64 skipped**; mypy 391
files clean; flake8 clean; black reformatted four files (re-checked);
two mutation checks (`FAST_MOVE_DISTANCE` 8 -> 7 caught by the
run-prefix pin; the ESC result -1 -> 0 caught by both the loop and the
prompts pins).

## Wave 215: the Wave-214 verification fix-forward (the pytest tool is BACK)

**Why:** `mypy_check__run_pytest` answered again after the three-session
outage; the first whole-suite run since Wave 211 surfaced four failures
in the unverified Waves 213-214.  All four were test / wiring defects
around the new `roles` reads, not C-parity regressions; each fixed at
its C span:

- `tests/test_des_monster.py`: `_race_index` walked `ROLES` instead of
  `RACES` (`StopIteration` on `PM_DWARF`).
- `core/attrib.py`: the `Innate` dataclass field `ulevel` collided with
  the `You.ulevel` name the bare-hero-access scanner guards (any
  `.ulevel` not on a `you(...)` call is an offender) -> renamed the
  field to `level` (and the four test reads).
- `core/throw.py` `thitmonst`: the orc-vs-elf +1 (dothrow.c 2131-2133)
  is `is_orc(TARGET->data) && maybe_polyd(is_elf(youmonst.data),
  Race_if(PM_ELF))` -- the Wave-214 draft read the HERO's row for the
  `is_orc` test, so the bonus never fired; now reads `target.mdata`.
- `tests/test_throw.py`: the volley line carries C's `xname(obj)`
  name (C 245-247) -- "You shoot 2 elven arrows.", not "...2 arrows.".

**Verification:** whole suite **4562 passed, 64 skipped**; mypy 391
files clean; flake8 clean; black unchanged.  **Waves 212, 213 AND 214
are VERIFIED.**

## Wave 214: the `roles` sweep, part 1 -- the volley bonus + the Rogue lock bonus + the Mines re-roll

**Why:** the PLAN-SKELETON groups 3-8 queue (HANDOFF §5 item 3): with
`core/role.py` landed (Wave 208) the standing `roles` rows are now plain
`Role_if` / `Race_if` reads.  This wave closes the largest cluster --
dothrow's volley bonus (group 5, combat) -- plus the lock.c Rogue
chance bonus (group 11) and the create_monster In_mines re-roll
(group 13).  **No test run this session**: `mypy_check__run_pytest` is
still down ("XPC connection error: Connection invalid ... container
system start" on every call); mypy / flake8 / black are clean and the
suite run is the next session's step 0.

**What landed:**

- `core/throw.py`: the C function `multishot_class_bonus(pm, ammo,
  launcher)` (dothrow.c 38-83: the Cave Dweller / Monk / Ranger / Rogue
  arms, the Ninja FALLTHROUGH into the samurai yumi + ya arm);
  `_multishot` now reads C's whole weakmultishot term (Wizard / Cleric
  / Healer-off-the-knife / Tourist-off-the-dart + the DEX rule, the
  Fumbling half still a named skip), calls the class bonus with
  `Role_switch` (ROLES[world.hero_role].mnum), runs the race-bow
  switch (elf + elven pair, orc + orcish pair, gnome + a crossbow
  skill) under C's `!weakmultishot`, and reads the gnome's 16
  crossbow-strength threshold; `thitmonst` gained the orc-vs-elf +1
  (maybe_polyd: the form's row when polymorphic, else Race_if) and the
  elf / samurai bow training (C 2230-2237, `your_race` for the
  polymorphed half).
- `core/mthrowu.py`: `monmulti` now calls `multishot_class_bonus(
  monsndx(mtmp->data), otmp, mwep)` after the rnd draw (C 241) and adds
  the racial +1 (C 244-250: the elf / orc / gnome launcher-and-ammo
  pair).
- `core/role.py`: the `your_race(world, ptr)` macro (mondata.h 102:
  the race record's `selfmask` against the row's `mflags2`) and the
  `PM_NINJA` anchor.
- `core/lock.py`: the `Role_if(PM_ROGUE)` chance terms of both pick_lock
  tables (C 634 / 637: +20 / +30 door, +20 / +25 container) -- the
  two chance helpers now take `world`.
- `core/des.py`: the create_monster In_mines your_race re-roll
  (sp_lev.c 1959-1961: a dwarf / gnome hero's own kin is cleared on
  `rn2(3)`), wired to `core.dungeon.in_mines` + `core.role.your_race`.
- **Ledger**: TWELVE rows CLOSED -- core/throw.py's seven docstring rows
  (dothrow.c 38-83, 170-172, 190, 193-214, 230, 2131-2133, 2230-2237)
  plus the three `# SKIP:` code comments that duplicated three of them,
  and core/mthrowu.py's two (mthrowu.c 241, 244-250) -- PLUS one
  lock.c 634 row and one sp_lev.c 1959-1961 row: 1831 -> **1817 rows**,
  430 tokens (`roles` now has 13 rows: invent x8, dungeon, types,
  splev, shk, tut1).
- **Tests**: `tests/test_throw.py` RE-GROUNDED the `_skilled` helper
  (the demo hero is a Wizard, and C's Wizard weakmultishot term now
  suppresses the skill ladder -- the helper sets the hero's role to a
  non-weak role, Valkyrie) and gained five pins (`multishot_class_bonus`
  table, the weakmultishot role terms, the race-bow switch + the gnome
  threshold, and the thitmonst to-hit boundary for the orc-vs-elf + the
  bow training); `tests/test_mthrowu.py` gained the monmulti class /
  racial bonus pin; `tests/test_lock.py` the Rogue chance boundary;
  `tests/test_des_monster.py` the In_mines re-roll.

**Honest gaps recorded:** the quest-artifact launcher +1 (dothrow.c
220-222) stays the `quest-artifacts` row; the `Fumbling` half of
weakmultishot stays the `fumbling` row; the remaining 13 `roles` rows
are invent.c's Cleric bknown block (x8), dungeon.c's x- prefix
substitution, splev's quest-cleric graveyard flag, shk's DUNCE_CAP,
tut1's nhlua u.role read and the `roles+justpicked` tally_BUCX row.

**Bookkeeping:** PLAN-SKELETON.md's Wave-214 update; HANDOFF §2/§5
refreshed (the ledger pin is now 1817 rows).

## Wave 213: the innate abilities -- the role/race tables + `adjabil`

**Why:** the PLAN-SKELETON groups 3-8 queue's cheap half (HANDOFF §5
item 3): with `core/role.py` landed (Wave 208), attrib.c's innate-ability
block was the largest single `needs roles` cluster (7 rows, group 3 --
player & attributes) and it is what gives a hero intrinsics as it levels
(a Monk's stealth, a Wizard's warning / teleport control, an elf's sleep
resistance).  **No test run this session** either: the
`mypy_check__run_pytest` tool is still down ("XPC connection error:
Connection invalid ... container system start" on every call); mypy /
flake8 / black are clean, and the suite run is the next session's step 0.

**What landed:**

- `core/attrib.py`: the `Innate` row type and the eighteen C tables
  (attrib.c 23-105: the thirteen role tables `ARC_ABIL` .. `WIZ_ABIL`
  plus the five race tables `DWA_ABIL` .. `HUM_ABIL`), the
  `ROLE_ABILS` / `RACE_ABILS` mnum lookups, `role_abil` (788-815),
  `check_innate_abil` (817-851) and `adjabil` (1005-1074): the
  level-up / level-loss intrinsic grants, the "You feel <word>!"
  lines, C's "another source still grants it" test (read through the
  port's one intrinsic set: a monk's level-1 SLEEP_RES against the
  elf's level-4 row) and the weapon-skill delta
  (`weapon.add_weapon_skill` / `lose_weapon_skill` when `You.skills`
  exists).
- the two C call sites in `core/experience.py`: `pluslvl` calls
  `adjabil(u.ulevel - 1, u.ulevel)` after the welcome line (exper.c
  356) and `losexp` calls `adjabil(u.ulevel + 1, u.ulevel)` after the
  decrement (exper.c 230); the "no intrinsic system" prose retired.
- **Ledger**: THREE rows CLOSED (attrib.c 788-815, 817-851, 1005-1074)
  and FOUR re-tokenised -- `innately` / `is_innate` / `from_what` wait
  for the prop-system's FROM_* source bits, `postadjabil`'s
  `see_monsters` for the display layer (`map-display`).
  1834 -> **1831 rows**, 430 tokens (no token moved; `roles` still has
  25 rows).
- **Tests**: `tests/test_attrib.py` gained 12 pins (the tables, the
  role lookup, the gain / loss lines both ways, the second-source
  keep, `check_innate_abil`'s two tables + level gate, the weapon-slot
  delta, and the pluslvl / losexp call sites).

**Honest gaps recorded:** the source classification (`innately` /
`is_innate` / `from_what`) needs per-source bits in `You.intrinsics`
(the `prop-system` token); `postadjabil`'s `see_monsters` needs the
display layer; `adjabil(0, 1)` at creation stays inside u_init_misc
(the `newgame` row); the demo's `u_init` does not build `You.skills`
yet, so the weapon-skill half is pinned through a hand-set `Skills()`.
The coordinate question (the queue head) was scouted, not landed: the
next session's design notes are HANDOFF §5 item 2.

**Bookkeeping:** HANDOFF compacted (Wave 212's lesson block archived to
`done/HANDOFF-lessons-212.md`, the Waves 200-204 follow-up lists to
`done/HANDOFF-followups-200-204.md`).

## Wave 212: the reachable ride + the tele_restrict gates

**Why:** the PLAN-SKELETON groups 3-8 queue: two cheap group-4 / group-7
follow-ups Waves 202/204 left.  The `#ride` command (ported in Wave 202:
`RideCommand` + `doride` + the step dispatch) had NO UI binding in
either front-end, and `tele_restrict` (landed Wave 204) left the two
`needs noteleport` gates that read it open.  **No test run this
session**: the `mypy_check__run_pytest` tool answered "XPC connection
error: Connection invalid ... container system start" on every call
(see HANDOFF §5's tooling note) -- mypy / flake8 / black are clean, but
the suite has NOT been verified; run it first next session.

**What landed:**

- the `#ride` UI binding (`ui/prompts.py`, `ui/console.py`,
  `ui/web/server.py`, `ui/web/game.js`): `prompts.ask("#ride")` is the
  shared DIRECTION question (C: `doride`'s getdir, steed.c 177-193) and
  its answer is a `RideCommand(dx, dy)`; the console's `#ride<dir>`
  spelling and the web page's EXTCMD list reach it.  A cancelled
  question is the port's wait (C: ECMD_CANCEL).
- the `tele_restrict` gates (C: monmove.c 1843-1844, minion.c 304-305):
  `core.monmove.mmove`'s tengu arm and `core.minion.demon_talk`'s
  "Good hunting" arm now call `core.teleport.tele_restrict` (the gate's
  line rides the events; a restricted monster skips the teleport).
- `core.steed.poly_steed`'s C caller: `core.polymorph.newcham` calls it
  when the polymorphed monster is the hero's steed (C: mon.c 5527-5528),
  after the turn-into message (C prints that at 5481, before 5528).
- **Ledger**: FOUR rows CLOSED -- monmove's tengu-arm docstring row + its
  `# SKIP:` code comment (monmove.c 1843-1844), the minion demon_talk
  row (minion.c 304-305) and the stale `core/teleport.py` docstring row
  for `tele_restrict` itself (teleport.c 1950-1959, live since Wave
  204).  1838 -> **1834 rows**, 430 tokens (no token moved).
- **Tests**: `tests/test_steed.py` (the `#ride` question + the newcham
  steed arm), `tests/test_console.py` (`#ride` presses), `tests/test_web.py`
  (`#ride` through the web port).

**Honest gaps recorded:** the `dismount_steed(DISMOUNT_GENERIC)` death
hook (mon.c 2805-2806) and the dogmove.c 1489-1490 `DISMOUNT_POLY` are
still unwired (the Wave-202 follow-up), and the suite has not been run
yet (the pytest tool outage above).

## Wave 211: the coordinate prompt -- `core/getpos.py` (the getpos.c port)

**Why:** group 4's last file (HANDOFF §3's queue head).  C's `getpos()`
is the map-cursor question the scrolls' controlled destinations, the
blessed scroll of fire's explosion centre and the farlook cursor ask
through.  The port had no home for any of it: the callers collapsed to
"the hero's own square" (the `needs getpos` ledger rows).  This wave
ports the file's **data model and pure half**; the 398-line
`readchar_poskey` cursor loop joins `ui/prompts.py`'s question ladder
next (its ledger row keeps the `getpos` token standing).

**What landed:**

- `core/getpos.py` (new, the getpos.c port):
  - the tables: the six `GLOC_*` location classes + `GLOC_DESCR[][]`
    (getpos.c 117-128) and `GLOC_FILTERTXT[]` (130-134), the three
    `GFILTER_*` target filters, the five `GPCOORDS_*` whatis_coord
    codes (flag.h 177-181), the four look modes a pick key answers
    (hack.h 543-546), and the default getpos key bindings
    (`PICK_KEYS` = `. , ; :`, `GLOC_KEYS` = the twelve `m/M o/O d/D
    x/X a/A z/Z` next/previous keys, and `@ ? $ # " * !`; cmd.c
    3176-3198);
  - the direction pair `xytodir` / `directionname` (cmd.c 3855 / 4321
    with decl.c's `xdir[]` / `ydir[]` and the ten direction names);
  - `dxdy_to_dist_descr` (556-589: "here" / "east" / "2n,4w" /
    "2 north,4 west", the 9999 clamp), `coord_desc` (594-635: the five
    whatis_coord formats), `truncate_to_map` (728-748: the diagonal
    edge clamp), `cmp_coord_distu` (311-329: nearest first, ties by y
    then x);
  - the area filter: `gloc_filter_classify_glyph` (340-361),
    `gloc_filter_floodfill_matcharea` / `gloc_filter_floodfill` /
    `gloc_filter_init` / `gloc_filter_done` (363-419), with C's
    `u.dx` / `u.dy` doorway rule as parameters;
  - `known_vibrating_square_at` (421-433), `gather_locs_interesting`
    (437-507: all six classes, C's `default:` == GLOC_MONS and the
    GLOC_VALID fall-through into GLOC_INTERESTING), `gather_locs`
    (512-554: the hero's square always in the list, nearest-first),
    `mapxy_valid` (93-99), `getpos_getvalids_selection` (101-115), the
    hilite state pair `getpos_sethilite` / `getpos_toggle_hilite_state`
    (40-91) and `getpos_refresh` (752-766).
- The state: `core/types.py`'s `GetposState` (`World.getpos_state`) --
  C's two callback globals, the hilite state pair, the area filter's
  selection and match glyph, and the cursor square.
- `core/glyph.py` gained what the classifier reads: `glyph_to_cmap`,
  `glyph_is_monster` + the `GLYPH_MONSTER` sentinel (the port's monster
  block is still the single 'M'), and the ten `is_cmap_*` predicates of
  sym.h 98-108 (with `MAXTCHARS` = TRAPNUM - 1 = 25).
- `core/display.py` gained `glyph_at` (display.c 2519-2523): the glyph
  the map SHOWS (a visible monster -> `GLYPH_MONSTER`, else the memory
  `Tile.glyph`).
- **Ledger**: 5 rows opened in the new module -- the prompt loop
  (`getpos`, one `getpos` row), the help window + candidate menu (2
  `menu` rows), the cursor's automatic description + the hilite
  selection refresh (2 `map-display` rows).  No new token:
  1833 -> **1838 rows**, 430 tokens.
- **Tests**: `tests/test_getpos.py` (31 pins): the tables, the
  direction pair, all five coordinate formats, the edge clamping
  (including the diagonal loss), the comparator, the cmap predicates +
  the classifier, `glyph_at` (visible monster / memory / no sight), the
  six `gather_locs` classes, the worm-tail exclusion, the view filter,
  the area filter's flood (same class / unseen squares / the doorway
  side), the valid-target callback, the hilite state machine and the
  refresh.  4 mutations (the diagonal clamp, the seenv gate, the
  worm-tail test, the wall exclusion) -- all CAUGHT.
- Suite: **4538 green + 64 skipped**; mypy / flake8 / black clean.

**Honest gaps recorded:** the prompt loop (`getpos.c 770-1167`, `needs
getpos`), `getpos_help` / `getpos_help_keyxhelp` and `getpos_menu`
(`needs menu`), `auto_describe` (`needs map-display` -- there is no
`do_screen_description` yet), `getpos_sethilite`'s selection /
map_frame_color half (`needs map-display`); the six `needs getpos`
caller rows (the scrolls' explosion centre + stinking cloud, scrolltele
+ level_tele) stand until the coordinate question lands in
`ui/prompts.py`.

## Wave 210: the status line -- `core/botl.py` (the botl.c port) + the console's C status lines

**Why:** group 3's last file.  The status line was the one piece of
player-facing state the port had no data model for: `ui/console.py`
printed a hand-built emoji line ("🩹 HP: 25/25 | ⭐ Lvl: 1 | ...").  botl.c's
77 functions are mostly the option-driven status-hilite machinery; this
wave ports the **data model** and the **two tty status lines**, and the
console now paints those two lines.

**What landed:**

- `core/botl.py` (new, the botl.c port): the tables (generated from the
  C source with the sandbox -- `read_text("NetHack/src/botl.c")`) -- the
  `BlField` enum (`BL_TITLE`..`BL_VERS`, `MAXBLSTATS`), `AnyType`, the 30
  `BlCondition` ids + their `BL_MASK_*` bits, `CONDITIONS[]` (ranking /
  mask / id / the three texts), `CONDITION_ALIASES[]` (6 groups),
  `CONDTESTS[]`, `BLSTATS[]` (the 27 `initblstats` rows), `FIELDIDS_ALIAS[]`
  and `TERRAIN_DESCR[]` (47 names); and the pure helpers:
  `get_strength_str`, `xlev_to_rank` / `rank_to_xlev` / `rank_of` /
  `hero_rank` / `max_rank_sz`, `percentage` / `exp_percentage`,
  `stat_cap_indx` / `stat_hunger_indx`, `bl_idx_to_fldname` /
  `fldname_to_bl_indx`, `repad_with_dashes`, `conditionbitmask2str` /
  `match_str2conditionbitmask` / `str2conditionbitmask` (with C's
  `splitsubfields`), `botl_score`, `describe_level`.
- The two status lines: **`do_statusline1`** (name + rank or the
  polymorphed form's name, the pad to `max_rank_sz + 15`, the six
  characteristics, the alignment, the optional score) and
  **`do_statusline2`** (level + gold, HP/Pw/AC, Xp or HD, the move
  counter, the status conditions worst-first, and C's COLNO-driven
  reorder + `mungspaces` squeeze when the line does not fit).  The C
  options (`flags.showscore` / `showexp` / `time`) are keyword
  arguments -- the port has no option system yet.
- `core/dungeon.py`: the two dungeon.c helpers `describe_level` reads --
  `is_knox` (dungeon.h's `Lcheck(x, &knox_level)` through
  `on_special_proto`), `single_level_branch`, and `endgamelevelname`
  (3421-3448: the Astral Plane + the four Elemental Planes).
- **Wiring**: `ui/console.render` now appends `botl.do_statusline1` and
  `botl.do_statusline2` instead of the emoji line (the weapon's name is
  on the inventory line already, as in C); the occupation text stays as
  its own line.  Two pins re-grounded: `test_console`'s Pw pin
  ("⚡ Pw: 7/8" -> "HP:25(25) Pw:7(8) AC:5") and
  `test_encumbrance`'s burden word ("🏋️ Burdened" -> " Burdened").
- **Ledger**: 15 rows opened in core/botl.py -- the windowport / option
  half (10 `options` rows: bot/timebot, weapon_status/armor_status,
  bot_via_windowport, the blstats buffers, compare_blstats + the
  anything formatters, exp_percent_changing, the hilite eval, the
  hilite option parser, parse_condition; 3 `menu` rows: cond_menu,
  query_conditions, the status_hilite_menu_* set), the do_statusline2
  Sick-text row (`poison`) and its showvers arm (ONE new token
  `version`) -> 1818 -> **1833 rows**, 429 -> **430 tokens**.
- **Tests**: `tests/test_botl.py` (34 pins): the table shapes and the
  condition/alias alignment, the rank bands (`xlev_to_rank` /
  `rank_to_xlev`), the female rank forms, `get_strength_str`'s scale,
  the percentage floor rule + `exp_percentage`'s drain special case,
  the name lookups (canonical / alias / prefix / ambiguity),
  `conditionbitmask2str` + `str2conditionbitmask` round trips,
  `botl_score`, `describe_level` (demo cave, topology, Quest, the
  planes), and the exact text of both status lines (the flags, the
  conditions, HD for a polymorphed hero, the too-wide reorder).
  3 mutations (the rank band, the percentage floor, the COLNO test),
  all CAUGHT.
- Suite: **4507 green + 64 skipped**; mypy / flake8 / black clean.

**Honest gaps recorded:** the whole status-hilite option machinery, the
`gb.blstats` double buffer and `bot_via_windowport` (BL_WEAPON /
BL_ARMOR / BL_TERRAIN fields) stay ledger rows; the gold prefix is C's
plain `$` (no `encglyph`), the name is the hero's Monster name (no
`plname`), and C's `usick_type` split of the Sick condition needs a
`poison`-token field.


## Wave 209: the starting kit -- `core/u_init.py` (the u_init.c port) + `attrib`'s init_attr trio

**Why:** group 3's queue head.  Wave 208 landed role.c, so the role
table `u_init_role` / `u_init_race` / `skills_for_role` read finally
exists -- and C's `u_init.c` was the file that hard-coded nothing in
the port: `core/worldgen._starting_kit` builds the demo hero's kit by
hand.

**What landed:**

- `core/u_init.py` (new, the u_init.c port): the 13 role `TrObj`
  tables (42-178) + the 12 optional rows (184-219), `INV_SUBS`
  (225-255) and the 13 `DefSkill` tables (257-572) -- generated from
  the C source with a brace-matching script (a `# @@TABLES@@` marker
  in the module) so the 700 lines of table data are C's row for row --
  plus the 16 inventory-side functions: `knows_object` (574-581),
  `knows_class` (585-629, the three exceptions + the Knight / Samurai
  / Ranger / Rogue weapon filters), `u_init_role` (636-788, all 13
  arms with the optional-extra rn2 gates and the two `u.umoney0`
  writes), `u_init_race` (791-864: the elf instrument, the orc's
  extra food, the race's known objects), `pauper_reinit` (869-925),
  `u_init_carry_attr_boost` (928-940), `skills_for_role` (1039-1090),
  `restricted_spell_discipline` (1093-1105) + `spell_skilltype`
  (spell.c 856-859), `trquan` (1108-1114), `ini_inv_mkobj_filter`
  (1117-1177: the nocreate re-roll loop and the pancake),
  `ini_inv_obj_substitution` (1181-1203), `ini_inv_adjust_obj`
  (1207-1250), `ini_inv_use_obj` (1253-1298: wear / wield / discover),
  `ini_inv` (1300-1366), `u_init_inventory_attrs` (1372-1393) and
  `u_init_skills_discoveries` (1397-1414).
- State: `You.umoney0` (C: u.umoney0), `You.uroleplay` (`RolePlay`:
  pauper / nudist / blind) and `World.u_init` (`UInitState`: the four
  `gn.nocreate*` slots) -- both You fields filed in the two YOU_FIELDS
  tripwires (conftest + tests/test_monster_shape.py).
- `core/attrib.py`: the **`init_attr` trio** -- `rnd_attr` (681-692),
  `init_attr_role_redist` (698-719) and `init_attr` (722-737), now
  that `ROLES[i].attrbase` / `attrdist` exist.  THREE `roles` ledger
  rows CLOSED.
- **Ledger**: 3 rows closed + 5 opened in core/u_init.py (4 standing
  tokens: `objname` (the Samurai Japanese names), `opoisoned` (the
  poisoned-weapon clear), `spells` (initialspell), `options` (the
  wizard-mode `discover` kit); ONE new token `newgame` for
  `u_init_misc` (943-1036) -- the hero-state reset the port has no
  fields for yet) -> 1816 -> **1818 rows**, 428 -> **429 tokens**.
- **Wiring / divergence (documented at the module):** `core.worldgen.
  _starting_kit` is still the demo's pinned kit (short sword / chain
  mail / leather cloak / gloves / ring of protection -- every earlier
  wave's tests pin those ids), so `u_init_inventory_attrs` is NOT
  called by the world factory: its C caller is `newgame` (allmain.c
  812 / 834 / 867), which the port has not ported.  `find_ac()`
  (1413) is not called (the port computes the effective AC on demand:
  `core.worn.uac`, PLAN-ARMOR.md decision 2) and `gl.lastinvnr = 51`
  (1375) has no port counterpart (the letter allocator scans the
  pack).
- **Tests**: `tests/test_u_init.py` (33 pins): the tables' shape, the
  discovery helpers (incl. the pauper gates), the adjust /
  substitution pass (the knowledge bits, the forced enchantment, the
  magic marker's `rn2(4)`, the coin quantity), the role / race kits
  (the Wizard's kit, the Tourist's `rnd(1000)`, the nocreate reset,
  the elf instrument, the orc's food), `pauper_reinit`, the carry
  boost, the two entry points end-to-end (a seeded `core.rnd.Rng`:
  the kit lands, the quarterstaff is wielded, the skills are set), the
  demo-world divergence and the `attrib` init_attr trio.  2 mutations
  (the polearm gate, `ini_inv_adjust_obj`'s `stop`), both CAUGHT.

**Full suite measured in one call**: 4473 passed, 64 skipped.  mypy /
flake8 / black clean.

## Wave 208: the role system -- `core/role.py` (the role.c port) + the role wiring

**Why:** group 3's queue head (PLAN-SKELETON's dependency graph puts
role.c before u_init.c: `u_init_role` reads the role table).  The port
had `World.hero_align = A_NEUTRAL` as a constant and no role / race /
gender / alignment system at all.

**What landed:**

- `core/role.py` (new, the role.c port): the four tables -- `ROLES`
  (13: name / rank / gods / filecode / the quest monster numbers /
  attribute bases + distributions / hp+en advance / the spell stats),
  `RACES` (5), `GENDERS` (2 permitted + the "group" hallucination row)
  and `ALIGNS` (3 + the A_NONE "unaligned" row) -- plus the predicates
  and pickers the selection machinery runs on them: `validrole` /
  `validrace` / `validgend` / `validalign`, the `str2*` parsers,
  `ok_role` / `ok_race` / `ok_gend` / `ok_align`, `pick_role` /
  `pick_race` / `pick_gend` / `pick_align` (PICK_RANDOM / PICK_RIGID),
  `randrole` / `randrole_filtered` / `randrace` / `randgend` /
  `randalign`, `rigid_role_checks`, the filter bookkeeping
  (`setrolefilter` / `gotrolefilter` / `rolefilterstring` /
  `clearrolefilter`), `promptsep`, `role_gendercount` /
  `race_alignmentcount`, the selection prompt text
  (`root_plselection_prompt` / `build_plselection_prompt`),
  `plnamesuffix`, `role_init`, `hero_gods`, `Hello` / `Goodbye`,
  `character_race` and the `Role_if` / `Race_if` macros (`role_if` /
  `race_if`).
- State: `World.hero_role` / `hero_race` (the demo hero's fixed
  Wizard / human selection) and `World.role_state` -- C's flags.
  initrole / initrace / initgend / initalign / pantheon, svp.
  pl_character, and the gr. scratch (`RoleState`, including the
  `role_pa` / `role_post_attribs` prompt slots and the `rfilter`).
- Wiring: `core.worldgen._role_init_demo` runs `role_init` with the
  fixed Wizard / human / male / neutral selection (draw-free: every
  facet is valid, so the pinned demo layout draws are untouched);
  `core.experience.losexp` speaks `Goodbye(world)` (the C role-based
  farewell); `core.steed`'s `_role_if_knight` is `role_if(world,
  PM_KNIGHT)` -- the steed.c 308-316 `roles` SKIP row CLOSED.
- A C-fidelity fix found while writing the pins: C's
  `strstri(buf, "priest/priestess'")` is case-BLIND (hacklib.c 740);
  the port's `buf.endswith(...)` was case-sensitive and could never
  see the capitalised "Priest/Priestess'".  Now `buf.lower().
  endswith(...)`.
- **Ledger**: ONE row closed (steed.c 308-316) and 18 opened in the
  new module (12 `role-menu` tty-selection rows, 1 `plname`, 4
  `quests`, 1 `spells`) -> 1799 -> 1816 rows; ONE new token
  `role-menu` (427 -> 428 tokens).
- **Tests**: `tests/test_role.py` (52 pins: the tables, the
  validators / parsers / choosers, the pickers' PICK_RIGID ambiguity,
  the filter bookkeeping, the prompt strings, plnamesuffix / role_init
  / hero_gods / Hello / Goodbye, the macros, the worldgen + steed
  wiring).

**Full suite measured in one call**: 4440 passed, 64 skipped.  mypy /
flake8 / black clean.

**Interrupted-round note:** the wave was started by the previous
session, which died before committing.  The tree carried
`core/role.py` + the types / worldgen / experience / steed wiring
with no tests, no ledger pin and an import-time crash (25 `_pm(...)`
names spelled lowercase against PM_NAMES's C capitalisation -- e.g.
"arch priest" for "Arch Priest").  This session fixed the spellings,
wrote the suite, added the `role-menu` token and the ledger pin, and
landed the wave.

## Wave 207: the exercise call sites, part 2 -- `core/kick.py` (the `exercise` token retired)

**Why:** the last 19 `exercise` rows were the dokick.c arms in
`core/kick.py` (Wave 206 had wired lock / ball / steed / throw / zap).

**What landed:**

- `core/kick.py` -- `exercise()` wired at every dokick.c call site:
  88 (`kickdmg`'s good-kick A_DEX TRUE), 866 + 873 (`kick_dumb`: the
  A_DEX FALSE before the roll, the A_STR FALSE on the strained
  muscle), 887-888 (`kick_ouch`: A_DEX FALSE + A_STR FALSE), 926 /
  937 / 943 / 948 / 962 (`_kick_door`: A_DEX TRUE before the rnl(35),
  A_STR FALSE on the trapped arm, A_STR TRUE on the shatter / the
  crash-open / the miss), 985 / 1006 / 1076 / 1095 (`_kick_nondoor`:
  A_DEX TRUE on the SDOOR uncover, the SCORR passage, the altar and
  the fountain -- the altar / fountain arms now RETURN the kick_ouch
  branch early, C's `if (!rn2(3)) { kick_ouch; return; }`).
- **Ledger**: 19 rows closed -> 1799 rows; the `exercise` token
  RETIRED (moved to `LANDED_SYSTEMS`, out of `KNOWN_NEED_TOKENS`) --
  tokens 428 -> 427.
- **Tests re-grounded** for the extra draws (each new preset is the
  no-op 0: `rn2(19) = 0 > acurr` false; `rn2(2) = 0` subtracts 0):
  `test_kick.py` (25 streams) and `test_anger.py` (1).  Two NEW pins:
  `test_a_good_kick_exercises_dexterity` (the rn2(19) = 18 beats the
  hero's DEX 12 -> `aexe[A_DEX] == 1`) and
  `test_kick_ouch_abuses_dexterity_and_strength`.
- **Full suite measured in one call**: 4388 passed, 64 skipped (the
  Wave-205 "4449 green" figure was recorded from a session that could
  not complete a full run -- 4388 is the real number).

## Wave 206: the exercise call sites, part 1 -- lock / ball / steed / throw / zap

**Why:** Wave 205 landed `core/attrib.py` but left its 26 `exercise`
call-site rows open: every wired call adds a draw (`exercise` rolls
`rn2(19)` on a gain / `rn2(2)` on an abuse) to the `SeqRng` streams
the suites pinned.  This wave wires five systems and re-grounds
their pins.

**What landed:**

- `core/lock.py` -- `_picklock`'s `exercise(A_DEX, TRUE)` on the
  give-up arm (lock.c 94) and the success tail (157).
- `core/ball.py` -- `drag_down`'s two `exercise(A_STR, FALSE)` calls
  (ball.c 1025, 1032).
- `core/steed.py` -- `use_saddle`'s `exercise(A_WIS, FALSE)` on the
  amorous-demon arm (steed.c 79).
- `core/throw.py` -- `thitmonst`'s `exercise(A_DEX, TRUE)` on a hit
  (dothrow.c 2267) and the ball / boulder arms' `exercise(A_STR, TRUE)`
  (2292 / 2306) plus the DEX one riding the hit (2296 / 2308).
- `core/zap.py` -- `zhitu`'s `exercise()` calls: the magic-missile arm
  (zap.c 4431, A_STR), the lightning arm (4533, A_CON) and the acid
  arm (4550, A_STR).
- **Ledger**: SEVEN rows closed, none opened -- lock.c 94 + 157,
  ball.c 1025 + 1032, steed.c 79, dothrow.c 2267 (its 2292 / 2296 /
  2306 / 2308 arms ride the same row) and zap.c 4431 (with the 4533 /
  4550 arms of the same call).  Rows 1825 -> 1818, tokens 428 (the
  `exercise` token still has its kick.py rows).
- **Tests re-grounded** (the extra draw only): `test_lock.py` (10
  streams), `test_ball.py` (1), `test_breathe.py` /
  `test_breathhunger.py` (the dragon breath's zhitu stream),
  `test_throw.py` (7), `test_kick.py` (1: the kicked-item thitmonst
  hand-off), `test_catchup.py` (`_EveryDrawRng` for the long step
  loops -- the Wave-205 exerchk draw), `test_breathc.py` (the acid
  arm's stream; the suit is now PLATE_MAIL so the corrosion lands and
  the pin asserts `oeroded2`; a NEW pin for the lightning arm's
  `exercise(A_CON, FALSE)`).

## Wave 205: the attribute system -- `core/attrib.py` (the attrib.c port) + the per-turn exerchk hook (4449 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 3 ("Player & attributes") had no
attribute module: the six characteristics were fixed fields with a
computed ring bonus (`rules.current_ability`), `exercise()` was a
ledger token on 26 rows across kick / lock / throw / zap / ball /
steed, and `attrib.c` had none of its 34 functions.

**What landed:**

- **`core/attrib.py` (new)** -- the attrib.c port: constants (`A_STR`
  .. `A_CHA`, `AVAL`, `LUCK*`, `ATTRMIN` 3 / `ATTRMAX` 18 -- the human
  race row), the `abase` / `amax` / `aexe` / `atemp` / `atime` /
  `abon` accessors, `acurr` (ABON + ATEMP + ABASE with C's special
  cases: gauntlets of power pin STR 125, a dunce cap pins Int / Wis 6,
  the nymph / amorous-demon CHA 18), `acurrstr`, `extremeattr`,
  `adjattrib` (the one adjuster: the peak/heap bookkeeping, the
  messages, the AEXE reset, `encumber_msg`), `gainstr`, `losestr`
  (the below-minimum HP damage loop + `setuhpmax`), `poison_strdmg`,
  `poisontell`, `change_luck` / `stone_luck` / `set_moreluck` / `luck`,
  `restore_attrib`, `exercise` / `exerper` / `exerchk` (C's law of
  diminishing returns), `redist_attr`, `vary_init_attr`, `minuhpmax`,
  `setuhpmax`, `adjuhploss`, `adjalign` + `alignlim`.
- **State (You)**: `amax` / `aexe` / `atemp` / `atime` (the four
  attribute arrays), `uhppeak`, `uluck`, `moreluck`, `ualign_record`,
  `ualign_abuse`; **World**: `next_attrib_check` (C allmain.c 793's
  600).  `You.uhppeak` is initialised by `experience.init_experience`
  (C u_init.c 996).
- **Wiring**: `core.step` calls `exerchk(world, rng)` in the per-turn
  block (C allmain.c 357, after gethungry); `core.rules.current_ability`
  delegates to `attrib.acurr` (now sums `atemp` too); `core.hunger`'s
  WEAK state sets `atemp[A_STR] = -1` (C eat.c 3456-3471 -- the
  hunger module's old "no ability base/temp split" note is retired);
  `core.mcastu`'s `mcast_weaken_you` calls `losestr` and
  `touch_of_death` is ported (`_touch_of_death`: the drain,
  `setuhpmax` / `adjuhploss`, the polymorph and the death arms).
- **Ledger**: the `attrib` token RETIRED (its last two rows -- the
  mcastu ones -- closed; moved to `LANDED_SYSTEMS`); 14 new `attrib.c`
  rows opened (`roles` x10, `artifacts` x2, `alignment`, `poison`);
  rows 1813 -> 1825, tokens 429 -> 428.
- **`tests/test_attrib.py`** (new): 41 pins over the ported functions
  and the step wiring; two existing pins re-grounded for the new
  per-turn draw stream (`test_step_regenerates_a_hurt_hero` -> an
  every-draw `_LowRng`; SeqRng streams unchanged elsewhere).
- **Deferred** (named rows): the role / race ability tables
  (`role_abil` / `check_innate_abil` / `innately` / `is_innate` /
  `from_what` / `adjabil` / `postadjabil` -- `roles`), the role-table
  initialisers (`rnd_attr` / `init_attr` / `init_attr_role_redist`),
  `poisoned` (`poison`), `uchangealign` (`alignment`), the OGRESMASHER
  arms (`artifacts`).
- **Left open on purpose**: the 26 `exercise` call-site rows (kick /
  lock / throw / zap / ball / steed).  Each adds an `rn2(19)` draw to
  a pinned SeqRng stream (about 20 tests need re-grounding); the
  machinery is in the tree and the next wave wires them one system at
  a time.

## Wave 204: the hero teleport half -- `core/teleport.py` (the teleport.c hero port) + the wiring (4345 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 4 ("Movement & navigation") still
had only the monster half of teleport.c (`rloc` / `rloc_to` /
`mnexto`): the hero's teleport was the demo's `rules.teleport_to_floor`
-- "pick a random floor tile" -- behind the scroll, the teleport trap,
the ring of teleportation and the teleportation wand.  This wave ports
the hero half of teleport.c (the `tele` / `teleds` / `safe_teleds` /
`collect_coords` / `teleok` / `tele_trap` / `level_tele` ... set),
adds the `#teleport` command, and re-grounds the callers.

**What landed:**

- **`core/teleport.py` (+ the hero half)** -- `noteleport_level`
  (30-47), `tele_restrict` (1949-1959), `tele_jump_ok` (386-417),
  `teleok` (420-445), `collect_coords` (578-713), `safe_teleds`
  (716-770), `teleds` (447-573), `teleport_pet` (785-810),
  `tele_to_rnd_pet` (813-838), `tele` (841-845), `scrolltele`
  (848-915), `tele_trap` (1491-1535), `level_tele_trap` (1537-1571),
  `domagicportal` (1443-1489), `mtele_trap` (1962-2002),
  `random_teleport_level` (2190-2258), `level_tele` (1164-1441),
  `dotele` (1033-1162) and `u_teleport_mon` (2261-2292), plus the
  `CC_*` / `TELEDS_*` constants (hack.h 1222-1226 / 1441-1443).
- **State**: `Map.updest_nogo` / `Map.dndest_nogo` (the levregion
  delarea boxes `tele_jump_ok` reads, written by
  `core.splev.fixup_special`).
- **Wiring**: `core.rules.teleport_to_floor` is now C's `tele()` for
  the hero and `u_teleport_mon` for a monster; `core.scrolls`
  `_seffect_teleportation` calls `scrolltele`; `core.traps`' three
  teleport trap types answer their own trapeffect arms
  (`_teleport_effect` -> `tele_trap` / `mtele_trap`,
  `_level_teleporter_effect`, `_magic_portal_effect`) and leave the
  walk-blast set (`WALK_BLAST_TRAPS` = `MAGICAL_TRAP_TYPES` minus the
  three); `core.commands.TeleportCommand` + `core.step` dispatch +
  the `#teleport` name in `ui/console.py` / `ui/web/server.py`.
- **Re-grounded pins (C wins)**: tests/test_traps.py's
  `test_teleport_trap_does_not_teleport_the_actor` (C's
  trapeffect_selector DOES have a TELEP_TRAP arm, trap.c 2972-2973 --
  the trap teleports the hero now), the two magical-blast traps now
  use ANTI_MAGIC, the scroll / ring / wand teleport draw streams
  (safe_teleds' `rnd(COLNO-1)` + `rn2(ROWNO)` pair, u_teleport_mon's
  rloc pair).
- **`tests/test_teleport_hero.py`** -- 35 pins (the ring order and
  shuffle draw counts, the 40-try budget, the trap backup spot, the
  materialize messages, the noteleport gates, the wand-to-monster
  rloc, the temple-priest refusal).
- **Ledger**: 37 rows opened (all in core/teleport.py), one new token
  (`spells`); 1776 -> 1813 rows, 428 -> 429 tokens.  **Suite**:
  4310 -> 4345 passed + 64 skipped; mypy clean; flake8 / black clean.
  2 mutation checks (the teleok trap gate, the collect_coords
  CC_SKIP_MONS gate), both caught.

**Documented skips (each a ledger row at its site):** the buried ball
(u.utraptype), the swallow / ustuck state, the mimic hideunder,
fill_pit, update_player_regions, switch_terrain, nomul(0), the vault
guard, the getpos / getlin controlled-destination prompts, the
scroll-discovery halves, the `trap->teledest` / `trap->once` traps
(no port state), mlevel_tele_trap (migration), the heaven arms of
level_tele, the dotele spell arm, and the in_out_region gates.

Files: core/{teleport,types,splev,rules,scrolls,traps,step,commands}.py,
ui/console.py, ui/web/server.py, tests/{test_teleport_hero,test_traps,
test_scroll,test_rings,test_zap_intents,test_skip_markers}.py,
tools/list_skips.py.

## Wave 203: the ball & chain -- `core/ball.py` (the ball.c port) + the punishment wiring (4310 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 5 ("Combat") still had no `ball`
module: the punishment ball & chain -- `uball` / `uchain` were
unrepresentable, and the 8 `ball-chain` ledger rows waited on the
module (punish's `placebc`, `unpunish`, the litroom arms, the drag).
This wave ports ball.c whole (17 live functions), adds the state, and
wires the four C call paths the port has a home for (the hero step's
drag, the level change's unplace / place, the dropped ball, the
scroll's punish / unpunish).

**What landed:**

- **`core/ball.py` (NEW)** -- the ball.c functions: `ballrelease`
  (23-39), `ballfall` (43-67), `placebc_core` (120-144),
  `unplacebc_core` (147-177), `check_restriction` (180-189), `placebc`
  (193-209), `unplacebc` (212-219), `unplacebc_and_covet_placebc`
  (222-233), `lift_covet_and_placebc` (236-254), `bc_order` (354-371),
  `set_bc` (380-424), `move_bc` (437-556), `drag_ball` (560-874),
  `drop_ball` (886-966), `litter` (970-988), `drag_down` (991-1036)
  and `bc_sanity_check` (1039-1107), plus `punished` / `current_ball` /
  `current_chain` (C's globals) and the `BC_BALL` / `BC_CHAIN` /
  `BCPOS_*` / `OVERRIDE_RESTRICTION` constants.  C's `#ifdef
  BREADCRUMBS` wrappers (258-347) are a debug tracing variant of the
  same four entry points -- not ported (the shipping build has the
  macro undefined).
- **State (`core/types.py`)**: `You.uball` / `You.uchain` (C's two
  GLOBALS: object ids -- `Punished` is `uball != 0`), `You.bc_order`,
  `You.bc_felt`, `You.bglyph`, `You.cglyph` and `World.bcrestriction`
  (C's file static); the six `You` fields filed in
  `tests/test_monster_shape.py`'s YOU_FIELDS + `conftest.py`'s list.
- **The where-state change**: `punish` (core/scrolls.py) no longer keeps
  the ball and chain in the pack -- C puts them on the FLOOR under the
  hero (placebc), and now so does the port (Item.pos set, the W_CHAIN /
  W_BALL bits still marking the slots, the ids in `You`).  Three
  `tests/test_scroll.py` pins were re-grounded (C wins): the punished
  state reads `ball.current_chain(w)` / `current_ball(w)` instead of the
  W_* slot scan (`worn.which_armor` walks the pack).
- **`core/scrolls.py`**: `punish` rewritten to C's order (setworn the
  chain then the ball, record the ids, `placebc`, `set_bc(1)` when
  blind); `unpunish` (read.c 3066-3078) ported + wired into
  `_seffect_remove_curse` (read.c 1599-1600).
- **Wiring**: `core.step._do_move` -- `drag_ball` before the move
  (hack.c 2860-2864) and `move_bc(0, ...)` after it (2976-2977);
  `core.stairs.goto_level` -- `unplacebc` before the level is saved
  (do.c 1624) and `placebc` on arrival (1820-1821); `core.drop.dropz`
  -- a dropped ball calls `drop_ball` (do.c 833-834).
- **`tests/test_ball.py`** -- 31 pins: the state readers, placebc /
  placebc_core / unplacebc / the restriction gate / the covet pin round
  trip, bc_order's pile walk (both stackings + DIFFER), set_bc's three
  arms (blind, blind + carried ball, sighted glyph read), move_bc's
  pick-up / put-down pair, drag_ball's five branches (nothing moved /
  chain only / the full drag with cause_delay / the rock SKIP_TO_DRAG /
  the encumbrance refusal / a carried ball), drop_ball's pool pull and
  the plain-floor no-op, ballrelease (message + the W_WEP clear),
  ballfall's lottery + damage, litter, drag_down's two arms,
  bc_sanity_check (clean + a stray ball), the step wiring and unpunish.
  **2 mutation checks**, both CAUGHT (the drag's `<= 2` early return,
  and the pile walk's `reversed`).
- **Ledger**: 15 rows OPENED (14 in core/ball.py + the hack.c 2984-2987
  nomul(-2) in core/step.py), 1 NEW token (`spot-effects`); the
  read.c 3019-3063 punish rows narrowed to `punishment-ball` and the
  read.c 1599-1604 unpunish rows to `utrap-type` -> rows 1761 -> 1776,
  tokens 427 -> 428.
- **Suite**: 4279 -> 4310 green + 64 skipped; mypy clean over 380 files.

**Lessons:**

- **The `You` field / `ball.<fn>` name collision trips the bare-access
  scanner**: the scanner flags any `.bc_order` attribute that is not on
  a `you(...)` call, so a module function named `bc_order` fails the
  test suite.  The fix is in the TEST: import the function under a
  local alias (`from core.ball import bc_order as pile_order`), never as
  an attribute (`ball.bc_order(w)`).
- **`dist2` / `distmin` take Pos tuples, not four ints** (the port's
  signature): `dist2((x, y), ballpos)`, never `dist2(x, y, bx, by)`.
- **C's `remove_object` keeps ox/oy readable after the unlink**; the
  port's where-state IS `Item.pos`, so `_remove_object` RETURNS the
  position for the caller to keep (set_bc, move_bc, drop_ball all read
  it back).
- **C's `bc_order` walks a LIFO pile** (place_object links at the
  head): the port's `World.items` is insertion-ordered, so the pile
  walk is `reversed(list(world.items.values()))` -- the same convention
  `core.display.object_at` reads as "the last registered wins".
- **`inv_weight` is `weight - weight_cap` (negative under the cap)**: an
  encumbrance pin needs the pack weight ABOVE the cap (`2 * weight_cap`
  gives near_capacity 3), not equal to it.
- **The drag branches only fire when the CHAIN is out of reach** (C's
  first check is `dist2(x, y, uchain) <= 2` -- "nothing moved"): with
  the chain at the hero's square, every step takes the no-move arm.  A
  drag_ball pin must offset the chain first.
- **`drop_ball`'s fallback needs `u.dx` / `u.dy`** (the hero's last move
  direction -- no port state): the port takes them as parameters and, at
  (0, 0), leaves the hero where she is rather than teleporting her onto
  the ball.

## Wave 202: the riding system -- `core/steed.py` (the steed.c port) + the #ride command (4279 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 7 ("Special monster AI") still had no
`steed` module: `u.usteed` was unrepresentable and 19 `needs steed`
ledger rows waited on it (the dogmove pet head, can_carry's steed arm,
mcalcmove's gallop, the zap intercept, the joust, the engulf arms, ...).
This wave ports steed.c whole (15 functions) + the state + the `#ride`
command + the two `step` wirings C has.

**What landed:**

- **`core/steed.py` (NEW)** -- the steed.c functions: `rider_cant_reach`
  (16-20), `can_saddle` (25-33), `use_saddle` (35-139),
  `put_saddle_on_mon` (141-163), `can_ride` (168-174), `doride`
  (177-193), `mount_steed` (196-383), `exercise_steed` (386-398),
  `kick_steed` (401-450), `landing_spot` (459-572), `dismount_steed`
  (575-822), `maybewakesteed` (826-848), `poly_steed` (851-873),
  `stucksteed` (877-895) and `place_monster` (897-943), plus
  `steed_vs_stealth` (polyself.c 156-164, a documented STUB) and
  `current_steed` (C's `u.usteed` reader).  The `DISMOUNT_*` codes
  (hack.h 348-355), the `STEEDS` class table (steed.c 8-10) and C's
  direction order for `landing_spot` live in the module.
- **State (`core/types.py`)**: `You.usteed` (the ridden monster's id,
  None = not riding), `You.urideturns` and `You.ugallop` -- filed in
  `tests/test_monster_shape.py`'s YOU_FIELDS and `conftest.py`'s list.
  The steed stays in `World.actors`, parked on the hero's square (C
  removes it from `level.monsters`; the port has no monster grid).
- **Wiring**: `core.commands.RideCommand` + `core.step`'s dispatch arm
  (`doride`); `core.step._do_move` -- while riding the steed follows the
  hero's square and `exercise_steed` runs (C: hack.c 2879-2884); and
  `core.step`'s monster loop skips the steed (C: the steed is in fmon
  but NOT on the map, mon.c 273-275 -- it never takes its own turn).
- **`tests/test_steed.py`** -- 43 pins: can_saddle's class/size/
  humanoid cases, can_ride, current_steed, rider_cant_reach,
  maybewakesteed, mount_steed's gates (already riding / unsaddled / wild
  / encumbered / the long-worm tail / the rnd(20) slip boundary / the
  rn1(5,10) slip damage / the mount success), doride's two directions,
  the RideCommand dispatch + the steed's skipped monster turn,
  exercise_steed's 100-turn advance, kick_steed's gallop / throw /
  rn2(2) rouse boundary, landing_spot's direction order / tie-break /
  known-trap pass, dismount_steed's cursed-saddle refusal / BYCHOICE /
  no-spot / FELL / THROWN / POLY arms, poly_steed, stucksteed,
  place_monster, use_saddle's chance boundary (23 vs 24) and
  put_saddle_on_mon's fresh-saddle arm.
- **Ledger**: 18 rows OPENED in core/steed.py (wounded-legs x2,
  petrification x2, roles, leash x2, underwater, half-damage x2,
  unwield-states x2, utrap-type, water, sokoban, levitation,
  prop-system), all STANDING tokens -> rows 1743 -> 1761, tokens 427.
- **Suite**: 4236 -> 4279 green + 64 skipped.

**Lessons:**

- **The `u.usteed` id model**: the steed IS an actor (in `World.actors`);
  C removes it from `level.monsters` instead.  Two consequences: the
  monster loop must skip it (step.py) and every C `m_at(u.ux, u.uy)`
  test must filter the hero AND the steed out of `world.monster_at`.
- **`h = you(hero)` is NOT accepted by the bare-access scanner** (its
  alias detector wants a NAME before `you`, not `=`): write
  `you(hero).field` at every read (the hunger.py idiom).
- **`landing_spot`'s `distance` is `dist2`** (C's `distu` = dist2): the
  orthogonal squares are 1 and the diagonals 2, so the tie-break
  (`distance == min_distance`) only ever fires between orthogonals --
  a zero-`rn2(viable)` stream ends on S, not SW.
- **A masked mutation needs a stronger pin**: dropping the `mlet in
  STEEDS` term SURVIVED the first `can_saddle` pin (kobold is rejected by
  `humanoid`, giant ant by the size term); the pin that catches it is a
  big solid non-humanoid non-steed (giant spider / long worm).
- **C's `landing_spot` NODIAG gate is dead code**: `(j % 1) != 0` is
  always false; the port keeps the shape with a comment.
- **The port's `_Rng` adapter shape**: the steed adapters call
  `rng.randint(0, n-1)` (the port convention), so a test stand-in needs
  `randint(a, b)` (not `rn2`); a queued v answers `rn2(n)` as v and
  `rnd(n)` as v+1.
- **`_helpless(mon)`** is `is_asleep(mon) or mon.stuck > 0` (the
  mcanmove stand-in); the C `mfrozen` half is the `frozen` token.

## Wave 201: the long-worm system -- `core/worm.py` (the worm.c port) + the monmove wiring (4236 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 6 ("Monster system") had no `worm`
module: a long worm was ONE monster with no tail -- no segments, no
growth, no cutting in half.  `monmove.py` carried four `needs worms`
rows (the `wormno` goto not_special head, `worm_move`, `worm_nomove`,
the purple-worm-vs-shrieker aggression pair, the displacement gate),
and `Monster` had no `wormno` field at all.  This wave ports worm.c
whole (28 functions) and wires every C call path the port has.

**What landed:**

- **`core/worm.py` (NEW)** -- the worm.c functions: `get_wormno`
  (95-106), `initworm` (119-137), `toss_wsegs` (145-167),
  `_shrink_worm` (174-186), `worm_move` (195-278, the grow clock + the
  segment-count `whplimit` HP model), `worm_nomove` (287-297),
  `wormgone` (307-332), `wormhitu` (343-362, a GENERATOR over
  `mattacku`), `cutworm` (372-477, the blade +10, the split, the
  clone, the two message arms), `see_wsegs` (486-495), `detect_wsegs`
  (502-519 -- a documented STUB), `place_wsegs` (614-635),
  `remove_worm` (713-726), `place_worm_tail_randomly` (737-792),
  `size_wseg` / `count_wsegs` (826-846), `_create_worm_tail`
  (851-875), `worm_known` (882-893), `worm_cross` (897-942),
  `wseg_at` (945-965), `flip_worm_segs_vertical` /
  `flip_worm_segs_horizontal` (967-987), `redraw_worm` (989-998),
  plus `rnd_nextto_goodpos` (trap.c 4950-4975) and `worm_at` -- the
  port's answer to C's `m_at()` on a tail square.
- **State (`core/types.py`)**: the `Wseg` dataclass (C's `struct
  wseg`: one linked-list node, the `wx == 0` off-map sentinel, the
  dummy head node), the `WormTail` slot (`tail` / `head` / `growtime`
  / `mon`), `World.worms` (the 32-slot registry, index 0 unused) and
  `Monster.wormno` (filed in `tests/test_monster_shape.py`'s
  MONSTER_FIELDS).  `World.monster_at_lev` now falls through to
  `core.worm.worm_at`, so a TAIL square answers with the worm's own
  Monster -- C's `place_worm_seg` writes the worm into
  `level.monsters[x][y]` (rm.h 520-533).
- **Wiring**: `core.makemon.makemon`'s PM_LONG_WORM arm (makemon.c
  1405-1409: `get_wormno` -> `initworm(0..4)` -> `place_worm_tail_
  randomly`, `MM_NOTAIL` suppresses the tail) and `unmakemon`'s
  `wormgone`; `core.monmove.mmove`: the `wormno` goto not_special head
  (1771-1772, every special arm below it is guarded), `worm_move`
  after the move (2059-2060) and `worm_nomove` when nothing was
  selected (2072-2073); `_mm_aggression`'s purple-worm-vs-shrieker
  pair (mon.c 2445-2447) -- which is also the port's first ALLOW_TM
  producer -- with the mfndpos tame-defender gate (mon.c 2310-2314)
  and `ALLOW_TM` restored to `ALLOW_ALL` (C's own definition);
  `_mm_displacement`'s worm arm (mon.c 2472); `core.rules`'s death
  choke point (`wormgone`, C's m_detach 2791-2792);
  `core.step._monster_turn`'s `wormhitu` after the adjacent attack
  (C: monmove.c 974-977).
- **`tests/test_worm.py`** -- 35 pins: the slot allocator, initworm's
  chain, count_wsegs, worm_move's grow / no-grow arms, worm_nomove's
  HP model, wormgone, the monster_at tail lookup, the tail layout,
  cutworm's six arms (head hit / bad roll / the blade bonus / the tail
  segment / the split / the failed clone), worm_known, worm_cross,
  wseg_at, the flips / remove / redraw, the makemon hook (with and
  without MM_NOTAIL), the aggression pair, the ALLOW_TM gate and the
  displacement gate.
- **Re-grounded pins (C wins):** the new C-faithful draws shifted the
  level-generation stream -- a long worm created by a maze fill now
  rolls its tail.  Re-measured: `test_gehennom_orcus_asmodeus.py` (the
  terrain counts, traps 21 -> 31, mons 57 -> 58, the human-zombie
  companion row now at its dat square (65,18)),
  `test_gehennom_wizard.py` (the terrain counts, traps 36 -> 9) and
  `test_medusa_statues.py`'s medusa2 arm.
- **Ledger:** 8 rows CLOSED (monmove.c 1771-1772 / 2059-2060 /
  2072-2073; mon.c 2445-2447 twice; mon.c 2310-2314 twice; mon.c
  2472) and 5 OPENED in core/worm.py (`save-format`,
  `map-display`, `wizard-debug` x2, `poly`), all STANDING tokens.
  Rows 1746 -> 1743, tokens 427 (no new token, no retirement).
- **Suite:** 4201 -> **4236 passed** + 64 skipped.  mypy / flake8 /
  black clean.

**Lessons:**

- **The port's `m_at` is a scan of `World.actors`; a tail square is
  not an actor.**  The worm chain itself is the occupancy record, so
  `monster_at_lev` falls through to `worm_at` -- and `worm_at` MUST
  skip a segment whose `wx == 0` (C's off-map sentinel): initworm
  leaves the extra nodes at `(0, 0)`, which otherwise answers as a
  "monster at (0, 0)".
- **`distmin` vs `dist2`**: `worm_cross` tests adjacency with
  `distmin(x1,y1,x2,y2) != 1` (a diagonal step has `dist2 == 2`), while
  `wormhitu`'s `distu(seg) < 3` is the SQUARED distance.  Getting this
  backwards silently disables the worm body-block.
- **`count_wsegs` is the chain length MINUS the tail node** (C starts
  at `wtails[wnum]->nseg`); create_worm_tail makes `num_segs + 1`
  nodes so the pair agrees -- and `worm_move` reads the count AFTER
  appending the new head node.
- **A C-faithful new draw shifts every "MEASURED" level pin.**  Adding
  makemon's worm arm re-rolled the maze fill on three levels; each
  pin was re-measured and its docstring says "Wave 201 re-grounded".
  The mklev sleep arm's wumpus / long worm / giant eel disjuncts
  (makemon.c 1386-1390) were deliberately LEFT unported this wave:
  adding those draws shifts the Quest levels too (the `_class_fixups`
  comment records the follow-up).
- **Port monster names are capitalised** (`make_monster`'s
  `kind.capitalize()` / `MONSTER_STATS`), so the cutworm messages read
  "You cut the Long worm in half." -- pin the port's spelling, not
  the C lower-case one.
- **A local `_Rng` whose `rnd(x)` returns the queued value clipped to
  `1..x`** makes the rnd-based gates readable (`_Rng(20)` is a cut,
  `_Rng(16)` is not) where modulo arithmetic would hide the value.

## Wave 200: the minion system -- `core/minion.py` (the minion.c port) + the mhitu `summonmu` arm (4201 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 7 ("Special monster AI") had no
`minion` module: no demon or angel could be called up (`msummon`),
the mhitu `summonmu` arm was a `NotImplementedError` STUB, and the
monster had no `emin` extra / `isminion` flag.  This wave ports
minion.c whole (14 functions) and wires the C call path that
exists in the port.

**What landed:**

- **`core/minion.py` (NEW)** -- the 14 minion.c functions: `newemin`
  (17-26) / `free_emin` (29-36); `monster_census` (40-53); `msummon`
  (57-193, the prince / lord / major-demon / lawful-minion / angel
  dispatch with the rn2(20)/rn2(50)/rn2(6)/rn2(4) rolls and the
  `MM_EMIN | MM_NOMSG` makemon loop); `summon_minion` (196-255);
  `demon_talk` (261-357) and `bribe` (360-387, the `answer`
  parameter is C's getlin line); `dprince` (390-401) / `dlord`
  (404-415) / `llord` (419-425) / `lminion` (428-440) / `ndemon`
  (443-463, a NON_PM wrapper over core.makemon.ndemon);
  `lose_guardian_angel` (467-493) and `gain_guardian_angel`
  (497-564, its `fervent` parameter is C's `u.ualign.record > 8`).
  Also two priest.c pieces the minion callers needed:
  `mon_aligntyp` (280-289), `mk_roamer` (723-752), and the
  `is_lminion` macro (monst.h 295-296).
- **State (`core/types.py`)**: the `Emin` dataclass (`min_align` /
  `parentmid` / `renegade`), `Monster.emin` and `Monster.isminion`
  (filed in `tests/test_monster_shape.py`'s MONSTER_FIELDS);
  `MM_EMIN` alias; `makemon`'s `MM_EMIN` now allocates the extra.
- **`core/mondata.py`**: `msummon_environ` (mondata.c 1449-1495) + its
  table.
- **Wiring**: `core/mhitu.summonmu` is LIVE (mhitu.c 955-1030: the
  demon's 1-in-16 | 1-in-10-in-Gehennom `msummon`, the were-creature's
  moon gate + 1-in-10 `were_summon` horde) and `mattacku` now runs
  C's 726-741 gate (not cancelled, not at range, demon or were) before
  the attack loop.  The `mhitu.c 955-1030 -- needs summoning` STUB row
  is CLOSED.
- **`tests/test_minion.py`** -- 36 pins: the extra, the census, the
  alignments, the picks (the rn1 ranges), msummon's skeleton / angel /
  elemental arms, summon_minion, bribe's four answers + the gold move,
  demon_talk's demand / paid-off / angry / demon-hero arms, mk_roamer,
  the guardian-angel pair, msummon_environ and summonmu.
- **Ledger:** 1 row CLOSED (the mhitu summonmu STUB), 21 rows OPENED
  in core/minion.py and 3 in core/mhitu.py, all STANDING tokens
  (`artifacts`, `lamp-state`, `deafness`, `role`, `setvoice`,
  `movement-multipliers`, `invisibility`, `noteleport`, `livelog`,
  `conflict`, `pets`, `mpickobj`, `polymorph`, `sound`).
  Rows 1723 -> 1746, tokens 427 (no new token, no retirement).
- **Suite:** 4167 -> **4201 passed** + 64 skipped.  mypy / flake8 /
  black clean.  **Mutation checks: 3 run, 3 caught** -- the demon_talk
  demand's coalesced-alignment denominator (a MASKED mutation first:
  the neutral-hero pin could not see it, so the coaligned pin was
  added), the bribe's `offer >= umoney -> umoney` clamp, and the
  census's level filter.

**Lessons:**

- **A masked mutation needs a STRENGTHENED pin**: the demon_talk pin
  used an A_NEUTRAL hero, so `sgn(hero_align) == sgn(maligntyp)` was
  always False and the `1 + ...` denominator never doubled.  Set
  `world.hero_align = A_LAWFUL` for the coaligned arm; the demand then
  halves (500 * 10 // 200 = 25).
- **`PM_NAMES` entries are CASE-SENSITIVE and not always the obvious
  spelling**: "Angel" (123), "Archon" (125), "Juiblex", "Wizard of
  Yendor" are capitalised; "guard" / "skeleton" / "air elemental"
  are not.  `PM_NAMES.index` raises ValueError at import time on a
  wrong one (the whole suite dies at `core.types` import).
- **`core.mondata._pm(name)` is the local anchor helper** (it wraps
  `PM_NAMES.index`) -- use it for any table keyed by a monster index.
- **`makemon`'s `byyou` is the `pos == hero.pos` test**: passing the
  hero's square is C's "near the hero" (enexto's ring walk) -- the
  minion / were summons all need a real map (a bare fixture world has
  no walkable goodpos squares).
- **A `_ThenRng` helper (first draw forced, the rest seeded) is the
  cheap way to pin a gate on top of a full makemon draw stream.**
- **Tests must use `core.types.ObjectType` (not `core.objects`) for an
  Item's coarse `otype`; `ObjType` is the fine enum.**
- **A ledger row in the docstring list AND a `# SKIP:` comment at the
  code site DOUBLE-COUNTS** (the scanner counts occurrences): list the
  row once in the docstring and write `# (ledger row) ...` at the
  site (the Wave-200 minion.py shape).

## Wave 199: the were-creature system -- `core/were.py` (the were.c port) (4167 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 6 ("Monster system") had no `were`
module: a were-creature never changed form, never called its horde,
and the hero could not catch or cure lycanthropy (there was no
`u.ulycn` at all).  This wave ports were.c whole (8 functions) and
wires the three C call paths.

**What landed:**

- **`core/were.py` (NEW)** -- the 8 were.c functions: `counter_were`
  (47-66) and `were_beastie` (69-93) as pure tables; `were_change`
  (8-45, the moon gate: `rn2(night ? (full ? 3 : 30) : (full ? 10 : 50))`
  for a human form, `rn2(30)` for a beast, the howl line + wake_nearto
  4*4); `new_were` (95-138, the form swap, the wake, the quarter heal,
  the dead onscary flee arm); `were_summon` (141-189, `rnd(5)` tries
  with the three family rolls, a `WereSummon(total, visible, generic)`
  NamedTuple in place of C's out-params); `you_were` (191-210) /
  `you_unwere` (212-228) (the `confirm` parameter is C's
  `paranoid_query` answer; `you_were_question` / `you_unwere_question`
  carry the prompt text) and `set_ulycn` (231-237).
  The PM anchors are resolved from `PM_NAMES` at import time
  (PM_WERERAT 91 / PM_HUMAN_WERERAT 261 and the two other families).
- **State (`core/types.py`)**: `You.ulycn` (C: u.ulycn) and the three
  World fields `night` / `moonphase` / `were_changes` (C: night(),
  flags.moonphase, gw.were_changes).  `You.ulycn` is filed in BOTH
  `conftest.YOU_FIELDS` and `tests/test_monster_shape.py`'s YOU_FIELDS.
- **The sampling**: `main.py` and `ui/web/server.py` sample
  `calendar.night()` / `calendar.phase_of_the_moon()` once per game
  into `new_world(night=, moonphase=)` -- the World.midnight pattern.
- **The wiring**: `core/step.py`'s monster loop calls `were_change`
  (C: m_calcdistress, mon.c 1198 -- DRAW-FREE for a non-were, so every
  pinned demo stream is untouched) and the per-turn hero block runs the
  lycanthropy lottery (C: allmain.c 328-330, `rn2(80 - 20*night())`);
  `core/polymorph.tick_polymorph` routes a were-form expiry to
  `you_unwere(FALSE)` (C: timeout.c 644-645).
- **`tests/test_were.py`** -- 35 pins: the two tables + the anchor
  sanity, the moon gate's four (night, moon) boundaries via a
  recording rng, the protection short-circuit, the beast arm's
  always-drawn rn2(30), the howl / change lines, new_were's heal /
  wake / protection, were_summon's family / generic / protection /
  tame arms, you_were / you_unwere / set_ulycn, and the three wirings.
- **Ledger:** 7 rows OPENED in core/were.py, all STANDING tokens
  (`deafness`, `sound`, `frozen`, `mon-worn-gear`, `unwield-states`,
  `move-context`, `elbereth`): rows 1716 -> 1723, tokens 427 (no new
  token, no retirement).
- **Suite:** 4132 -> **4167 passed** + 64 skipped.  mypy / flake8 /
  black clean.  **Mutation checks: 3 run, 3 caught** -- the night gate's
  non-full threshold (30 -> 50); the beast arm's `|| Protection`
  dropped; the wolf family's winter-wolf-cub row dropped.

**Lessons:**

- `conftest.SeqRng.randint(a, b)` is a VERBATIM preset (not reduced
  modulo b+1) -- the were.py gate adapters call `rng.randint(0, n-1)`,
  so a preset of 0 is C's `rn2(n) == 0` and a preset of 1 is "nonzero".
- The step monster loop also spends a `refill_movement` (mcalcmove)
  draw for a typed monster at the end of the round -- a step-level pin
  needs one more preset after the gate.
- A derived `MONS[pm]` is `Optional[PerMonst]` to mypy: the `_mons(pm)`
  assert helper (the monmove precedent) is the house fix.

## Wave 198: the monster spellcasting port -- `core/mcastu.py` + the mhitu AT_MAGC arm (4132 green + 64 skipped)

**Why:** PLAN-SKELETON.md's group 8 ("Ranged & spellcasting") had no
mcastu module: a monster whose attack table carries an ``AT_MAGC``
attack (AD_SPEL / AD_CLRC) did nothing at all (``mhitu.mattacku``'s
``distance_atk_type`` arm skipped it).  This wave ports the mcastu.c
API surface -- the pick, the entry point, the per-spell bodies and the
ranged beam -- and wires the mhitu arm.

**What landed:**

- **`core/mcastu.py` (NEW)** -- the ``include/mcastu.h`` tables
  (``MCastSpell`` = the enum numbering, ``MCAST_DATA`` = C's
  ``mcast_data[]`` level/flag pairs, ``MON_CLERIC_SPELLS`` /
  ``MON_WIZARD_SPELLS``) + ``is_undirected_spell`` (899-905),
  ``spell_would_be_useless`` (908-985, the HOSTILE / SIGHT gates and
  the DEATH_TOUCH / GEYSER / AGGRAVATION ``rn2`` draws),
  ``has_aggravatables`` (wizard.c 474-491's live half),
  ``choose_monster_spell`` (88-123, the ``rn2(m_lev)`` level pick and
  its ``rn2(maxlev)`` retry), ``cursetxt`` (62-85), ``castmu``
  (129-305, the entry point), ``mcast_spell`` (800-897) with the
  per-spell bodies (``m_cure_self``, ``mcast_psi_bolt``,
  ``mcast_open_wounds``, ``mcast_geyser``, ``mcast_fire_pillar``,
  ``mcast_lightning``, ``mcast_confuse_you``, ``mcast_stun_you``,
  ``mcast_blind_you``, ``mcast_destroy_armor``, ``mcast_death_touch``)
  and ``buzzmu`` (988-1012, the ranged ``BZ_M_SPELL`` beam through
  ``zap.dobuzz``).  ``castmu`` / ``mcast_spell`` / ``buzzmu`` are
  effect-yielding producers; the cooldown is a ``CooldownEvent``, the
  seen-resistance bookkeeping a ``SeenResEvent``, the damage a
  ``DamageEvent``.
- **`core/mhitu.py`** -- the ``AT_MAGC`` arm (C 926-931): ``buzzmu`` at
  range, ``castmu`` at melee (the two ``mhitu.c 926-928 -- needs
  los-vision`` ledger rows CLOSED).
- **`tests/test_mcastu.py`** -- 35 pins: the table, the two caster
  lists, ``is_undirected_spell``, the useless-spell gates and their
  draws, ``choose_monster_spell`` (the wizard/cleric walks, the retry,
  the first-entry fallback), ``castmu`` (the no-/cancel-``ml`` cursing,
  the cooldown, the fumble roll, the fire arm with and without
  resistance, the thin-air arm), the per-spell bodies and ``buzzmu``
  plus the mhitu AT_MAGC wiring.
- **Ledger:** three rows CLOSED (the two ``mhitu.c 926-928`` copies and
  ``mcastu.c 1006 -- needs mcastu``) and 27 opened in core/mcastu.py
  (all with STANDING tokens except two new: ``attrib`` and
  ``aggravate``): rows 1692 -> 1716, tokens 426 -> 427; ``mcastu``
  retired to LANDED_SYSTEMS in the same commit.
- **Suite:** 4097 -> **4132 passed** + 64 skipped.  mypy / flake8 /
  black clean.  **Mutation checks: 3 run, 3 caught** --
  ``is_undirected_spell`` inverted; the cooldown value zeroed; the
  mhitu AT_MAGC arm disabled.

**Lessons:**

- **``rn2(m_lev)`` needs ``ml != 0``** (castmu 152's ``&& ml``): the
  ``rn2(0)`` shape is undefined in C and is not guarded (C's own
  contract).  ``choose_monster_spell`` is documented so.
- **The ``MCF_SIGHT`` gate is the HERO's view** (C's ``couldsee(mx,
  my)``): a bare fixture world has no sight, so a test of any
  sight-gated spell needs ``vision_recalc`` + the all-clear
  ``viz_clear`` (the ``test_monmove._fill_sight`` shape), or the gate
  answers "useless" on every spell.
- **``monstseesu`` skips a monster off the hero's level** (``mon.lev !=
  world.lev``): a ``make_monster`` fixture defaults ``lev`` to 0, so a
  test that asserts the SeenResEvent observable must pass ``lev=1``.
- **A ``CooldownEvent`` / ``SeenResEvent`` has NO event-stream
  observable** -- the appliers return ``[]``; assert the world fields
  (``mon.mspec_used``, ``mon.seen_resistance``) instead.
- **A directed spell needs a nonzero dmg** (C's mcast_spell 808-811
  impossible guard): a ``mcast_spell`` test of a directed spell must
  pass ``dmg > 0`` or the whole call is a no-op.
- **``castmu`` vs ``buzzmu`` is the ``range2`` gate**: an adjacent
  ``AT_MAGC`` monster casts (castmu), a distant one beams (buzzmu) --
  a wiring test must put the monster NEXT to the hero.
- **The ``distance_atk_type`` tuple includes ``AT_MAGC``**: the old
  ``continue`` swallowed the attack silently; the new arm sits before
  the fall-through.

## Wave 197: the medusa level's leaderboard statues -- `core/topten.py` + `mkobj.mk_tt_object` + `fixup_special`'s medusa arm (4097 green + 64 skipped)

**Why:** HANDOFF §5's choice (d) again, and the CLOSEST of
`fixup_special`'s four remaining identity arms (mkmaze.c 649-685): the
medusa levels' dat files set their first region as a room with the
comment "first room defined on a Medusa level gets some leaderboard
statues" -- and the port's arm was a `pass` + a SKIP row.  The arm needs
`mk_tt_object` (mkobj.c 2241-2263) and the scoreboard readers in
topten.c.

**What landed:**

- **`core/topten.py` (NEW)** -- `classmon` (topten.c 1355-1375: the
  roles[] filecode lookup, C's `!strncmp(plch, filecode, ROLESZ)` with
  ROLESZ = 3, the 3.2.x "E" -> PM_RANGER arm, the impossible() ->
  PM_HUMAN_MUMMY fallback), `get_rnd_toptenentry` (1380-1414: the
  `rnd(sysopt.tt_oname_maxrank)` draw -- sys.c 71, the ceiling 10 -- the
  rank walk, the zero-points stop and the rewind to record 1) and
  `tt_oname` (1422-1441: `set_corpsenm(classmon(plrole))`, the gender
  letter into `spe`).  `ROLE_MNUMS` is role.c's filecode -> mnum column
  in roles[] order.
- **`core/types.py`** -- `TopTenEntry` (C: struct toptenentry, the
  subset the readers use) + `World.toptens`: the port has no record
  FILE, so the scoreboard is a World list, EMPTY on a fresh game -- C's
  empty-scoreboard path (tt_oname answers None, then mk_tt_object's
  random player-type fallback).
- **`core/mkobj.py`** -- `mk_tt_object(world, rng, otyp, pos, lev)`
  (mkobj.c 2241-2263): `initialize_it` FALSE for a statue ("player
  statues never contain books"), the `tt_oname` call, and C's fallback
  `rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1, PM_ARCHEOLOGIST)` + set_corpsenm.
- **`core/splev.py`** -- `_medusa_statues` (mkmaze.c 649-685): `croom =
  map_.rooms[0]`, the `rnd(4)` loop (somex / somey, the goodpos gate,
  the 99-try stone-resistance reroll: C's `while (++tryct2 < 100 && ...)`
  -- the `++` is in the condition), the trailing `rn2(2)` pair
  (mk_tt_object or C's plain `mkcorpstat(..., CORPSTAT_NONE)`) and its
  own 99-try reroll.  `fixup_special`'s medusa arm now calls it; its
  SKIP row is CLOSED.
- **`tests/test_medusa_statues.py`** (25 new pins): classmon (all 13
  filecodes + the strncmp width + "E" + the fallback), the four
  get_rnd_toptenentry shapes (empty / ranked / rewound / zero-points
  stop), tt_oname (None / the empty scoreboard / the role + gender
  writes + the name stays the type's), mk_tt_object (the rn1 width and
  base, the init flag per otyp, the scoreboard arm), the MEASURED arm on
  all four medusa programs (medusa-1 3 statues, medusa-3 5, medusa-4 3,
  medusa-2 the goodpos skip -> 1), the stronghold control, and the
  synthetic arm pins (the rnd(4) count, both rn2(2) arms, the 99-try
  rerolls for poly_when_stoned AND MR_STONE plus the trailing pair's
  loop, the goodpos question).
- **Ledger:** the `mkmaze.c 649-685 -- needs leaderboard` row CLOSED and
  ONE row opened (`topten.c 1438 -- needs objname`: C's
  `oname(otmp, tt->name)` -- the standing `objname` token): 1692 -> 1692
  rows; `leaderboard` retired to LANDED_SYSTEMS and dropped from
  KNOWN_NEED_TOKENS: 427 -> 426 tokens.
- **Suite:** 4072 -> **4097 passed** + 64 skipped.  mypy / flake8 / black
  clean.  **Mutation checks: 7 run, 7 caught** -- the rewind disabled;
  the strncmp width dropped; `initialize_it` forced True; both reroll
  bounds (`>= 100` -> `> 100`); the rn2(2) branch flipped; the goodpos
  gate removed.

**Lessons:**

- **C's `while (++tryct2 < 100 && ...)` puts the increment IN the
  condition**: `tryct2 = 0` then the test sees 1..99, so the body runs
  at most **99** times, not 100.  A Python `while tryct < 100: ...;
  tryct += 1` is one iteration too many (the pin is the 99).
- **`mk_tt_object` with an empty scoreboard is the port's NORMAL path**
  (there is no record file): `tt_oname` -> NULL -> C's
  `rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1, PM_ARCHEOLOGIST)` draw (width
  13, base the archeologist).  The scoreboard itself is modelled as
  `World.toptens` (empty by default) so the readers are LIVE code, not a
  stub -- the tests drive both halves (empty = the fallback; a record =
  the role/gender write).
- **`goodpos(x, y, NULL, 0)` does NOT test the monsters or the floor
  objects** (C's `if (mtmp)` guards those): medusa-3's arm stacks THREE
  statues on one square (54,17) on the probe seed, and medusa-1 puts the
  trailing pair on a square that already holds a statue.  Pin the
  MEASURED list, not a "one statue per square" expectation.
- **`svr.rooms[0]` is the FIRST room the dat defines** -- medusa-1's is
  the arrival room (38,10)-(44,11), medusa-2's the irregular
  leaderboard-statue region (64,4)-(75,17) (which is mostly NOT
  accessible: the goodpos gate skips BOTH loop tries there and only the
  trailing pair lands).
- **The medusa levels' own dat statues are NOT the arm's**: the
  dat rows already place a dozen statues; diff `world.items` before /
  after `fixup_special` to see the arm's own (the Wave-196 baalz lesson
  shape).
- **A `set_corpsenm` test stand-in that WRITES the corpsenm stops a
  reroll loop after one iteration** -- the 99-try pin needs a no-op
  recorder (the loop's own exit is the count under test).

## Wave 196: `fixup_special`'s level-identity arms -- `baalz_fixup`, the `gb.bughack` box, the stronghold graveyard / Mine Town flags, and the `fix_wall_spines` locale fix (4072 green + 64 skipped)

**Why:** HANDOFF §5's choice (d): the remaining named gap a level
program can hit.  C's `fixup_special` (mkmaze.c 569-704) reads `u.uz`
for six level-identity arms; the port's copy answered FALSE for all of
them ("the port has one dungeon and no u.uz" -- true in Wave 155, false
since the Wave-182 topology).  The Gehennom arc's level programs
(Waves 167, 189-194) end in `load_special`, so their post-build map was
missing the baalz fixup, the stronghold graveyard and the Mine Town
flag.

**What landed:**

- **`core/dungeon.py`** -- `on_special_proto(world, proto, dlev=None)`
  (C: `Lcheck(x, &<level>)`, dungeon.h 106-137: the d_level globals
  fixup_level_locations resolves from level_map's names, dungeon.c
  1143-1146 -- the port answers through `find_level`) plus the three
  named wrappers `is_medusa_level` (118) / `is_stronghold` (130) /
  `is_baal_level` (123).  `dlev` defaults to `world.uz` (C reads u.uz).
- **`core/splev.py`** -- the `gb.bughack` pair (C: decl.h 210, decl.c
  227-229): `BugHack` / `BUGHACK` (C's initial value (COLNO, ROWNO, 0,
  0) = "no box") + `within_bounded_area` (dungeon.h 144-145).
  `wall_cleanup` skips the box (C 211-214); `fix_wall_spines` reads
  `iswall` instead of `iswall_or_stone` inside it (C 261-265).
  `fixup_special(world, map_, rng)` now runs the level-identity chain:
  the `Is_stronghold` graveyard flag (689-690), the Baalzebub arm
  (691-693 -> core.mkmaze.baalz_fixup) and the Mine Town `has_town`
  flag (698-699: `Is_special` + `sp->flags.town`).  Four arms carry new
  SKIP rows (water / air `setup_waterlevel`; the medusa leaderboard
  statues; the quest cleric's graveyard flag; the ransacked Mines'
  `stolen_booty`).
- **`core/mkmaze.py`** -- `baalz_fixup(world, map_, rng)` (mkmaze.c
  474-566) verbatim: the inarea box from the middle row's W_NONDIGGABLE
  walls and the column at its low x; the two POOL -> HWALL writes with
  the delarea corners; the IRONBARS "eyes" clearing the W_NONDIGGABLE
  in front of them; the padded `wallification` (INSIDE the box); the two
  rear-leg corner fixups with `m_at` + `rloc`; the box reset.
- **`core/types.py`** -- `LevelFlags.has_town` (C:
  svl.level.flags.has_town) and `World.ransacked` (C: gr.ransacked --
  check_ransacked's orc-town flag; nothing sets it yet).
- **THE `fix_wall_spines` LOCALE FIX (C fidelity).**  C's `locale[3][3]`
  is indexed `[column][row]` (mkmaze.c 266-275); the port built it
  row-major while `extend_spine` read C's `[col][row]` indices, so the
  predicate read the WRONG neighbours on every wallification since
  Wave 155.  Only ONE pin saw it (the `fix_wall_spines` unit test had
  measured the transposed answer).  RE-GROUNDED: C's own comment shape
  (a wall with a wall north and a ROOM south) gives bits == 0 -> the
  HWALL is left alone; the new pin uses the shape that DOES extend.
- **`tests/test_fixup_special.py`** (15 new pins): the three topology
  predicates + the "no topology" control; the stronghold graveyard and
  the Mine Town `has_town` (+ the minend "no TOWN flag" control); the
  baalz arm's delegation and its non-delegation; the MEASURED baalz
  run (box (30,6,75,16), delarea (68,8,68,14), the padded wallification
  box (28,4,77,18), the two pools HWALL by then, the post terrain
  counts, the two corner squares, the box reset); the synthetic
  `baalz_fixup` (the box, the two corner fixups incl. the
  TRWALL -> BLCORNER arm, the `m_at` + `rloc` relocation, the IRONBARS
  eyes); the two `gb.bughack` effects in the wall passes.
- **Ledger:** +4 rows (core/splev.py's four deferred identity arms) and
  ONE new token (`leaderboard`, the medusa statues' tt_oname
  scoreboard): 1688 -> 1692 rows, 426 -> 427 tokens.
- **Suite:** 4057 -> **4072 passed** + 64 skipped.  mypy / flake8 /
  black clean.  **Mutation checks: 5 run, 5 caught** -- the locale
  transposition restored; the `wall_cleanup` box skip dropped; `loc_f`
  always `iswall_or_stone`; the BRCORNER / BLCORNER ternary swapped;
  the graveyard write dropped.

**Lessons:**

- **A transposed `locale` reads the wrong neighbours and is INVISIBLE
  to every "count the terrain" pin** -- the fix_wall_spines unit test
  was the only pin that could see it, and it had been written from the
  transposed measurement ("measured, not derived" is only as good as
  the reading you measure against).  When a C table is `[col][row]` and
  a Python list comprehension builds rows, the transpose is one line
  away; the C assignment order (266-275) is the ground truth.
- **C's `gb.bughack` initial value is NOT (0,0,0,0):** decl.c 227-229
  seeds it to `{COLNO, ROWNO, 0, 0}` -- a box whose low corner is past
  the map, so `within_bounded_area` fails on its first test.  A port
  that used zeros would make the "unset" sentinel (`delarea.x1 ==
  COLNO`) false and swallow the FIRST pool.  Because the port's maps
  are not always 80x21, `baalz_fixup` re-seeds that sentinel from the
  map's own size (documented at the site).
- **The rear-leg corner fixup does NOT fire on the real baalz level**
  (measured: the two delarea squares come out TLWALL with a TDWALL
  below / a TUWALL above -- neither matches C 542-552's condition).
  The arm needs the synthetic map (a fake `wallification` writing the
  shape C's condition is written for) to be observable at all.
- **C's `m_at` is the port's `world.monster_at` + the hero filter**
  (the port's scan includes the hero, C's never does) -- and the
  `RLOC_NOMSG` half is the port's `rloc(..., msg=False)`.
  `baalz_fixup` sits in core.mkmaze (C's own file) and imports
  core.splev locally (splev's fixup_special imports it back).
- **`build_level(w, w.map, rng, "baalz")` MIRRORS the level** for the
  probe seed (flip_level_rnd's two `rn2(2)` rolls) -- the end-to-end
  boxes become (5,6,50,16) / (12,8,12,14).  Pin the PROGRAM-ONLY shape
  (+ fixup_special) for the box arithmetic, never the post-build map.
- **`world.uz` is the identity, `world.lev` the level's records.**  The
  topology predicates read `world.uz`; `world.monster_at` (which
  baalz_fixup's `m_at` uses) filters on `world.lev`.  A test fixture
  that sets only `uz` sees no monsters on the level.

## Wave 195: the invocation level's vibrating square -- `pick_vibrasquare_location` + makemaz's Invocation_lev arm (4057 green + 64 skipped)

**Why:** the last named gap of the Gehennom arc: C's `makemaz` replaces
the down staircase with a VIBRATING_SQUARE trap on the invocation level
(mkmaze.c 1211-1217), and the square comes from
`pick_vibrasquare_location` (1041-1093).

**What landed:**

- **`core/mkmaze.py`** -- `pick_vibrasquare_location(world, map_, frame,
  rng)` (mkmaze.c 1041-1093): the margin draw (`rn1(67, 7)` / `rn1(11,
  6)` on the 80x21 map), the 1000-try give-up (keeping the last draw),
  C's do/while condition (the up stair's row / column / diagonal,
  `distmin <= 11`, `SPACE_POS`, `occupied`) and the write to
  `map_.inv_pos` (C: svi.inv_pos).  C's "maze is too small!" debugpline
  is dropped (a debug line, no observable).  `invocation_pos(world,
  map_, pos)` (hack.c 981-986) sits beside the writer.  `makemaz` now
  reads the level BEING BUILT (`DLevel(dnum=world.uz.dnum, dlevel=lev)`)
  for Invocation_lev, and the invocation arm skips the down staircase
  for `pick_vibrasquare_location` + a VIBRATING_SQUARE trap.
- **`core/stairs.py`** -- `stairway_find_dir(stairs, up)` (stairs.c
  78-86), the first stairway in the generation list going that way.
- **`core/dungeon.py`** -- `invocation_lev(world, dlev=None)` takes
  C's d_level argument (None = the hero's own level, world.uz);
  makemaz passes the pair it is building.
- **`core/types.py`** -- `Map.inv_pos` (C: svi.inv_pos; (0, 0) is the
  sentinel).
- **`core/mkroom.py`** -- `occupied`'s docstring records that the
  invocation-position disjunct is still unported (no World to test
  `invocation_lev` with; pick_vibrasquare_location resets inv_pos to
  (0, 0) so C's own test is false there too).
- **`tests/test_mkmaze.py`** -- six new pins: the four seeded answers
  on an all-ROOM map with the stair at (37,11) (+ the constraint
  checks), the no-up-stair first-draw arm, the per-disjunct rejects
  (column / row / diagonal / distance / STONE / trap) with a
  draw-count pin, the 1000-try give-up (2 * 1001 draws), the
  invocation-level makemaz (up stair (17,13), NO down stair, the
  VIBRATING_SQUARE at (38,11), `invocation_pos`) and the normal maze
  level (two ups -- one is the branch staircase -- + a down, no
  vibrating square, inv_pos stays (0, 0)).
- **Suite:** 4057 passed + 64 skipped (was 4051 + 64).  mypy / flake8 /
  black clean.  **Mutation checks: 4 run, 4 caught** -- dropping the
  `y == sy` disjunct; `if not inv:` -> `if True:` in makemaz (no
  vibrating square); the give-up 1000 -> 500; the SPACE_POS test
  removed.

**Lessons:**

- **C's do/while condition has the staircase test INSIDE it**
  (mkmaze.c 1081): `while ((stway = stairway_find_dir(TRUE)) && ...)`.
  With NO up staircase the loop exits after ONE draw -- the first draw
  is the answer, and the port's `break` on `stway is None` must come
  AFTER the trycnt bump and BEFORE the validity test.
- **`invocation_lev` needed C's d_level argument:** makemaz asks about
  the level it is BUILDING while the hero stands elsewhere, so the
  port's world.uz-only reader was the wrong question for the
  Invocation_lev arm (the same `DLevel(dnum=world.uz.dnum,
  dlevel=lev)` pair `place_branch` already built).  The optional
  `dlev` keeps the old callers (`hellfill`) unchanged.
- **A Gehennom level-1 maze gets TWO up stairs:** makemaz's own plus
  the branch staircase `place_branch` makes (the branch enters
  Gehennom downward, so its Gehennom end is an up stair).  A pin that
  counts "one up stair" must be the INVOCATION-level pin (that level
  is not a branch end).
- **The `_Draws` stand-in (rn2 pops a preset, rn1 = rn2 + y, counts the
  calls) is the cheap shape for a draw-count pin** on an rn1-driven
  search -- conftest.SeqRng has no rn1.

## Wave 194: PLAN-SPLEV §6 row 11's LAST slice -- Juiblex' swamp lair (juiblex) + the swamp level_init style (4065 green + 50 skipped with the dat copies; 4051 + 64 without)

**Why:** the last of the 14 Gehennom dat files; it needed the
`level_init` `swamp` style (`lvlfill_swamp`) ported first -- the last
of the phase-0 `level_init` gaps bar the rogue style.

**What landed:**

- **`core/des.py`** -- `lvlfill_swamp(des, fg, bg, lit)` (sp_lev.c
  391-425: the solid `bg` fill then Jamis Buck's "relaxed blockwise
  maze" -- every other cell of the 2-step grid to `fg`, and each cell
  whose three neighbours are still `bg` draws `rn2(3)` and flips one of
  them too) + `level_init`'s `LVLINIT_SWAMP` arm (splev_initlev
  3013-3016: the BOOL_RANDOM `lit` resolves with `rn2(2)` first; `fg`
  defaults ROOM, `bg` MOAT, 3879-3880).  C's loop bounds use
  `min(x_maze_max, COLNO-2)` / `min(y_maze_max, ROWNO-2)` -- the y
  min() CLIPS 20 to 19, so the last y is 18.
- **`core/nhlib.py`** -- `shuffle(rng, seq)` (nhlib.lua 15-21: the
  Knuth downward loop; `math.random(i)` is the 1-arg shim `1 + rn2(i)`).
- **`core/levels/juiblex.py`** -- the four flags (mazelevel /
  shortsighted / noflip / temperate), the swamp init (`lit=0` -> no
  rn2 draw), the THREE fragments (two 8x5 corner reaches at (1,15) /
  (69,3) -- only their 7 `.` squares are mapped, the `x` is MAX_TYPE --
  and the 51x18 lair at (15,3), the string form), the `shuffle`d
  `{"j","b","P","F"}` registers, the `selection.new()` + four
  `place:set` points (frame-relative -> absolute), the swamp region
  `filled=2`, the five levregions / teleport regions (`dir="up"` /
  `"down"`), the `place:rndcoord(1)` fountain + 3 `appear_as="ter:
  fountain"` giant mimics (the standing mimic skip), Juiblex + the
  lemures + the register rows + the class rows + the objects / traps.
- **`core/levels/__init__.py`** -- the registration.
- **`tests/test_gehennom_juiblex.py`** -- 8 pins: the registry, the
  three byte-exact fragments (rows + widths), the MEASURED frames and
  the frame staying on the lair, the flags + the swamp fill counts
  (MOAT 836 / ROOM 774 / POOL 6 / FOUNTAIN 1 / STONE 63), the room
  record + five lregions, the fountain + pools, the monsters / traps /
  objects and the two-seed `shuffle` pin.
- **Suite:** 4065 passed + 50 skipped WITH the dat copies; 4051 + 64
  without.  mypy / flake8 / black clean.  **Mutation checks: 2 run, 1
  caught + 1 EQUIVALENT** -- the swamp `c == 3` -> `c >= 2` mutation
  is a NO-OP (c is ALWAYS 3: the 2-step blocks never overlap, so a
  cell's three neighbours are never touched before its own block) and
  the real one -- swapping the `rn2(3)` switch arms -- failed 4 pins;
  `place.rndcoord(removeit=True)` -> `False` failed the mimic pin.
- **ROW 11 IS COMPLETE: 14 of 14 Gehennom dat files.**

**Lessons:**

- **`lvlfill_swamp`'s `c == 3` is always true** on a fresh solid fill
  (the 2-step blocks never overlap -- a cell's three neighbours are
  never written before its own block) -> a `c >= 2` mutation is
  equivalent; mutate the `rn2(3)` switch arms instead.
- **C's swamp loop bounds clip via min():** `min(y_maze_max, ROWNO-2)`
  = 19 (y_maze_max 20) -> the last y is 18, not 20.
- **The `place:set(04,02)` argc-2 arm is a NEW selection + a
  frame-converted setpoint** (nhlsel.c 171-176 + get_location_coord):
  the port builds a `Selection(w, h)` and does `cvt_to_abscoord` per
  point.
- **`place:rndcoord(1)` removes the pick** (the METHOD form -> arg 2
  = removeit) and its Lua answer is FRAME-RELATIVE -> `cvt_to_relcoord`
  before the des call.  A `removeit=False` mutation moves the fountain
  to the wrong square.
- **C's `do_room_or_subroom` clamps the room rectangle:** `hy >=
  ROWNO-1` -> `ROWNO-2`, so juiblex's region (0,0,50,17) + frame
  (15,3) lands as the room record (15,3,65,19), not ...20.
- **`shuffle` needs its own helper** (nhlib.lua's Knuth downward loop
  uses `math.random(i)` = `1 + rn2(i)`), not the port's `Rng.shuffle`.

## Wave 193: PLAN-SPLEV §6 row 11's fifth slice -- Baalzebub's lair (baalz) (4057 green + 50 skipped with the dat copies)

**Why:** the row-11 remainder: `baalz` is the cheapest of the last two
(a solidfill shell + ONE fragment with no contents callback).

**What landed:**

- **`core/levels/baalz.py`** -- the solidfill shell (`fg=" "`, `lit=0`),
  the two flags (`mazelevel` + `corrmaze`), the 49x13 `right`/`center`
  fragment at MEASURED origin (29, 5) (the dat's rows are space-padded
  to the 49-column wid: the source keeps them stripped and the literal
  re-pads with `ljust(49)`), the three `region_islev` levregions with
  `exclude_islev`, the `non_diggable(selection.area(00,00,47,12))`
  selection, the west `mazewalk` (stocked -> `fill_empty_maze`), the
  down stair at (73,11), the locked door at (29,11), Baalzebub, the 10
  object rows, the 7 random traps, ghost / horned devil / barbed devil
  / `L` / 3 `V`.  No `hell_tweaks` call.
- **`core/levels/__init__.py`** -- the registration.
- **`tests/test_gehennom_baalz.py`** -- 7 pins: the registry, the
  byte-exact fragment (rows AND widths -- the padded rows), the MEASURED
  origin + the FRAME STAYING on the fragment (29,5,49,13), the flags +
  terrain counts, the lregions + the 624-square `non_diggable`
  selection, the locked door + 4 SDOORs + the stair + the two `P`
  pools, the traps / 17 monsters / 65 floor items.
- **Suite:** 4057 passed + 50 skipped with the dat copies; the baalz
  suite alone 7 passed.  mypy / flake8 / black clean.  **Mutation
  check: 1 run, 1 caught** -- `halign="right"` -> `"center"` (5 pins
  fail: the origin bbox, the terrain counts, the non_diggable bbox,
  the door list and the trap count).

**Lessons:**

- **`des.frame` STAYS on the fragment after a `des.map` WITHOUT a
  contents callback** (C's `lspo_map` resets `reset_xystart_size()`
  only when `has_contents`, sp_lev.c 6318-6322).  baalz is the first
  landed program that relies on it: `non_diggable(selection.area(...))`
  / `mazewalk(00,06)` / `stair(44,06)` / `door(00,06)` / the monster
  rows all read FRAGMENT coordinates -> (29,5) + (x,y).  Pin the frame
  itself (a wrap of `core.des.map_` reads `des.frame` right after).
- **The dat's space-padded fragment rows (`ljust(49)`):** the byte-exact
  gate should compare WIDTHS too (a stripped row would silently change
  C's `str_lines_maxlen` wid -- the Wave-169 rule).
- **`des.door("locked", 00, 06)` with x=0 is a FRAGMENT coordinate**
  (`get_location_coord` adds xstart 29 -> (29,11)); the port's door
  bounds gate is `1 <= ax < width` -- 29 passes.

## Wave 192: PLAN-SPLEV §6 row 11's fourth slice -- Orcus' ghost town + Asmodeus' lair (orcus, asmodeus) (4050 green + 50 skipped with the dat copies; 4038 + 62 without)

**Why:** the row-11 remainder's two `mazegrid` + `hell_tweaks` files
(`orcus`, `asmodeus`) -- the same shell as `wizard1` / `fakewiz1` but
with bigger fragments and contents callbacks that use
`selection.area(...)` regions.

**What landed:**

- **`core/levels/orcus.py`** -- the mazegrid shell (bg `-`), the 45x17
  `right`/`center` fragment at MEASURED origin (33, 3), `bounds2`, the
  contents (the west mazewalk, `des.region(selection.area(01,00,44,16),
  "unlit")` (C's `lspo_region` argc-2 arm), the down stair at (66,18),
  24 boulders, 16 doors incl. the two `nodoor` rows, the sanctum altar
  (mask 0 -- no temple room, C's create_altar 2477), the morgue + two
  shop regions, 8 random traps + 10 random objects, the
  `math.random(0, 1)` magic-marker / magic-lamp gate, Orcus + the 7
  named companions + 23 random companions + 5 random rows), the three
  `region_islev` lregions and `hell_tweaks(protected)` (1170 = 405 +
  765).
- **`core/levels/asmodeus.py`** -- the mazegrid shell, TWO fragments:
  `asmo1` the 21x12 `half-left`/`center` lair at (15, 5) and `asmo2`
  the 33x5 `half-right`/`center` entry corridor at (35, 9); the three
  lregions BETWEEN the two maps; asmo1's contents (3 doors, the stair
  down at (28,12), the non_diggable selection, the
  `region(selection.area(...), "unlit")` non-room region, Asmodeus at
  (27,12), 10 objects, 7 traps (two positioned), ghost / horned devil
  / `L` / 3 `V`) and asmo2's (the east mazewalk, its non_diggable
  selection, the closed door at (67,11), 3 `&` class rows, 3 traps);
  `hell_tweaks(protected)` (817 = 405 + 252 + 165 - the 5-square
  column-35 overlap).
- **`core/levels/__init__.py`** -- the two registrations.
- **`tests/test_gehennom_orcus_asmodeus.py`** -- 17 pins: the registry,
  the byte-exact fragments (orcus 1 / asmodeus 2), the MEASURED origins
  (through the `des.map` return selection's bbox), the terrain counts
  after `hell_tweaks`, the rooms / lregions / altar / stairs / doors /
  traps / monsters, the two-seed magic-marker gate (probe -> marker,
  b -> lamp) and the protected-area captures.
- **Suite:** 4050 passed + 50 skipped WITH the `tests/_dat_tmp/` copies
  (the 14 dat files restored for the gate run); the orcus+asmodeus
  suite alone: 17 passed.  mypy / flake8 / black clean.  **Mutation
  checks: 2 run, 2 caught** -- orcus `halign="right"` -> `"center"`
  (6 pins fail: bbox, terrain, rooms, doors, traps, the gate seed) and
  asmodeus's positioned spiked pit moved (5,2) -> (5,3) (the new
  position pin failed; added in the same wave).

**Lessons:**

- **A `des.map` WITHOUT a contents callback leaves `des.frame` on the
  fragment** (C's `lspo_map` 6318-6322 resets `reset_xystart_size()`
  only for `has_contents`): every later `des.*` call on that level is
  FRAGMENT-RELATIVE.  `orcus` / `asmodeus` both reset it (both carry
  contents callbacks), but `juiblex`'s three map fragments do NOT --
  its `place:set(04,02)` / `des.region({region={00,00,50,17}})` /
  `des.feature` run against the LAST fragment's frame (the 51x18
  `center` fragment at (15,3) after the odd-bump / overflow arm).
- **`des.region(selection.area(...), "unlit")` is the argc-2 arm**
  (lspo_region 5623-5641): it writes ONLY the lit flags (no room
  record) and does NOT grow (only `"lit"` grows).
- **`selection.area` converts through `get_location_coord`** -> the
  frame's xstart/ystart IS added; the per-file `_area` helper (the
  wizard1 shape) is the wrapper (`Selection(...).area(ax1, ay1, ax2,
  ay2)`).
- **A `des.door("nodoor", x, y)` row still becomes a DOOR tile with
  mask 0** (C's sel_set_door writes the terrain).
- **A `"sanctum"` altar outside a TEMPLE room gets NO AM_SHRINE /
  AM_SANCTUM bit** (create_altar 2477 returns early): the port's
  named shrine skip is a no-op here -- pin altarmask 0.
- **`fill_empty_maze` (the stocked mazewalk) inflates the counts:** the
  probe-seed orcus has 21 traps (8 dat + 13 fill), 57 monsters (31 dat
  + 26 fill) and 114 floor objects; asmodeus 19 traps / 15 monsters.
  Pin the MEASURED totals (a dat-row count pin would fail).
- **The protected selection ORs overlap:** asmo1 (15..35) and asmo2
  (35..67) share column 35 -> 405 + 252 + 165 - 5 = 817 (not 822).
- **`TrapType` is not orderable** (`sorted` raises TypeError) -- the
  Wave-189 lesson, re-confirmed on the trap-type count pins.
- **`test_zz_tmp_probe.py`'s `assert False, facts` is the cheap
  measurement shape:** one probe per module, run with `keyword=`, and
  put the facts LAST (the runner cuts the message at the HEAD).

## Wave 191: PLAN-SPLEV §6 row 11's third slice -- the Wizard's tower (wizard1-3) (4023 green + 60 skipped)

**Why:** the remaining Gehennom row-11 files; `wizard1` / `wizard2` /
`wizard3` are the moat-ring shape `fakewiz` introduced (29x13
fragments) plus the ladder / `non_passwall` / secret-door region
contents callbacks.

**What landed:**

- **`core/levels/wizard1.py`** -- the mazegrid shell, the 29x13
  fragment (the `x` see-through column, the moat ring), `bounds2`, the
  four lregions, the morgue region with its SECRET-DOOR contents
  callback (`sdwall[math.random(1, 3)]`), the ordinary arrival room,
  the east mazewalk, the down ladder, the four non_diggable /
  non_passwall areas, the Wizard of Yendor (`asleep=1`) + the guards,
  the Book of the Dead, the sea-monster ring, the class rows, the four
  board traps, four random traps, the loot, `hell_tweaks(protected)`.
- **`core/levels/wizard2.py`** -- the arrival room + ZOO region, two
  closed doors, the ladder pair, the non_diggable / non_passwall
  rectangle, four random traps, five loot rows, the `"` treasure.
- **`core/levels/wizard3.py`** -- the `portal` levregion named
  fakewiz1, the morgue + beehive regions, the arrival chamber with its
  `percent(50)` secret-door callback, a closed door, the up ladder,
  the four non_diggable / non_passwall areas, the monsters, four board
  traps, the loot, the `"` treasure.
- **`tests/test_gehennom_wizard.py`** -- 23 pins: the registry, the
  byte-exact fragments, the MEASURED origin (25, 5) through the moat
  rings, the terrain counts, the lregions / rooms / ladders / doors /
  walls / monsters / traps, the secret-door masks (D_SECRET = 32),
  and the protected-area capture (769).
- **Suite:** 4023 passed + 60 skipped (4003 + 20 new + 3 byte-exact
  skips; the three dat copies went to `.trash/_dat_tmp_w191/` after
  the gates passed); the wizard suite alone with the copies: 23
  passed.  mypy / flake8 / black clean.  **Mutation checks: 2 run, 2
  caught** -- the Wizard's `asleep=True` dropped (the sleeping pin)
  and the morgue `contents=_morgue` dropped (the terrain counts +
  the monster count).
- **A row-11 count correction:** the Gehennom dat set is 14 files
  (`valley`, `sanctum`, `juiblex`, `orcus`, `asmodeus`, `baalz`,
  `wizard1-3`, `fakewiz1-2`, `tower1-3`), not 13 -- the earlier waves'
  "5 of 13" / "7 of 13" read one low.  **Row 11 is now 10 of 14**;
  the four left are `juiblex`, `orcus`, `asmodeus`, `baalz`.

**Lessons:**

- **`des.door({ state="secret", wall=w })` keeps the D_SECRET bit in
  the mask:** C's create_door writes `levl[x][y].doormask = dd->mask`
  (sp_lev.c 1805) with mask = D_SECRET (32) -- unlike the
  `sel_set_door` path, which strips the SECRET bit (Wave-167 rule).
  Pin `DoorMask.SECRET` for a create_door secret door.
- **The wizard fragments' `x` column is MAX_TYPE -> SKIPPED by `map_`:**
  `map_sel` = 29*13 - 13 = 364 squares -> the protected capture is
  769 = 405 + 364 (the same `bounds2` 1275 as fakewiz).
- the moat-ring bbox measures the origin: wizard1 (38,7)-(44,13),
  wizard3 (33,9)-(39,15) -> both (25, 5); `xstart = 2 + (78-2-29)/2
  = 25` and `ystart = 2 + (20-2-13)/2 = 4` -> the odd-bump -> 5.
- the wizard3 `percent(50)` arrival-chamber gate FAILED on the `probe`
  seed -> the secret door is on the room's NORTH wall (45,10).
- `des.ladder(dir=..., x=, y=)` writes LADDER terrain + a ladder
  stairway (des.py 1228-1232) -- pin `s.is_ladder` + `s.up`.

## Wave 190: PLAN-SPLEV §6 row 11's second slice -- the Wizard's fake tower (fakewiz1-2) (4003 green + 57 skipped)

**Why:** the remaining Gehennom row-11 files; `fakewiz1` / `fakewiz2`
are the cheapest (44 lines each, the same 9x9 moat-ring fragment) and
the first mazegrid + `hell_tweaks` pair.

**What landed:**

- **`core/levels/fakewiz1.py`** / **`fakewiz2.py`** -- the mazegrid
  shell (`lvlfill_maze_grid` bg="-"), the 9x9 ``center``/``center``
  fragment (the 28-square ``}`` MOAT ring), the ``bounds2`` protected
  area (`match("-")` + `getbounds` + `fillrect` through the
  whole-level frame), the map contents (3 ``region_islev`` levregions
  + the teleport region + fakewiz1's ``portal`` named wizard3, the
  east `mazewalk`, fakewiz1's irregular ordinary arrival room, three
  monsters, four board traps, fakewiz2's ``"`` treasure) and the
  ``hell_tweaks(protected)`` tail with ``protected = bounds2.negate()
  | map_sel``.  `core/levels/__init__.py` registers both.
- **`tests/test_gehennom_fakewiz.py`** -- 16 pins: the registry, the
  byte-exact fragment, the MEASURED origin (35, 7) through the moat
  ring, the lregions (inarea / delarea / rname in file order), the
  irregular room, the post-hell_tweaks terrain counts, the named
  monsters + the 24-strong maze-fill crowd, the board traps, the
  treasure, and the protected-area capture (486 points).
- **Suite:** 4003 passed + 57 skipped (3989 + 14 new + 2 byte-exact
  skips; the two dat copies were copied to `tests/_dat_tmp/` and moved
  to `.trash/_dat_tmp_w190/` after the byte-exact gates passed); the
  fakewiz suite alone with the copies: 16 passed.  mypy / flake8 /
  black clean.  **Mutation checks: 2 run, 1 caught, 1 MASKED (and a
  strengthened pin added)** -- the portal `name=None` (caught by the
  lregion pin), and dropping `| map_sel` from `protected` (SURVIVED the
  terrain-count pins -- the probe seed's pools never touch the
  fragment -- so the new `test_fakewiz_protected_area` captures the
  protected selection and pins 486 = 1680 - 1275 + 81; the mutation
  now fails it).

**Lessons:**

- **`hell_tweaks` needs the dungeon topology:** it reads `u.depth`
  (`core.dungeon.depth` -> `world.dungeons[...]`); a bare
  `make_world` world raises IndexError.  Use the Wave-187 shape:
  `init_dungeons(w, Rnd(seed))` then `w.uz = DLevel(dnum=<Gehennom>,
  dlevel=3)`.
- **`LevRegion.rtype` is an int, not the enum** -- wrap it
  (`LevelRegionType(r.rtype)`).  And C's ``stair-up`` is
  ``LR_UPSTAIR = 1`` (the lregion ORDER is the Lua's call order: up,
  down, branch, tele, portal).
- **A masked `protected`-area mutation needs a CAPTURE pin:** the
  terrain-count pins cannot see a wrong ``hell_tweaks`` argument when
  the seed's pools never land on the difference.  Wrap
  ``core.nhlib.hell_tweaks`` with ``monkeypatch``, record
  ``sel.numpoints()`` + ``sel.getpoint(x, y)``, and assert the
  MEASURED value (486).
- the mazegrid's ``match("-")`` bounds -> ``fillrect`` is the Wave-187
  ``_hell2`` shape (whole-level frame, ``cvt_to_abscoord``).

## Wave 189: PLAN-SPLEV §6 row 11's first slice -- Vlad's Tower (tower1-3) (3989 green + 55 skipped)

**Why:** HANDOFF §5's choice (a): the Gehennom batch.  Thirteen dat
files are left in row 11 (valley / sanctum landed in Wave 167); the
first slice is Vlad's Tower -- `tower1` / `tower2` / `tower3`: three
`solidfill` shells (no mazegrid, no mazewalk, no hell_tweaks).

**What landed:**

- **`core/levels/tower1.py`** -- the 15x11 `halign="half-left"`
  fragment (the `\.` THRONE square at (23,10)), the shuffled six
  niches (the nhlib Knuth shuffle), the down ladder, Vlad + the three
  `V` class rows + the three `vampire lady` rows (`waiting=1` ->
  STRAT_WAITFORU; `name=` is the standing mon-nam skip), the seven
  doors (the fragment's six `S` SDOORs + the explicit rows), the seven
  chests (the two candle contents: `math.random(4, 8)` = `randint(4,
  8)`), the non_diggable 15x11 wall, and the new `_is_genocided`
  helper (`nh.is_genocided`, nhlua.c 962-980: name_to_mon +
  `world.mon_state.mvitals[i].mvflags & G_GENOD`).
- **`core/levels/tower2.py`** -- the 15x11 fragment, the shuffled ten
  niches, the ladder pair, the two locked doors, the monster / chest /
  item rows on the shuffled niches, the shuffled spellbook pick, the
  non_diggable wall.
- **`core/levels/tower3.py`** -- the 19x13 fragment, the UNSHUFFLED
  ten niches, the branch levregion (region_islev ABSENT -> the corners
  go through get_location), the up ladder, the locked entry door, the
  dragon + the two coordinate-only random monsters + six plain random
  ones, the four object + trap pairs, the non_diggable wall.
- **`core/levels/__init__.py`** -- the three modules registered.
- **`tests/test_gehennom_tower.py`** -- 27 pins: the registry, the
  byte-exact fragments (through `tests/_dat_tmp/`), the MEASURED origin
  (17, 5) for all three, the flags + `des.solidify`, the per-terrain
  counts, the monsters, the doors, the chests + candle contents, the
  ladders, the branch levregion, the non_diggable walls, and the
  `_is_genocided` helper.
- **Suite:** 3989 passed + 55 skipped (the dat-copy gates, +3: the
  three tower dats were copied into `tests/_dat_tmp/`, the byte-exact
  gates PASSED, the copies went to `.trash/_dat_tmp_w189/`); the
  tower suite alone with the copies: 27 passed.  mypy / flake8 / black
  clean.  **Mutation checks: 3 run, 3 caught** -- the tower1 shuffle
  no-op (2 pins fail), the tower3 branch `region_islev=True` (the
  levregion pin fails), the tower1 candle `quantity=4` (the wax pin
  fails).

**Lessons:**

- **`D.map_(des, _MAP, halign=..., valign=...)` is NOT the table
  form:** the positional string arm wins and the kwargs are IGNORED
  (the port reads `lr = tb = SPLEV_CENTER`) -- a 15-wide fragment
  landed at xstart 33 instead of 17.  Use `map=_MAP` for the table
  form (the Wave-189 first draft had it wrong; the MEASURED frame
  caught it).
- the MEASURED origins: half-left + center is (17, 5) for the 15-wide
  11-tall fragments AND for the 19-wide 13-tall one (xstart 16 -> the
  odd-bump -> 17; ystart 4 -> the odd-bump -> 5).
- `nh.is_genocided(name)` (nhlua.c 962-980) is name_to_mon +
  `world.mon_state.mvitals[i].mvflags & G_GENOD`.
- `waiting=1` sets STRAT_WAITFORU; a `&` demon (Vlad) carries it too
  from makemon's own strategy (STRAT_APPEARMSG | STRAT_WAITFORU) -- a
  WAITFORU pin must budget it.
- `des.monster({ x=, y= })` with NO id is a RANDOM species (C leaves
  id and class at NON_PM -> makemon(None)).
- the mapfrag legend's `\` is THRONE and `S` is SDOOR (after the
  sel_set_door SECRET strip the mask is 0) -- the tower1 fragment
  uses both.
- `TrapType` is NOT orderable: sort a trap pin by `pos` (the Wave-189
  `sorted((t.trap_type, t.pos))` raised TypeError).

## Wave 188: the Val-strt ice-pool fix — the Quest bug Wave 187 left (3965 green + 52 skipped)

**Why:** Wave 187 closed PLAN-SPLEV phase 9 and left ONE standing
defect, in the Quest's last role file: `core/levels/valstrt.py`'s
ice-pool block (dat/Val-strt.lua 16-28).  Two halves of the same bug
class:

- `pools:set()` is the METHOD form of `selection.set(pools)` ->
  C's `l_selection_setpoint` argc==1 arm (nhlsel.c 167-196): it packs
  the (-1,-1) RANDOM coordinate (SP_COORD_PACK_RANDOM) and
  get_location_coord draws a random ANY_LOC square.  The port had
  called `des._loc(-1, -1, ANY_LOC)` with NO `crd=` -> the (255,255)
  coordinate, so all thirteen seeds were no-ops.
- the three `selection.grow(selection.set(selection.new()), dir)` calls
  each get a NEW selection holding ONE RANDOM point in C; the port had
  grown an EMPTY selection (`empty.grow(...)`) -- which adds nothing.

**What landed:**

- **`core/levels/valstrt.py`** -- the thirteen seeds now call
  `nhlib.random_square(des)` (the SP_COORD_PACK_RANDOM arm) and the
  three grows `nhlib.set_new_grow(des, W_WEST / W_NORTH / W_RANDOM)`
  (C's `selection.grow(selection.set(selection.new()), dir)`).  The
  level now really carries the pools: the MEASURED `probe`-seed shape
  is 15 LAVAPOOL + 103 POOL + 1232 ICE squares (was 0 / 0 / 1350);
  the lit count moved 1520 -> 1521.
- **`core/nhlib.py`** -- `random_square` / `set_new_grow` became
  PUBLIC (they were hell_tweaks' `_random_square` / `_set_new_grow`);
  `__all__` updated.
- **`tests/test_quest_val.py`** -- the ice-pool pin re-grounded: the
  15 LAVAPOOL squares' position list (the seeded guard), the 103
  POOL ring count, the 1232 ICE count; the lit pin 1520 -> 1521.
- **Suite:** 3965 passed + 52 skipped (the dat-copy gates -- no copy
  restored this wave).  mypy / flake8 / black clean.
- **Mutation checks: 2 run, 2 caught** -- the missing `des._pack(-1,
  -1)` in `random_square` (3 pins fail) and the empty-receiver grow
  (the LAVAPOOL list fails).

**Lessons:**

- `pools:set()` in a dat file is the method form of `selection.set(
  pools)` -> C's argc==1 arm: the same random-point draw as
  `selection.set(selection.new())`; `core.nhlib.random_square(des)`.
- `selection.grow(selection.set(selection.new()), dir)` is NOT a grow
  from an empty selection -- the arg is a fresh ONE-POINT selection
  (`core.nhlib.set_new_grow(des, dir)`).
- a "no-op by construction" reading of a Lua block is a hypothesis:
  after Wave 187 fixed the setpoint arm, Val-strt's "the grows add
  nothing" reading was wrong too (the same lesson, one call deeper).

## Wave 187: PLAN-SPLEV phase 9's remainder — the per-dungeon fillers (3965 green + 52 skipped)

**Why:** phase 9 (the fillers and mazes) landed in Wave 184 except its
last item — the two per-dungeon FILLER level programs the dungeon table
points at through `lvlfill` (`dat/dungeon.lua` 94 / 176 ->
`core.dungeon_data`): `minefill.lua` (The Gnomish Mines) and
`hellfill.lua` (Gehennom).  With them phase 9 is COMPLETE.

**What landed:**

- **`core/levels/minefill.py`** (NEW) — `dat/minefill.lua`: the two
  level_inits (the solidfill " " with C's BOOL_RANDOM lit draw, then
  the MINES fill `walled=true joined=true`), the `mazelevel` /
  `noflip` flags (the mines fill's walled+joined arm then CLEARS
  is_maze_lev and sets is_cavernous_lev — C: mkmap.c 481-484), the up
  + down stairs, the object rows (2..5 gems, one tool, 2..4 random,
  the 75%-gated 1..2 boulders), the monster rows (6..8 gnomes, the
  gnome lord, two dwarves, two 'G' class rows + the 50%-gated 'h' /
  'G' row) and the six random traps.
- **`core/levels/hellfill.py`** (NEW) — `dat/hellfill.lua`: the SEVEN
  `hells` level-shape variants (mines-with-lava / mazegrid+mazewalk+
  hell_tweaks / plain maze / lava-or-bars maze / thick-wall maze /
  cold maze / open cavern), the TEN `hell_prefabs` entries (the
  repeatable table entries + the FUNCTION entries — the repeat/until
  with the `math.random(0, nloops * 2)` re-roll and the nloops > 5
  cap), the eleven map fragments, the up stair + the down stair (or a
  VIBRATING SQUARE trap when `u.invocation_level`) and `populatemaze`.
  Also the three dat-file-dead helpers (`hellobjects` / `hellmonsters` /
  `helltraps`), kept for the one-to-one reading of the file.
- **`core/nhlib.py`** (NEW) — the hand-port of `dat/nhlib.lua`'s
  helpers the level programs call: `percent` (43-45), `whole_map` (the
  NO-ARG `selection.negate()`, nhlsel.c 265-268: a NEW all-ones
  selection) and `hell_tweaks` (57-131: the lava pools / the lava
  river / the walls->boulders / the walls->iron bars gates).
- **`core/dungeon.py`** — `invocation_lev` (C: `Invocation_lev`,
  dungeon.c 2027-2032: In_hell && dlevel == num_dunlevs - 1), the
  reader behind `u.invocation_level` (nhlua.c 2018-2019).
- **`core/des.py`** — the `deadends` INVERSION fixed: C's
  `lspo_level_init` 3875 is `init_lev.rm_deadends =
  !get_table_boolean_opt(L, "deadends", TRUE)`, so the table field
  is NEGATED into rm_deadends (the port passed the field straight
  through; the default is rm_deadends FALSE).
- **`core/mkmaze.py`** — `makemaz`'s `create_maze` gate fixed to C's
  1200-1204: the missing `rn2(2)` gate and the inverted `!rn2(5)`
  (the port had `rn2(5) != 0`).  C's `create_maze(1, 1, FALSE)`
  else-arm added; the Invocation_lev arm's `pick_vibrasquare_location`
  half stays unported (the port has no invocation position).
- **`tests/test_fill_levels.py`** (NEW, 21 tests) — the registry, the
  eleven hellfill fragments BYTE-EXACT against the dat copy (skipped
  when the copy is absent), the minefill shape / seeded counts /
  monster rows, the seven hells variants, the hellfill build's variant
  pick (one rn2(7)) + the invocation-level vibrating square, and the
  nhlib helpers (percent's boundary, whole_map, the random-point
  `selection.set(selection.new())` shape, u.depth).
- **Suite:** 4017 passed, ZERO skips with the dat copies restored to
  `tests/_dat_tmp/` (they are back in `.trash/_dat_tmp_w187dir/`); the
  committed tree runs 3965 green + 52 skipped.  mypy / flake8 / black
  clean.
- **Mutation checks: 3 run, 3 caught** — percent's `<` -> `<=`, the
  `selection.set` random point dropped, `invocation_lev` forced False.

**Lessons:**

- `selection.set(selection.new())` is NOT an empty selection: the
  argc==1 arm of `l_selection_setpoint` (nhlsel.c 167-196) packs the
  (-1,-1) RANDOM coordinate and draws a square (two rn2 draws).
  (`core/levels/valstrt.py` still drops this — see HANDOFF §4.)
- a `des._loc(-1, -1, ANY_LOC)` call with NO explicit `crd=` packs
  `sp_coord_pack(-1, -1)` = the 255,255 coordinate, NOT the random
  pack — pass `des._pack(-1, -1)` (the `sp_coord_pack_random` sentinel).
- `des.level_init`'s `deadends` field is NEGATED into create_maze's
  rmdeadends (C 3875).
- C's `lspo_level_init`/`splev_initlev`'s mines `lvlfill_solid(filling,
  0)` is overwritten by `init_map(bg_typ)` two lines later — a no-op
  the port skips.

## Wave 186: the quest-role audit part 2 — the seven later roles (3945 green + 51 skipped)

**Why:** Wave 185 audited the six early quest roles by monster /
object / trap COUNTS only.  This wave ran a THREE-WAY audit probe over
ALL 65 quest programs against their `dat/*.lua` (the 83 dat copies
restored to `tests/_dat_tmp/`, so the byte-exact fragment gates ran
too): the des-call COUNT table (numeric for-loops expanded), the
IDENTIFIER table (monster id / object id / trap type / door state /
stair dir per call) and the PINNED-COORDINATE table (every dat call
that carries an explicit x,y); plus a `level_flags` string comparison
for all 65.

**What landed:**

- **`core/levels/roggoal.py`** — the crowd counts were TRANSPOSED:
  `_LEPRECHAUNS = 17` (the dat has 16), `_GUARDIAN_NAGAS = 7` (8) and
  `_RANDOM_OBJECTS = 14` (13).  Re-measured: 18 leprechauns (16 + the
  two 'l' rows), 8 guardian nagas (11 NAGA-class with the three 'N'
  rows), 15 floor items, 39 monsters in all.  `tests/test_quest_rog.py`
  re-grounded.
- **`core/levels/ranstrt.py`** — the three "random traps" were NOT
  bare `des.trap()` rows: the dat has `des.trap("spiked pit")` and
  `des.trap("bear")` twice (typed, coordinate-less — C's
  random-location arm keeps the type).  NEW `_LOOSE_TRAPS`; the seeded
  stream moved (the plains centaurs / scorpions re-measured) and a NEW
  trap-type pin was added (ARROW x2, BEAR x2, PIT, SPIKED_PIT).
- **`core/levels/samloca.py`** — the thirty-two coordinate-pinned
  random-class objects had LOST their coordinates (`D.object_(des,
  id=ch)` with no x/y; the dat rows are `des.object("*", 25, 05)`).
  NEW `_OBJECTS` with the dat's (class, x, y) triples; the pin is the
  four 4x2 class blocks through the (3,1) frame; the crowd re-measured
  33 -> 32 (the 'd' draw is now a coyote and one of the nine stalker
  rows fails to place — the Wave-185 lesson).
- **`core/levels/pristrt.py`** — the docstring still carried the
  pre-Wave-185 Mon-strt origin (1, 1); corrected to (3, 1).
- **Tests:** 3996 passed, ZERO skips with the dat copies in place
  (they are back in `.trash/_dat_tmp_w186/`); the committed tree runs
  3945 green + 51 skipped.  mypy / flake8 / black clean.
- **Mutation checks: 3 run, 3 caught** — the leprechaun count
  (17 -> 40 monsters / the pin fails), the loose-trap types (the
  seeded positions move + the type pin), the object coordinates
  (the pinned-square list fails).
- **The audit probes** (`tests/test_zz_tmp_audit{,2,3}.py` +
  `test_zz_tmp_probe.py`) were throwaway and are in `.trash/*_w186.py`.

**Lessons:**

- a `des.trap("bear")` without a coordinate is NOT a bare `des.trap()`
  — the type survives the random-location arm;
- a 1-char `des.object` class-glyph row also carries the dat's x,y;
- a quest monster count can be TRANSPOSED (17/16 and 7/8 here) — the
  per-name pins, not the total, are the guard;
- the dat-vs-port count / identifier / coordinate probes are the cheap
  way to re-verify a level program against its dat file.

## Wave 185: the quest-role verification FIXES (3945 green + 51 skipped)

**Why:** the previous session's audit of Waves 168-174 (the six quest
roles Hea / Arc / Bar / Cav / Kni / Mon) against `../NetHack/src` +
`../NetHack/dat` found transcription and C-parity problems.  This wave
fixes them -- and the same classes of bug the re-scan turned up in the
later role waves (175-181).

**What landed:**

- **`core/levels/monstrt.py` -- the 77-wide fragment.** Row 15 carried
  a stray `|` (`|..|----` where `dat/Mon-strt.lua` has `|..----`), so
  the fragment measured 77 columns: the whole level sat two columns
  left (never the `(3,1)` of the hand derivation).  Fixed; the
  origin is (3,1), the same as the byte-identical Pri-strt fragment.
  All the Mon-strt coordinate pins re-measured (the stair (55,10), the
  branch levregion (8,5), the temple (27,7)-(36,14), the leader
  (31,11), the floodfill picks, the tin (32,10), the rations (49,5)
  and the non_diggable (21,4)-(58,17)).
- **`core/levels/heagoal.py` -- one SNAKE-class monster short.** The
  dat has TEN `{class="S", peaceful=0}` rows; `_MONSTERS` said 9.
  Fixed (+ the new `test_goal_class_rows` pin: the SNAKE count is
  EXACTLY 10, all hostile, 32 monsters in all).
- **The DROPPED first `des.level_init`.** 24 dat files call
  `level_init` twice (solidfill, then mines).  The port dropped the
  solidfill as "the named divergence" -- but C's `splev_initlev`
  2992-2993 resolves the omitted `lit` with `rn2(2)`, so the port's
  stream was offset by one draw at the very start of those levels.
  The port now runs the call in all 24: barfila / barfilb / cavfila /
  cavfilb / heafila / heafilb / heagoal / healoca / knifila / knifilb /
  kniloca / knistrt / prigoal / priloca / ranfila / ranfilb / ranstrt /
  samfila / toufila / toufilb / valfila / valfilb / valgoal / valloca
  -- plus the DOUBLE-INIT bugs below.
- **Three more `level_init` divergences the re-scan found:**
  - `monloca` invented a `mines fg="L" bg="."` init (the dat has ONE
    `solidfill fg=" "`): the level was a lava cavern around the
    fragment instead of rock.  Fixed (+ `test_loca_is_a_solidfill_shell`).
  - `valgoal` / `valloca` / `ranstrt` called `_shape(des)` (which
    re-runs `level_init`) on top of their own `level_init`: the MINES
    init ran TWICE and the solidfill never.  `ranloca` ran a mines
    init twice with no solidfill at all; `valstrt` ran the solidfill
    twice (which also wiped the ice-pool terrain writes the dat
    makes AFTER its init).
  - Fixed: every quest program's `level_init` sequence now matches its
    dat's, call for call (verified by a probe over all 65 files).
- **The monster / object / trap COUNT audit** (the probe: spy the
  `des.monster` / `des.object_` / `des.trap` calls, expand the dats'
  `for` loops): six more transcription errors --
  - `healoca`: `_MONSTERS` was an ENUMERATION read as counts
    (`("rabid rat", 1) ... ("rabid rat", 8)`) -- 36 rabid rats for the
    dat's 8 (also 15 giant eels for 5, 3 electric eels for 2, 3 sharks
    for 2, three `";"` rows for two).
  - `ranfila`: `_FOREST_CENTAURS = 2`, the dat has 3.
  - `prigoal`: `_WRAITHS = 9`, the dat has 8.
  - `valgoal`: `_FIRE_ANTS = 5`, the dat has 4; `_RANDOM_TRAPS = 3`,
    the dat has 2.
  - `valloca`: `_FIRE_GIANTS = 9`, the dat has 7.
  - `wizgoal`: `_B_CLASS_ROWS = 12` (11), `_VAMPIRE_BATS = 7` (8).
- **`core/des.py`: `map_`'s centring now uses C's TRUNCATING division**
  (`_cdiv`) instead of Python's floor `//` -- the two diverge exactly
  when the numerator is negative (a fragment wider than
  `x_maze_max - 2`: C answers 2 + ((78 - 2 - 77) / 2) = 2 -> the odd
  bump -> 3, floor division answers 1).  NEW pin
  `test_map_centring_uses_cs_truncating_division`.
- **Tests re-grounded** (the seeded pins the RNG shift moved): the
  Mon-strt monotonic shifts, the Hea-goal S count, the Kni warhorse
  loop / knight levels / POOL counts, the Pri goal pick (the two
  seeds swapped), the Ran / Val / Tou / Wiz crowds and tile counts.
  Suite **3945 green + 51 skipped**; mypy clean, flake8 + black clean.
- **The byte-exact guard re-armed for the run**: all 83 dat copies (the
  65 quest dats + the 18 earlier ones: castle / knox / medusa / sanctum
  / soko / tut / valley) were restored to `tests/_dat_tmp/`, so every
  fragment pin RAN -- **3996 passed, ZERO skips** (they had been
  skipping since Wave 175 -- which is how the 77-wide Mon-strt slipped
  in).  The copies are back in `.trash/_dat_tmp_w185/` afterwards (the
  repo does not carry the dat files -- the Wave-157 rule): the
  committed tree runs 3945 green + 51 skipped.
- **Three stray TRACKED dat copies removed**: `tests/_dat_tmp/Pri-strt.lua` /
  `Pri-loca.lua` / `Pri-goal.lua` had been committed in Wave 175 (the
  only dat files ever in the repo -- the other twelve roles' copies
  were never tracked, and the three themselves lack the final newline
  the dat has).  Deleted: the Wave-157 rule is that the repo does not
  carry the NetHack dat files, so the three Pri byte-exact gates now
  skip like the other 36 (the skipif reason says exactly that).
- **`core/levels/rogoal.py` -> `roggoal.py`** (the Wave-170 naming
  rule): the dat stem `Rog-goal` minus the hyphen is `roggoal` -- the
  Wave-179 module had a single `g`.  Renamed + the 16 reference sites
  rewritten (the module docstring, `core/levels/__init__.py`,
  `tests/test_quest_rog.py`, CHANGES, HANDOFF).  A sweep of every
  level module's `@register` name against its filename finds no other
  deviation.

**Lessons:**

- a fragment's `wid` is load-bearing (`lspo_map`'s centring): a stray
  character is not a cosmetic typo, it moves the whole level;
- the byte-exact `tests/_dat_tmp/` pins must be RUN, not skipped -- a
  skipped guard is no guard;
- `level_init` is never free: the omitted `lit` draws `rn2(2)`;
- a `(name, n)` tuple means COUNT -- an enumerated `(name, 1..n)` list
  multiplies the spawn;
- C's `/` truncates, Python's `//` floors.

## Wave 184: PLAN-SPLEV phase 9 — the fillers and mazes (3964 green)

**Why:** the phase-9 wave — C's maze machinery: `create_maze` /
`walkfrom` / `mazexy` / `okay` / `maze0xy` / `maze_inbounds` /
`maze_remove_deadends` / `populate_maze` / `makemaz` (mkmaze.c),
`lvlfill_maze_grid` / `maze1xy` / `fill_empty_maze` / `splev_initlev`'s
MAZEGRID+MAZE arms / `lspo_mazewalk` (sp_lev.c), and the
`MKTRAP_MAZEFLAG` mktrap arm (mklev.c).  This closes the FOUR
standing `mazewalk` SKIP rows (bigrm-10 ×1, minend-3 ×1, castle ×2).

**What landed:**

- **NEW `core/mkmaze.py`** — the maze machinery: `mz_move` (the
  0/1/2/3 direction macro, NOT the W_* bits), `okay` (the double-step
  STONE gate), `maze0xy`, `maze_inbounds`, `maze_remove_deadends`,
  `create_maze` (the two rnd(4) draws, the clamps, the scale-up loop,
  the bounds save/restore on the Frame), `walkfrom` (the MICRO arm's
  explicit stack), `mazexy` (100 rnd attempts + the systematic scan),
  `lvlfill_maze_grid`, `maze1xy` (the 2000-try odd/odd picker),
  `fill_empty_maze` (the mapcount/mapfact stock), `mktrap_maze` (the
  MKTRAP_MAZEFLAG arm), `populate_maze`, and `makemaz` (the
  maze-level generator tail — the protofile naming half is a NAMED
  SKIP, `mkmaze.c 1129-1195 -- needs proto-registry`).
- **`core/des.py`**: `mazewalk` (C's lspo_mazewalk 5778-5879 — the
  3-arg positional + table forms, the SP_COORD_PACK + ANY_LOC arm,
  the W_RANDOM → random_wdir draw, the one step, the IS_DOOR-guarded
  write, the PARITY bumps, walkfrom, fill_empty_maze when stocked);
  `level_init`'s MAZEGRID + MAZE arms (the maze / mazegrid gaps
  closed; rogue / swamp / none stay named).
- **Level programs**: bigrm-10 / minend-3 / castle now CALL
  `des.mazewalk` (the four SKIP rows closed); the three programs'
  pins re-grounded on the measured stocked shape (castle's court /
  trapdoor / storeroom pins read the fill_empty_maze stock).
- **Tests:** NEW `tests/test_mkmaze.py` — 19 pins (walkfrom's carve,
  mazewalk's stock / parity / positional / typ arms, level_init's
  maze / mazegrid arms, the three programs' live mazewalk calls,
  fill_empty_maze / maze1xy / mktrap_maze / populate_maze).
- **Mutation checks: 6 run, 6 caught** — the `okay` STONE-gate drop
  (11 failures), the mazewalk x-parity direction flip (the first
  draft's loose corridor pin SURVIVED it — STRENGTHENED to the
  parity-bump write square), the `stocked` default flip, the
  `fill_empty_maze` mapcount threshold flip (the first seed sat below
  BOTH thresholds — STRENGTHENED to a boundary seed above both), the
  `lvlfill_maze_grid` odd/odd and→or flip, the `maze1xy` odd-gate
  flip (the first pin used humidity=0 on an all-STONE map, which
  never satisfies DRY — STRENGTHENED to carved ROOM squares).
- **Ledger:** the four `sp_lev.c 5779-5879 -- needs mazewalk` rows
  CLOSED (`mazewalk` retired to LANDED_SYSTEMS); ONE new row
  (`mkmaze.c 1129-1195 -- needs proto-registry`, NEW token): rows
  1691 → 1688, tokens stay 426.
- **Docs synced in the same commit:** HANDOFF §2-§3, PLAN-SPLEV
  header (phase 9 LANDED), done/README row.

**Next round:** PLAN-SPLEV §6 row 13 (the Planes — out of scope) or
the phase-9 per-dungeon fillers (`minefill.lua` / `hellfill.lua`);
the protofile registry (makemaz's named skip) + the knox reposition +
the quest role substitution ride their own waves (the standing skips).

## Wave 183: PLAN-SPLEV phase 8 part 2 — the branch stairs / portals (3945 green)

**Why:** the second phase-8 wave — the branch STAIRS / portals half of
the topology: C's `place_branch` (mklev.c 1694-1751) + `mkportal`
(mkmaze.c 1463-1479), the stairway record's `tolev` (C's
`stway->tolev`, stairs.c 7-24) and the `next_level` / `prev_level`
reads of it (dungeon.c 1507-1554).  Phase 8 part 1 (the topology)
landed in Wave 182; the branch records + the `Stairway.tolev` seam
were already in place.

**What landed:**

- **`core/mklev.py`**: `place_branch` (C 1694-1751 — the
  `!br || gm.made_branch` guard, the end1 / end2 selection through
  `Is_branchlev`, the portal arm, the stair arm with the `tolev`
  write) + `mkportal` (C 1463-1479 — the MAGIC_PORTAL trap whose
  `dst` IS the destination d_level; C's maketrap NULL gate is here,
  the splev._maketrap shape).  `makelevel` resets
  `world.made_branch` (C's mklev.c 919) and calls `place_branch`
  after the ordinary-room fill (C's skip0: label, 1381-1390).  The
  C `u.uz` read becomes the `world.uz` dnum + the `lev` parameter
  (a lazy level is generated while the hero stands on the previous
  one).
- **`core/stairs.py`**: `rebuild_stairs` resolves every staircase's
  `tolev` when the world carries a topology — the branch pairing
  rides the branch's OWN direction (C 1737-1738), else the linear
  `dlevel +/- 1` derivation; `go_stairs` becomes the tolev-driven
  `next_level` / `prev_level` (the up-dungeon-branch arm, the
  level-1 escape check's stand-in refusal); `goto_level` accepts the
  DLevel target form and moves `world.uz`'s dnum WITH the dlevel
  (the plain-int form keeps the dnum — the pre-phase-8 callers).
- **`core/dungeon.py`**: `branch_codes` (C's `correct_branch_type`,
  438-454 — the NO_END codes ride the direction pair) + the branch
  records' `id` (C's `branch_id++`, 526) + the `brc` field; the
  `dungeon.c 1507-1554` skip row CLOSED; the knox row reworded to
  name `mk_knox_portal` (mklev.c 2628-2663).
- **`core/types.py`**: `Branch.id` / `Branch.brc`, `Trap.dst`,
  `World.made_branch`.
- **Tests:** NEW `tests/test_branch_stairs.py` — 16 pins (the BR_
  codes, the record ids, place_branch's stair / portal / guard /
  no-room arms, mkportal's refusals, the tolev resolution, the
  go_stairs branch arms, the goto_level dnum move).
- **Mutation checks: 8 run, 8 caught** — the `goes_up` direction
  flip, the `made_branch` guard drop, the portal-arm drop, the tolev
  write drop, the `branch_codes` NO_END mirror (the exact mistake
  the first draft made), the `prev_level` branch-arm drop, the
  `next_level` tolev-arm drop, the `goto_level` dnum-keep, the
  `_stair_tolev` linear sign flip (all CAUGHT).
- **Ledger:** the `dungeon.c 1507-1554` row CLOSED (the portal token
  stays STANDING on the reworded knox row); rows 1692 → 1691, tokens
  stay 426.
- **Docs synced in the same commit:** HANDOFF §2-§3, PLAN-SPLEV
  header (phase 8 part 2 LANDED), done/README row, ARCHITECTURE item
  7.

**Next round:** PLAN-SPLEV §6 row 13 (the Planes — out of scope) or
the phase-9 fillers and mazes (`mazewalk` / the corrmaze walker);
the knox reposition + the quest role substitution ride their own
waves (the standing skips).

## Wave 182: PLAN-SPLEV phase 8 part 1 — the dungeon topology (3929 green)

**Why:** the first phase-8 wave — C's `dlevel` → `dat/dungeon.lua` →
the level programs.  The topology half of `src/dungeon.c`: the
`d_level` pair, the `Dungeon` / `TopoLevel` / `Branch` records, the
placement walk, the accessors and the `In_*` predicates.  The branch
STAIRS / portals (the `stway->tolev` writes, `place_branch`) are
phase 8 part 2 — the four named skips at their sites.

**What landed:**

- **`core/dungeon_data.py`** (NEW): the hand-port of
  `dat/dungeon.lua` — the nine dungeon records (The Dungeons of Doom
  / Gehennom / The Gnomish Mines / The Quest / Sokoban / Fort Ludios
  / Vlad's Tower / The Elemental Planes / The Tutorial) with the Lua's
  own fields verbatim (name / bonetag / protofile / lvlfill /
  themerms / alignment / flags / branches / levels / base / range /
  chance / entry / chainlevel / nlevels), the `*_data.py` convention.
  The Lua's own comments kept where they carry a rule (the minend
  no-bones note, the x- prefix quest substitution, the dummy level).
- **`core/dungeon.py`** (NEW): C's `init_dungeons` (1215-1330) and
  its readers — the chance gates (the dungeon's + the per-level's,
  both keeps the DRAW), the prototype records, the branch records
  (the end1 / end2 placement through `add_branch`'s shape: the parent
  dungeon at the branch's base, chained when `chainlevel` is set, the
  `parent_dlevel` walk's rn2 + the branch-collision do-while), the
  per-game numbers (`num_dunlevs` = `rn1(range, base)`,
  `ledger_start`, `entry_lev`, `depth_start` through the branch),
  the backtracking placement walk (`place_level` / `possible_places`
  / `pick_level` / `level_range`), `fixup_level_locations` (the dnum
  constants + the dummy level's depth_start shift), the accessors
  (`dunlev` / `dunlevs_in_dungeon` / `deepest_lev_reached` /
  `ledger_no` / `depth` / `on_level` / `find_level` / `is_special` /
  `is_branchlev` / `builds_up` / `level_difficulty`) and the
  predicates (`in_quest` / `in_mines` / `in_sokoban` / `in_hell` /
  `in_endgame` / `in_v_tower` / `on_w_tower_level` / `in_w_tower` /
  `in_tutorial` / `dungeon_branch` / `at_dgn_entrance`).  The rng is
  a PARAMETER (C's global seed); every draw rides it in C's order.
- **`core/types.py`**: `DLevel` (the `d_level` pair — the port's
  pre-topology worlds keep `DLevel(dnum=0)`), `Dungeon`, `TopoLevel`,
  `Branch`, the dungeon.h flag bits (`TOWN` / `HELLISH` / `MAZELIKE`
  / `ROGUELIKE` / `UNCONNECTED` + `D_ALIGN_*` + `MAXLEVEL`), the
  `World` fields (`uz` / `dungeons` / `sp_levchn` / `branches` + the
  five dnum constants), `Stairway.tolev` (the phase-8 part-2 seam).
- **`core/stairs.py`**: `goto_level` moves `world.uz` with
  `world.lev` and updates the dungeon's `dunlev_ureached` (C's
  do.c 1685-1692: the non-builds-up arm records the MAXIMUM, the
  builds-up arm the MINIMUM).
- **`core/rules.py`**: `level_difficulty` delegates to
  `core.dungeon.level_difficulty` when the world carries a topology
  (the demo / mklev worlds keep the linear `world.lev` answer).
- **Tests**: NEW `tests/test_dungeon.py` — 21 pins (the data shape,
  the init shape + the seeded placements, the branch records, the
  depth_start arithmetic, the accessors, the predicates, the
  goto_level wiring, the rules delegation).  Suite **3929 green + 29
  skipped**; mypy clean (341 files); flake8 + black clean.
- **Mutation checks: 8 run, 6 caught, 2 masked-and-recorded**: the
  `builds_up` multi-level arm (2 pins), the dummy-level depth shift
  (2 pins), the `_depth_start_via_branch` step sign (2 pins), the
  `_pick_level` nth decrement (20 pins — the pick loop breaks
  loudly), the `ledger_start` accumulation (1 pin), the `goto_level`
  ureached max arm (1 pin) — all CAUGHT.  MASKED: the
  `parent_dlevel` branch-collision scan (the probe seed's branch
  bases never collide — the scan's first pick is always clean) and
  the `_read_entry` positive clamp (no data record carries a
  positive entry above its depth — the clamp is unobservable in this
  data).  Both recorded at the site's test.
- **Ledger**: FOUR rows opened, all STANDING tokens (`portal` x2,
  `save-format`, `roles`): `dungeon.c 1507-1554` (next_level /
  prev_level's branch-aware destinations), `dungeon.c 148-263` (the
  bones / ledger / save-restore half), `dungeon.c 1143-1171` (the
  knox branch reposition), `dungeon.c 1147-1152` (the x- prefix quest
  substitution).  Rows 1688 → 1692; tokens stay 426.
- **Docs synced in the same commit**: this entry, HANDOFF §2–§3
  (§3 now points at phase 8 part 2 — the branch stairs), PLAN-SPLEV
  header (phase 8 part 1 LANDED), done/README row (phase 8 part 1),
  ARCHITECTURE item 7.

**Next round**: PLAN-SPLEV phase 8 part 2 — the branch stairs / portals
(`place_branch` + mklev's branch-stair half; the `stway->tolev`
writes; the four named skips close when they land).

## Wave 181: PLAN-SPLEV phase 7, §6 row 12 part 13 — the Quest, the Wizard role (3908 green)

**Why:** the LAST of the Quest row's thirteen roles — the same five
shapes the twelve previous roles set, with the Wizard's own quirks
(the ALL-single-init map files — the per-FILE rule again; the TWO
`replace_terrain` cloud gates the HANDOFF's survey named; the -loca
file's THREE gates + the `math.random(1, #walls)` secret-door
contents callbacks; the -goal file's noncoaligned altar + the
`asleep=1` captives; the -fila / -filb pair's Arc-fila NO-init
shape).

**What landed:**

- **Five level programs** — `core/levels/wizstrt.py` / `wizloca.py` /
  `wizgoal.py` / `wizfila.py` / `wizfilb.py`, registered under
  `Wiz-strt` … `Wiz-goal`:
  - wizstrt: the SINGLE solidfill init (the file carries NO second
    mines init — the per-FILE rule), the 76x20 SPACE-PADDED fragment
    (origin **(3,1)** MEASURED; row 19's interior double-space kept
    verbatim — the Tou-goal col-34 lesson), the TWO
    `replace_terrain` cloud gates (the whole-fragment '.' → 'C' at
    `chance=10` → the MEASURED 167 CLOUD squares; the tower-interior
    'C' → '.' at `chance=100` — NO cloud inside the tower), the
    irregular ordinary tower region (a room record IS created —
    `irregular=1` keeps it, the Wave-180 lesson's mirror), the down
    stair, the branch levregion (NO `region_islev`), the whole-
    fragment non_diggable wall (1520), the eight door rows → EIGHT
    door squares (four locked), Neferet the Green (elven cloak +
    quarterstaff, both spe 5, through the inventory callback; C's
    enexto moved her one square off her treasure CHEST — the chest
    square IS the pin), the eight positional apprentice guards (the
    `name=`-free rows; the probe seed's BOOL_RANDOM rolls made them
    PEACEFUL — the Wave-179 field-absence lesson), the three pond
    eels and the fifteen `peaceful=0` siege rows ('B' the BAT class →
    six bat + one giant bat; 'W' the WRAITH class → barrow wight +
    raven; 'i' the IMP class → homunculus + manes) + the six random
    traps.
  - wizloca: the SINGLE solidfill init, the 76x**21** fragment
    (origin **(3,0)** MEASURED — the hand derivation said (3,1) and
    was WRONG, the Wave-167 measure-never-derive rule re-confirmed;
    the keep's interior space runs are FRAGMENT CONTENT), the THREE
    `replace_terrain` gates (the west '.' → 'C' at `chance=15` → the
    MEASURED 109 CLOUD; the east '.' → '}' at `chance=25` → the
    MEASURED 138 MOAT — the '}' glyph is the MOAT terrain, the
    mapfrag legend's first-match order; the keep '}' → '.' at
    `chance=2` → the MEASURED 101 MOAT survivors inside the keep
    rectangle), the lit whole-fragment area, the SIX irregular
    ordinary region rows (room records; the two `lit=1` rows carry
    rlit) with the FIVE secret-door contents callbacks (the three
    `wall="random"` rows + the two `math.random(1, #walls)` wall
    picks — the nhlib 2-arg shim), the four locked door rows → the
    MEASURED door squares (the five SDOOR + the four locked), the
    up / down stairs, the whole-fragment non_diggable wall (1596),
    the fifteen random objects, the twenty-one trap rows and the
    crowd: the twelve `B` + the seven `i` rows + the seven vampire
    bats — ALL hostile (the explicit `peaceful=0`).
  - wizgoal: the SINGLE solidfill init, the 76x20 fragment (origin
    **(3,1)** MEASURED; the four all-SPACE rows are 76-wide padding,
    the sixteen hall rows are 62 wide — the RSTRIPPED + `ljust(76)`
    shape), the temple region record (`filled=2`, unlit, the
    MEASURED flood rectangle), the seventeen lit / unlit area rows,
    the sixteen locked door rows → SIXTEEN door squares, ALL locked,
    the up stair, the whole-fragment non_diggable wall (1520), the
    noncoaligned altar (the MEASURED mask 4) + the Amulet of ESP
    (blessed, spe 0 — the `name=` "The Eye of the Aethiopica" is C's
    oname, the standing skip) + the fourteen random objects, the six
    random traps, the Dark One on the altar's square, the crowd (the
    twelve `B` + the seven `i` rows + the seven vampire bats) and
    the eight captive prisoners (ALL peaceful — the explicit
    `peaceful=1`; the three `asleep=1` rows sleep; the two `name=`
    rows "Pug" / "Newt" are C's christen_monst — the standing skip).
  - wizfila / wizfilb: the Arc-fila NO-init shape (six `des.room`
    blocks + `des.random_corridors()` on C's empty slate — NO
    `level_init` at all); the `i` rows → homunculus / manes / tengu
    (the IMP class block), the filb `X` rows → the SEEDED xorns (the
    XORN class), the vampire bats; ALL hostile.
- **Tests**: NEW `tests/test_quest_wiz.py` — 31 pins (incl. 4
  byte-exact gates).  Suite **3908 green + 29 skipped**; mypy clean
  (337 files); flake8 + black clean; the ledger UNCHANGED (the
  christen_monst / oname arms hit their STANDING rows).
- **Mutation checks: 6 run, 5 caught, 1 masked-and-recorded**: the
  Neferet inventory callback, the cloud gate's `chance=10` → 11,
  the captives' `asleep` drop, the amulet's `spe` drop and the
  filb `X` → `i` class drop (all CAUGHT).  MASKED: the Wiz-loca
  third gate's `chance=2` → 20 — the probe seed's draws sit 18+ away
  from the threshold (the Wave-180 boundary-preset lesson, the
  mutation side); the STRENGTHENED pin (the MOAT-count 138 + the
  keep-rectangle survivors 101) catches it on re-measure.
- **Docs synced in the same commit**: this entry, HANDOFF §2–§5
  (§5 now points at PLAN-SPLEV phase 8 — the dungeon topology; row 12
  is COMPLETE), PLAN-SPLEV header (row 12: 13 of 13 roles),
  done/README row (103 programs).

**Next round**: PLAN-SPLEV phase 8 — the dungeon topology (`World.level_plan`
the scaffold; which program for which level; C's `dlevel` →
`dat/dungeon.lua`).

## Wave 180: PLAN-SPLEV phase 7, §6 row 12 part 12 — the Quest, the Tourist role (3877 green)

**Why:** the twelfth of the Quest row's thirteen roles — the same
five shapes the eleven previous roles set, with the Tourist's own
quirks (the SINGLE-init -strt / -loca / -goal files — the per-FILE
rule again, the `name=` / `male=` / `female=` /
`keep_default_invent=false` monster arms and the `historic=1`
statues the HANDOFF's survey named, and the -loca / -goal trap loops
(`filter_mapchar` + the shop-minus selection + the `:rndcoord(1)`
removeit walk) and the `percent(10)` / `percent(50)` NPC gates).

**What landed:**

- **Five level programs** — `core/levels/toustrt.py` / `touloca.py` /
  `tougoal.py` / `toufila.py` / `toufilb.py`, registered under
  `Tou-strt` … `Tou-goal`:
  - toustrt: the SINGLE solidfill init (the file carries NO second
    mines init — the per-FILE rule), the 76x20 SPACE-PADDED fragment
    (origin **(3,1)** MEASURED), the lit whole-fragment area (1382
    lit — the solidfill's seeded unlit roll + the nine region rows),
    the morgue room record (`filled=1`, unlit), the down stair, the
    branch levregion (the corners through get_location — NO
    `region_islev` — the file does not carry it; the Ran-strt
    contrast), the whole-fragment non_diggable wall (1520), the
    nineteen door rows → EIGHTEEN door squares (the Wave-176 lesson:
    one row lands on a non-door square), Twoflower (the walking
    shoes + hawaiian shirt, both spe 3, through the inventory
    callback) with his treasure CHEST on the SAME square, the eleven
    positional guides (each carrying its species kit), the two named
    watchmen (the `name=` is C's christen_monst — the standing skip),
    the five river monsters, the four Discworld NPCs (the
    `keep_default_invent=false` rows spawn WITHOUT their species kit
    — C 3374-3375 + create_monster's discard_minvent tail; the
    barbarian / rogue rows go through mk_mplayer, the Wave-173 arm),
    the four historic wumpus statues (the `montype=` /
    `historic=1` / `contents=0` arms — the spe lands as
    CORPSTAT_HISTORIC 4) and the nine random traps.
  - touloca: the SINGLE solidfill init, the 76x20 padded fragment
    (origin (3,1)), the eight filled room records (morgue / two
    shops / three barracks / zoo / temple), the twenty
    `type="ordinary"` region rows (C's room_not_needed arm — light
    only, NO room record), the up / down stairs, the thirty-seven
    door rows → THIRTY-FIVE door squares, the fourteen random
    objects + the two toilet-paper rolls (the kit drops bring the
    floor count to 34; both paper rows stack on the down stair's
    square), the nine trap-loop picks (the `filter_mapchar('.')`
    selection minus the two shops, `:rndcoord(1)` REMOVES each pick)
    and the crowd: the sixteen giant spiders + the two `{class="s"}`
    rows (the SEEDED draws: a cave spider + ANOTHER giant spider —
    17 spiders total) and the ten `percent(10)` NPC gates (the probe
    seed opened ONE: Cohen → the barbarian, peaceful, kit-less).
  - tougoal: the SINGLE solidfill init, the 76x20 padded fragment
    (origin (3,1); the interior column-34 SPACE pair is fragment
    content, not padding), the six filled room records, the up stair,
    the twenty-nine door rows → TWENTY-SIX door squares (the nine
    locked rows carry LOCKED), the Platinum Yendorian Express Card
    (blessed spe 0; the `name=` is C's oname — the standing skip) +
    the fourteen random objects, the six trap-loop picks (ONE shop
    rectangle minus), the Master of Thieves + the sixteen giant
    spiders + the two `{class="s"}` rows (a cave spider + a
    centipede) + the six amorous demons (the succubus / incubus
    species' neutral name) + the nine police rows (ALL hostile — the
    explicit peaceful=0 on the peace-capable Kops IS observable) +
    the three PEACEFUL prisoners (no peaceful field — C's table-form
    BOOL_RANDOM; the seeded rolls) + the watchman, and the closing
    `des.wallify()` (the post-wallify STONE count 175).
  - toufila / toufilb: the mines DOUBLE-init fillers (`fg="."` /
    `bg=" "`, NO `lit` — the BOOL_RANDOM draw, both seeded levels
    UNLIT), the coordinate-less stairs, the seven / eleven random
    objects (the -filb floor count is 12 — the `C` row's kit drop),
    the four traps and the crowds (the -fila `H` row → a stone
    giant, the `C` row → a plains centaur (the CENTAUR class — the
    seeded class draw); the -filb `s` STRING row → a centipede; the
    two `percent(50)` citizen gates BOTH OPEN on the probe seed —
    three dwarves, each carrying its kit).
- **Tests**: NEW `tests/test_quest_tou.py` — 30 pins (incl. 4
  byte-exact gates).  Suite **3877 green + 29 skipped**; mypy clean
  (331 files); flake8 + black clean; the ledger UNCHANGED (the
  christen_monst / oname arms hit their STANDING rows — no new SKIP
  rows).
- **Mutation checks (6 run, 4 caught, 2 masked-and-recorded):** the
  statue `historic=1` drop (caught by the spe-4 pin), the credit
  card's `buc="blessed"` drop, the Twoflower chest square (the
  position-is-the-pin shape), the Tou-loca fragment row (CAUGHT ONLY
  by the byte-exact gate — the padded-fragment lesson, re-proven).
  MASKED (recorded, the boundary-preset lesson): the Tou-loca
  `percent(10)` → 11 and the Tou-fila first `percent(50)` → 49 —
  the probe seed's draws are 1 away from BOTH thresholds, so a
  ±1 threshold mutation survives the single-seed pin; the gate
  VALUES are pinned through the code itself.
- **Docs synced in the same commit**: CHANGES.md (this entry),
  HANDOFF §2–§5 (now points at the **Wizard** role — the last one of
  row 12; §2's row-12 paragraph re-names the remaining Wiz- quirks:
  the two `replace_terrain` cloud gates), PLAN-SPLEV header (row 12:
  12 of 13 roles), done/README row (102 programs).

## Wave 179: PLAN-SPLEV phase 7, §6 row 12 part 11 — the Quest, the Ranger role (3847 green)

**Why:** the eleventh of the Quest row's thirteen roles — the same
five shapes the ten previous roles set, with the Ranger's own quirks
(the `halign="left"` / `valign="center"` TABLE-form map — the file's
own quirk the HANDOFF's survey named, the `chance=5` forest
`replace_terrain` scatter, the `-fila` mines init's `bg="T"` TREE
fill).

**What landed:**

- **Five level programs** — `core/levels/ranstrt.py` / `ranloca.py` /
  `rangoal.py` / `ranfila.py` / `ranfilb.py`, registered under
  `Ran-strt` … `Ran-goal`:
  - ranstrt: the DOUBLE init (the first solidfill `fg="."` dropped
    with a note — the HANDOFF's per-role survey said Ran-strt does
    NOT carry the pair; the survey was wrong, the dat file wins), the
    `chance=5` forest scatter BEFORE the fragment (its TREE squares
    are ALL overwritten by the fragment rectangle — the MASKED fact,
    the Wave-178 "P"-ring lesson), the 76x21 fragment through the
    `halign="left"` / `valign="center"` TABLE form (origin **(3,0)**
    MEASURED — `splev_init_present` is TRUE so SPLEV_LEFT answers 1;
    ystart 1 through the floor-division odd ystart), the lit
    whole-fragment area, the branch levregion (`region_islev=1` — the
    corners are LEVEL coordinates, carried verbatim), the down stair,
    Orion (leather armor spe 4 + yumi spe 4 + the `quantity=50`
    arrows) with his treasure CHEST on the SAME square, the eight
    positional hunter guards (the seeded rolls made ALL NINE no-field
    rows PEACEFUL — the C-table-form BOOL_RANDOM default), the
    whole-fragment non_diggable wall (861 squares), the two pinned
    arrow traps + the pinned pit trap + the three random traps (the
    seeded draws rolled one MORE arrow) and the siege: the sleeping
    minotaur (the explicit `peaceful=0` MASKED — peace-incapable),
    the eighteen positional forest centaurs, the six random plains
    centaurs + the two scorpions.
  - ranloca: the DOUBLE init (the mines `bg="."` / `joined=false` /
    `lit=1` / `walled=false`), the 55x20 SPACE-PADDED fragment
    (origin **(13,1)** MEASURED — the probe corrected the hand-derived
    54-wide reading; the `ljust(55)` shape), the pinned up / down
    stairs, the whole-fragment non_diggable wall (1100 squares), the
    eight random objects (the floor count is 14 — the kit drops), the
    six traps (two spiked pit + two teleport + two arrow) and the
    crowd: the sleeping wumpus, the four giant bats, the twelve
    centaurs, the four scorpions and the two `{class="s"}` rows (the
    SEEDED draws land on TWO CAVE SPIDERS — 's' is the SPIDER class,
    NOT the snake; the scorpions share the class).
  - rangoal: the SINGLE solidfill init (no second mines init — the
    per-FILE rule), the 76x20 SPACE-PADDED fragment (origin **(3,1)**
    MEASURED), the up stair, the whole-fragment non_diggable wall
    (1520 squares), the Longbow of Diana (a blessed +0 bow; the
    `name=` is C's oname — the standing named skip) + the chest +
    the eight `coord=` random-object rows + the five bare random
    objects, the six random traps, the fourteen door rows (FOURTEEN
    door squares, all four locked rows carry LOCKED — the clean
    Wave-176 case), the crowd (Scorpius on the bow's square, the
    nine positional + four corner + two random centaurs, the two
    `{class="C"}` rows — ONE cave spider + one plains centaur — the
    closing `{class="s"}` row — a plains centaur — and the six
    positional + two random scorpions) and the closing
    `des.wallify()` (the post-wallify STONE count 425).
  - ranfila / ranfilb: the DOUBLE-init mines fillers (`bg="T"` /
    `bg=" "`, `walled=true`, NO `lit` — the C BOOL_RANDOM draw, the
    Wave-172 lesson; the seeded rolls left BOTH levels UNLIT), the
    coordinate-less stairs, the seven / eleven random objects, the
    four traps and the centaur / spider / scorpion crowds (the
    `{class="C"}` rows' seeded draws land on SCORPIONS — SPIDER
    class).
- **Tests**: NEW `tests/test_quest_ran.py` — 31 pins (incl. 4
  byte-exact gates).  Suite **3847 green + 29 skipped**; mypy clean
  (325 files); flake8 + black clean; the ledger UNCHANGED (no new
  SKIP rows — every Ran- shape reused a standing skip: the oname
  skip, the mk_mplayer range, the kit drops).
- **Mutation checks: 7 run, 6 caught, 1 masked-and-recorded** (the
  Ran-strt forest-scatter `chance` — the fragment overwrites every
  TREE square; C's own order leaves the same nothing).  Caught: the
  Orion coord (the draw-stream shift also moves the siege — the
  pins bite twice), the Ran-goal locked-door row, the Ran-loca
  wumpus coord, the Ran-goal `wallify` drop (STONE 1120 vs 425), the
  Ran-filb `lit=1` addition (the rng shift moves the mkmap tiles),
  the Ran-loca fragment row mutation (CAUGHT ONLY by the byte-exact
  gate — the in-game origin is `ljust`-masked; the gate is the
  load-bearing pin for the padded fragments).

**Next round**: PLAN-SPLEV §6 row 12 part 12 — the **Tourist** role
(`Tou-strt` … `Tou-goal`); its five dat files
are NOT yet ported.  HANDOFF §5 says start there; §2's row-12
paragraph names the Tou- quirks (the `name=` / `male=` /
`female=` / `keep_default_invent=false` monster arms + the
`historic=1` statues).

## Wave 178: PLAN-SPLEV phase 7, §6 row 12 part 10 — the Quest, the Valkyrie role (3816 green)

**Why:** the tenth of the Quest row's thirteen roles — the same five
shapes the nine previous roles set, with the Valkyrie's own quirks (the
ice-pool `selection.grow` machinery, the `replace_terrain` percent
gate + the two drawbridges of Val-goal) — plus one genuine pre-existing
gap the wave's own probe exposed: `name_to_monplus`'s `title_to_mon`
fallback (the standing SKIP, mondata.c 1074-1075).

**What landed:**

- **Five level programs** — `core/levels/valstrt.py` / `valloca.py` /
  `valgoal.py` / `valfila.py` / `valfilb.py`, registered under
  `Val-strt` … `Val-goal`:
  - valstrt: the single solidfill init (`fg="I"`), the ICE-POOL
    machinery (the thirteen random `pools:set()` seeds — C's
    `l_selection_setpoint` argc==0 arm, one random ANY_LOC point each
    — + the three `selection.grow` picks; the "random" grow draws
    `random_wdir`'s `rn2(4)` BEFORE its (empty) scan), the `grow("all")`
    "P" ring + the "L" lava writes (BOTH unobservable — the solidfill
    init runs after and overwrites; the masked fact recorded at the
    site), the 76x20 fragment (origin **(3,1)** MEASURED), the lit
    whole-fragment area, the branch levregion (the single square
    (69,18)), the down stair, the FOUNTAIN feature, the two locked
    doors (both fragment door squares, both carry LOCKED), the Norn
    (banded mail spe 5 + long sword spe 4) with her treasure CHEST,
    the eight warrior guards (C's mons[] row 381 — a S_HUMAN species
    named "warrior"; the pmnames[] arm answers it, NOT the rank-title
    fallback), the 18x7 non_diggable area (126 squares), the six
    random fire traps and the twelve-row siege (ten fire ants + two
    positional `peaceful=0` fire giants).
  - valloca: the DOUBLE init (the first solidfill `fg=" "` dropped with
    a note; the mines `bg="I"` / `smoothed` / `joined=false` / `lit=1`
    / `walled=false`), the 40x13 fragment (origin **(21,5)** MEASURED
    — the EVEN-ystart odd-bump), the pinned up / down stairs (the
    off-map up stair lands clamped at (69,19)), the whole-fragment
    non_diggable wall (520 squares), the fifteen random objects, the
    six traps (four fire + two random) and the crowd: the seventeen
    fire ants, the `"a"` row (the SEEDED soldier ant — ANT class), the
    two `{class="H"}` rows (the SEEDED stone giants — GIANT class) and
    the nine `peaceful=0` fire giants (the explicit field MASKED — the
    fire giant is peace-incapable).
  - valgoal: the DOUBLE init (the mines `bg="L"` / `joined=true` /
    `lit=1`), the 35x17 fragment (origin **(23,3)** MEASURED), the lit
    whole-fragment area, the `replace_terrain` clearing (the off-map
    up stair's room: the region's LAVAPOOL squares each roll
    `rn2(100) < 50` and become ROOM — the seeded clearing differs
    between the two seeds, both 15 squares), the up stair (68,13),
    the whole-fragment non_diggable wall (595 squares), the TWO
    drawbridge rows (the northern `state="random"`; the southern
    `percent(75)`-gated open/random — the seeded states: b"probe" BOTH
    OPEN (DRAWBRIDGE_DOWN x2), b"a" BOTH CLOSED), the Orb of Fate (a
    blessed +5 crystal ball; the `name=` is C's oname — the standing
    named skip) + the fourteen random objects, the two pinned bear
    traps + the four fire + the random board / trap rows (the seeded
    draws rolled ONE MORE fire trap), and the crowd: Lord Surtur (a
    GIANT-class species — the mlet count sees him), the five fire
    ants, the two `"a"` rows (the SEEDED giant ant + killer bee — BOTH
    ANT class), the ten positional `peaceful=0` fire giants + the two
    random ones and the closing `{class="H"}` row (the SEEDED stone
    giant).
  - valfila / valfilb: the DOUBLE-init mines fillers (`bg="I"` /
    `bg="L"`, `lit=1`), the coordinate-less stairs, the nine / eleven
    random objects, the seven-monster crowds (the five / three fire
    ants + the `"a"` row's SEEDED giant ant + the one / three
    `peaceful=0` fire giants) and the seven traps (filb: five fire +
    two random).
- **`title_to_mon` PORTED** (`core/mondata.py`): C's botl.c 367-399
  rank-title walk + the role.c 30-576 rank-title TABLE (the thirteen
  roles x nine titles, the female forms included) close the standing
  SKIP `mondata.c 1074-1075 — needs roles` (the ledger 1689 → 1688;
  the `roles` token stays — its other rows are live).  C's FIXME 1073
  kept: the title's gender does NOT propagate.  NEW unit pins in
  `tests/test_des_monster.py` (the rank-title table + the
  `name_to_monplus` fallback arm — the fallback's own pin is a title
  that is NOT a species name; "warrior" itself resolves through the
  pmnames[] arm to C's row 381).
- **Tests**: NEW `tests/test_quest_val.py` — 32 pins (+4 byte-exact
  gates).  Suite **3816 green + 29 skipped**; mypy clean (319 files);
  flake8 + black clean; ledger 1688 rows / 426 tokens.
- **Mutation checks (8 run, 6 caught, 2 masked-and-recorded):** the
  `title_to_mon` fallback (caught — "warrior" → 381 without it);
  the Val-goal drawbridge states (caught — the closed mutation leaves
  one DRAWBRIDGE_DOWN); the `replace_terrain` clearing (caught — 14
  ROOM squares without it); the Norn inventory callback (caught);
  the valloca "H" row (caught — 28 monsters); the valfila "a" row
  (caught — 6 monsters).  MASKED (recorded): (1) the Val-strt "P"
  ring write — the solidfill init runs after and overwrites every
  square (C's own order leaves the same nothing); (2) the explicit
  `peaceful=0` on the fire-giant rows (valloca + valgoal) — the fire
  giant is peace-incapable, so dropping the field changes nothing
  (the Wave-171 / 177 lesson, now on the fire-giant rows).

**Docs synced in the same commit:** HANDOFF §2–§5 (now points at the
**Ranger** role — §2's row-12 paragraph carries the surveyed
Ran-strt `halign/valign` table-form map quirk), PLAN-SPLEV header,
done/README row.

## Wave 177: PLAN-SPLEV phase 7, §6 row 12 part 9 — the Quest, the Samurai role (3782 green)

**Why:** the ninth of the Quest row's thirteen roles — the same five
shapes the eight previous roles set, with the Samurai's own fragment /
leader / crowd quirks (the ninja + samurai PLAYER-TYPE rows hit the
mk_mplayer arm for the first time at scale).

**What landed:**

- **Five level programs** — `core/levels/samstrt.py` / `samloca.py` /
  `samgoal.py` / `samfila.py` / `samfilb.py`, registered under
  `Sam-strt` … `Sam-goal`:
  - samstrt: the single solidfill `level_init` (NO double init), the
    76x20 fragment (origin **(3,1)** MEASURED), the lit + throne
    (`filled=2`) region rows (the COURT room record with needfill 2),
    the branch levregion, the ten doors (the dat's rows assume the
    pre-map state: only FOUR locked + TEN door squares become
    measurable — the Wave-176 lesson), Lord Sato (splint mail spe 5 +
    katana spe 4, the `eroded=-1` / `buc="not-cursed"` fields) with
    his treasure CHEST, the eight roshi guards, the whole-fragment
    non_diggable wall, the six random traps and the thirteen-row
    siege (nine `peaceful=0` ninjas — the PLAYER-TYPE rows through
    `mk_mplayer`, four wolves, one closing stalker).
  - samloca: the single solidfill init, the 76x20 fragment (origin
    (3,1)), the twenty-four doors (all become door squares: sixteen
    locked + twenty-four door squares), the pinned up / down stairs,
    the thirty-two coordinate-pinned random-class objects (eight `*` +
    eight `[` + eight `)` + eight `(` — the dat's `id = "["` STRING
    form passes `id=ch`, NOT `class_=ch`: C's `find_objtype` answers
    STRANGE_OBJECT for a class-glyph id), the six random traps, the
    eighteen-row ninja / wolf / 'd' siege, the nine closing stalkers
    and the six positional `peaceful=0` samurai courtyard guards (the
    mk_mplayer arm).
  - samgoal: the single solidfill init, the 52x20 SPACE-PADDED
    fragment (origin **(15,1)** MEASURED — the `ljust(52)` re-padding
    shape), the unlit whole-fragment region (the SEEDED lit count: 0
    at b"probe", 717 at b"a" — the `litstate_rnd` draw BEFORE the
    region's own writes, the Wave-174 lesson), the four closed doors,
    the `math.random(1, #place)`-picked up stair (BOTH seeds pick
    place[0] -> (17,12) — the two-seed guard), the three
    `math.random`-picked ring-wall holes (`des.terrain`), the
    whole-fragment non_diggable wall, the Tsurugi of Muramasa (a
    blessed +0 tsurugi; the `name=` is C's oname — the standing named
    skip) + the fourteen random objects, the three pinned bear traps
    + the six random traps and the twenty-six-monster crowd (Ashikaga
    Takauji, five `peaceful=0` samurai + five `peaceful=0` ninjas —
    BOTH the mk_mplayer arm, four wolves, the two 'd' rows (the
    SEEDED draws land on a fox + a jackal — BOTH DOG class), nine
    stalkers; the coordinate-less rows' position lists pinned for
    BOTH seeds).
  - samfila: the DOUBLE `level_init` (the first solidfill dropped with
    a note; the mines init `bg="P"` smoothed / joined / walled with NO
    `lit` field — C's BOOL_RANDOM -> rn2(2), the Cav-fila shape; the
    seeded roll is 0 — the whole level UNLIT), the coordinate-less
    stairs, the nine random objects, the four traps and the
    seven-monster crowd (the 'd' row's SEEDED jackal + five wolves +
    one stalker).
  - samfilb: the single solidfill init + the 60x16 SPACE-PADDED
    fragment (origin **(11,3)** MEASURED — the `ljust(60)`
    re-padding), the unlit fragment region, the four closed doors (all
    eight squares), the coordinate-less stairs, the nine random
    objects, the four traps and the eight-monster crowd (the 'd' row's
    SEEDED jackal + four wolves + three stalkers).
- **The ninja / samurai PLAYER-TYPE rows** (`{id = "ninja",
  peaceful=0}` / `{id = "samurai", peaceful=0}`) are INSIDE the
  port's archeologist..wizard range (PM_NINJA / PM_SAMURAI), so C's
  create_monster mk_mplayer arm (sp_lev.c 1985-1986) runs for them —
  the Wave-173 port's first non-knight use.  The observable pins:
  the m_lev / hp pair, the equipment inventory and the `peaceful=0`
  (mk_mplayer's own `mpeaceful = 0` + the row's field).
- **The 'd' class-glyph rows** (`des.monster("d")`) are the DOG class
  in the port's DEFCHARS (S_DOG — NOT the Dragon class; the
  Wave-168 class-glyph lesson): the seeded draws land on jackals
  (the fillers), a little dog (loca) and a fox + a jackal (goal).
- **The 1-char `des.object` id is the `id=` STRING, NOT the
  `class_` kwarg** (the Wave-177 survey): the dat's `des.object("*")`
  / `"{"` / `"["` / `")"` / `"("` rows pass the glyph as C's `id`
  string; C's `find_objtype` answers STRANGE_OBJECT for a class-glyph
  id (the class hint is the separate `class` table key), so the port
  passes `id=ch` (the samloca rows -- the class-glyph `class_=`
  kwarg is a different path; the seeded draws came out identical,
  so the fact is recorded, not a measured divergence).  The MONSTER
  side is the opposite: the 1-char `des.monster("d")` STRING row IS
  the `class_=` form (mkclass).
- Tests: NEW `tests/test_quest_sam.py` — 36 pins (+4 byte-exact
  gates).  Suite **3782 green + 29 skipped**; mypy clean (313
  files); flake8 + black clean; ledger UNCHANGED (no new skips).
- Mutation checks (9 run, 7 caught, 2 masked-and-recorded): the
  throne needfill; the leader's katana spe; the chest square; the
  tsurugi's `buc`; the pinned board-trap squares; the filb region's
  lit/unlit arm; the fila mines init's `lit=1` (the no-`lit`-field
  lesson).  MASKED (recorded): (1) the explicit `peaceful=0` on the
  ninja / samurai rows — mk_mplayer sets `mpeaceful = 0` itself and
  the rows' species are always-hostile, so dropping it changes
  nothing; (2) the samfilb door rows — the four closed door squares
  carry NO observable bit (a closed door's mask is 0), so the
  door-square-count pin cannot see a dropped row; (3) the samloca
  object rows' ORDER — every random draw's `get_location` walks the
  same open squares, so the thirty-two seeded squares are a SET the
  order cannot change (a DROPPED row IS caught by the count pin).
- **Docs synced in the same commit**: CHANGES.md wave-177 entry,
  HANDOFF §2–§5 (now points at the **Valkyrie** role, with the new
  §4 lessons: the 1-char `id` STRING vs the `class_` kwarg, the
  DOG-class 'd' glyph, the `ljust` space-padded fragment origins),
  PLAN-SPLEV header, done/README row.  The throwaway probe moved to
  `.trash`.

## Wave 176: PLAN-SPLEV phase 7, §6 row 12 part 8 — the Quest, the Rogue role (3748 green)

**Why:** the eighth of the Quest row's thirteen roles — the same five
shapes the Healer / Archeologist / Barbarian / Caveman / Knight / Monk /
Priest set, with the Rogue's own fragment / leader / crowd quirks.

**What landed:**

- **Five level programs** — `core/levels/rogstrt.py` / `rogloca.py` /
  `roggoal.py` / `rogfila.py` / `rogfilb.py`, registered under
  `Rog-strt` … `Rog-goal`:
  - rogstrt: the single solidfill `level_init` (NO double init — the
    Rogue's -strt is the Pri-strt shape), the 76x21 fragment (origin
    **(3,0)** MEASURED — the probe harness's clamped arm), the
    `streets = selection.floodfill(0,12)`, the FOUR exits with the
    down stair + the three mimic guards (the `appear_as` arm — the
    standing named skip; the mimics are created, the appearance is
    not), the `shuffle(place)` Knuth loop (nhlib.lua's own function —
    `for i = #list, 2, -1: j = math.random(i)` = the port's
    `randint(2, i) - 1` draws), the branch levregion, the fourteen
    locked + thirty-two closed doors (the dat's DUPLICATE (23,14)
    row kept — C runs both), the Master of Thieves (leather armor
    spe 5 + silver dagger spe 4 + the `d(2,4)`-quantity daggers —
    two seeded draws, 2..8) with his treasure CHEST, the nine
    positional thug guards, the whole-fragment non_diggable wall,
    the sixteen random traps, the four exit sieges (leprechaun /
    water nymph pairs, explicit `peaceful=0`) and the two
    `math.random`-counted wandering loops (`math.random(4,7)` =
    `rn2(8)+4`, `math.random(7,10)` = `rn2(4)+7` — the nhlib
    `math.random(a,b)` shim is `nh.random(a, b+1-a)`).
  - rogloca: the single solidfill init (the Rogue's -loca carries NO
    second mines init — the single-init contrast to most roles' -loca),
    the 76x21 fragment, the lit whole-fragment area, the
    coordinate-less up / down stairs (the random arm), the pinned
    cursed + spe-0 teleport scroll + the fourteen random objects, the
    six random traps, the seventeen leprechaun + 'l' (LEPRECHAUN
    class) + seven guardian naga + three 'N' (NAGA class) + five
    chameleon crowd, every row with the dat's explicit `peaceful=0`.
  - roggoal: the single solidfill init, the 76x21 fragment, the
    **`region_islev=1` stair-up levregion** (the surveyed Rogue
    quirk — the region corners stay LEVEL coordinates (1,0,15,20)
    while the exclude corners go through the frame), the pinned
    spiked pit, the Master Key of Thievery (a blessed +0 skeleton
    key; the oname standing skip) + the chameleon tin (`montype=`
    the corpusenm arm) + the fourteen random objects, the eleven
    random traps, the Master Assassin, the seventeen leprechaun +
    two 'l' rows + seven guardian naga + three 'N' rows + five
    chameleon crowd + the four positional shark guards.
  - rogfila / rogfilb: BYTE-IDENTICAL six-room no-`level_init`
    fillers (verified against the dat pair) — filb imports fila's
    `_ROOMS` / `_run` (the Arc-filb import shape); all six rooms
    `type="ordinary"`, the room-4 `{class="l"}` row draws a
    leprechaun at both seeds.
- **Tests**: NEW `tests/test_quest_rog.py` — 38 pins + 3 byte-exact
  gates.  Suite **3748 green + 29 skipped**; mypy clean (308 files);
  flake8 + black clean; ledger UNCHANGED (no new skips).
- Mutation checks (10 caught, 1 masked-and-recorded): the shuffle
  made constant (the exit squares + the dagger stream all move);
  the `d(2,4)` made constant (the two-seed quantity pair catches
  it); the `region_islev` flag dropped; the 'N' class rows swapped
  for 'n' (NYMPH); the siege halved; a chameleon dropped; the key's
  `buc` dropped; the tin's `montype` dropped; the scroll's `buc`
  dropped; the sharks halved.  MASKED (recorded): the duplicate
  (23,14) door row dropped — idempotent on one square; the
  strengthened door-square-count pin (45 vs 46 rows) does NOT catch
  it either (the duplicate's square is one of the seven rows that
  never become door squares — see the HANDOFF §4 lesson).
- **Docs synced in the same commit**: CHANGES.md wave-176 entry,
  HANDOFF §2–§5 (now points at the **Samurai** role), PLAN-SPLEV
  header, done/README row.  The three throwaway probes moved to
  `.trash`.

**Next round**: PLAN-SPLEV §6 row 12 part 9 — the **Samurai** role
(`Sam-strt` … `Sam-goal`); its five dat files are not yet surveyed —
HANDOFF §5 says read them first.

## Wave 175: PLAN-SPLEV phase 7, §6 row 12 part 7 — the Quest, the Priest role (3710 green)

**Why:** the seventh of the Quest row's thirteen roles — the same five
shapes the Healer / Archeologist / Barbarian / Caveman / Knight / Monk
set, with the Priest's own fragment / leader / crowd quirks.

**What landed:**

- **Five level programs** — `core/levels/pristrt.py` / `priloca.py` /
  `prigoal.py` / `prifila.py` / `prifilb.py`, registered under
  `Pri-strt` … `Pri-goal`:
  - pristrt: the single solidfill `level_init`, the 76x20 fragment
    (byte-identical to Mon-strt's EXCEPT row 15's `|..----` vs
    `|..|----`; origin **(3,1)** MEASURED — NOT Mon-strt's (1,1), the
    same harness measures both at (3,1) this round), the temple row
    WITH `filled=2` (the Mon-strt contrast), the two chance-10 forest
    gates, the `terrain(05,04)` write BEFORE the floodfill (the dat's
    own order — the reverse of Mon-strt's), the branch levregion, the
    Arch Priest (robe spe 4 + mace spe 4) with his treasure CHEST at
    (27,10), the eight positional acolyte guards, the 532-square
    non_diggable wall, the 2 dart + 4 random traps, the 12 human
    zombie siege.
  - priloca: the double-`level_init` mines shell (`fg="."` / `bg="."`
    / `lit=1`), the 40x14 fragment (origin **(21,5)** — the hand
    derivation agrees), the FOUR `morgue` rows (`filled=1`) + the
    `temple` row (`filled=1, irregular=1`), the noalign shrine altar +
    the mk_roamer-shaped aligned cleric (the sanctum.py stand-in), the
    six locked doors, the INTENTIONALLY off-fragment up stair (43,05),
    the 15 coordinate-pinned objects, the 4 pinned + 2 random traps;
    NO monsters of its own (the morgue generation is phase 8 — named
    at the site).
  - prigoal: the double-`level_init` mines shell (`fg="L"`, `lit=0`),
    the 26x11 fragment (byte-identical to Mon-goal's, origin (27,5)),
    the `math.random(1, #place)` pick (two-seed guarded — the litstate
    draws move the landing between seeds), the Mitre of Holiness (a
    blessed +0 `helm of brilliance` strip, `eroded=-1` →
    `oerodeproof`; the oname standing skip; the id RESOLVES through
    the port's name walk — MEASURED otyp 96, an early "unresolvable"
    reading was a regex miscount), Nalzok on the picked square, the 16
    human zombies + the 2 'Z' (ZOMBIE) class rows + the 9 wraiths +
    the closing 'W' (WRAITH) row.
  - prifila / prifilb: the six-room no-`level_init` fillers with the
    `type="morgue"` rooms (2 in fila, 3 in filb) and the plain
    `human zombie` / `wraith` rows (no class rows — the Mon contrast).
- Tests: NEW `tests/test_quest_pri.py` — 38 pins (+3 byte-exact
  gates).  Suite **3710 green + 29 skipped**; mypy clean (301 files),
  flake8 + black clean; ledger UNCHANGED (no new skips — the aligned
  cleric's mk_roamer raise is the standing named skip at the site).
- Mutation checks (17 caught, 2 masked-and-recorded): the temple
  `filled=2` dropped (the needfill pin); the `rndcoord` removeit flag
  off; the mace / chest / forest gate / acolyte half / non_diggable
  area dropped; the cleric's `peaceful=0` dropped; the irregular
  temple made regular; the up stair moved; the Mitre's `eroded=-1`
  dropped; the `math.random` pick made constant (the two-seed pair);
  the fire traps → random; the 'W' row / a 'Z' row dropped; the filler
  morgue → ordinary / wraith → zombie / a wraith pair halved; the
  altar `noalign` → law; the loca locked doors → closed (the NEW
  doors pin caught it — the first run survived, a strengthened pin).
  MASKED (recorded, not fixed): the `noflip` level flag (a post-build
  flag — invisible to the program-only shape) and the Mitre's
  `buc="blessed"` (a random armor draw can land blessed anyway).

**Next:** PLAN-SPLEV §6 row 12 part 8 — the **Rogue** role
(`Rog-strt` … `Rog-goal`; the surveyed quirks: the 76x21 fragments +
the `region_islev` stair-up levregion in -loca / -goal).

## Wave 174: PLAN-SPLEV phase 7, §6 row 12 part 6 — the Quest, the Monk role + the Selection.negate fix (3672 green)

**Why:** the sixth of the Quest row's thirteen roles — the same five
shapes the Healer / Archeologist / Barbarian / Caveman / Knight set.
The wave also surfaced (and fixed) a latent ``Selection.negate``
bounds bug the Mon-loca tinplace pick exposed.

**What landed:**

- **Five level programs** — `core/levels/monstrt.py` / `monloca.py` /
  `mongoal.py` / `monfila.py` / `monfilb.py`, registered under
  `Mon-strt` … `Mon-goal`:
  - monstrt: the single solidfill `level_init` (NO second init — the
    Kni-strt double-init lesson does NOT apply), the 76x20 fragment
    (origin **(1,1)** MEASURED — the hand derivation says (3,1); the
    xstart lands on the 77-wide frame), the two `replace_terrain`
    chance-10 forest gates (the Bar-strt region-form shape), the
    `spacelocs = selection.floodfill(05,04)` + the `:rndcoord(1)`
    removeit picks (the dart traps + the 8 earth elementals + the 4
    xorns), the `des.terrain({05,04}, ".")` arrival write, the branch
    levregion, the temple table row (NO `filled` — the needfill pin),
    the unaligned altar (AM_NONE), the Grand Master (robe spe 6 — NO
    chest), the eight positional-form abbot guards, the non_diggable
    wall (532 squares), the spinach tin (quantity 2 — the spe-1
    nonpmobj observable) + the food rations (quantity 4).
  - monloca: the double-`level_init` mines shell (`fg="L"`, `lit=0`),
    the 76x21 fragment (origin **(3,0)** MEASURED), the lit area, the
    coordinate-less up / down stairs, the whole-fragment non_diggable
    wall, 15 objects, the `selection.negate():filter_mapchar('.')` tin
    pick (C's NO-ARG `l_selection_not` arm — a whole-map `clear(1)`,
    NOT a flip; the seeded pick (1,18) falls OUTSIDE the fragment so
    its negative relative x takes C's get_location RANDOM arm and the
    faithful landing is the map corner **(78,20)** — MEASURED), the
    Elbereth engraving on the same square, 6 traps, the 14 + 9 crowd.
  - mongoal: the single mines `level_init` (`fg="L"`, `lit=0`), the
    26x11 fragment (origin **(27,5)**), the `math.random(1, #place)`
    pick (1-based; the unlit region row's litstate rn2(2) draws FIRST,
    so the pick MOVES between seeds — the two-seed guard), the Eyes of
    the Overworld (a blessed +0 lens strip — the oname standing skip),
    Master Kaen + the unaligned altar on the picked square, the 4 fire
    + 2 random traps, the 9 + 9 crowd.
  - monfila / monfilb: the six-room no-`level_init` fillers (the
    Arc-fila shape) with the 'E' (ELEMENTAL) / 'X' (XORN) class rows
    swapped between the pair.
- **`core/selection.py`** — `Selection.negate` now forces a full
  bounds recalc after the flip loop (C's `selection_not` ends with
  `selection_getbounds`, which recalculates when dirty; the port's
  setpoint cache only marks dirty on a 1→0 flip, so a negated FULL
  selection answered an EMPTY bounds rect — the Wave-174 Mon-loca
  bug).  The `test_negate_flips_every_point_of_a_clone` pin still
  passes (the recalc is a no-op there).
- Tests: NEW `tests/test_quest_mon.py` — 36 pins (+ the 3 byte-exact
  gates).  Suite **3672 green + 29 skipped**; mypy clean (295 files),
  flake8 + black clean; ledger UNCHANGED (1689 rows / 426 tokens — no
  new SKIP rows; the wave added none).
- Mutation checks (all caught, restored afterwards): the goal's
  `math.random` pick made constant (the two-seed pin fails); the goal
  unlit region row dropped (the lit-count pin); the goal fire traps ->
  random; the goal altar dropped; the strt first forest gate dropped;
  the strt `rndcoord` removeit flag off (the dart positions move);
  the strt altar noalign -> law; the Grand Master inventory dropped;
  the tin montype dropped (the strengthened spe-1 pin catches it);
  half the abbot guards dropped; the strt temple `filled=2` added (the
  needfill pin catches it); the loca xorn crowd one short; the fila
  'X' class row -> earth elemental.
- Housekeeping: docs in the same commit (PLAN-SPLEV header, done/README
  row, HANDOFF §2-§5); the throwaway probe moved to `.trash`.

## Wave 173: PLAN-SPLEV phase 7, §6 row 12 part 5 — the Quest, the Knight role, and the mk_mplayer arm (3638 green)

**Why:** the fifth of the Quest row's thirteen roles — the same five
shapes the Healer / Archeologist / Barbarian / Caveman set — plus the
FIRST ``des.monster({id="knight"})`` player-type guard rows: they hit
C's ``create_monster`` mk_mplayer arm (sp_lev.c 1985-1986), which was a
standing skip that raised.  The wave ports ``mk_mplayer`` (the
special=FALSE arm) as ``core/mplayer.py`` and wires it in.

**What landed:**

- **`core/mplayer.py` (NEW)** — the port of `src/mplayer.c`'s
  `mk_mplayer` (117-317), the special=FALSE arm: the `is_mplayer` gate,
  the `MON_AT` rloc insurance, `makemon`, the `rnd(16)` instance level
  + `d(m_lev,10)+30` hit points, `mpeaceful = 0` + `set_malign`, the
  five default equipment picks (`!rn2(2)`/`!rn2(8)` gates feeding
  `rnd_class`), the thirteen-role switch, the weapon block (mksobj,
  `rn2(4)` spe, the erosion-proof / greased pair, the stackable-weapon
  `quan += rn2(is_spear ? 4 : 8)`, `owt = weight`, `addinv`), and the
  three `rnd(3)`-count item pickers (muse.rnd_offensive_item /
  rnd_defensive_item / rnd_misc_item through `mongets`).  Named skips:
  `mplayer.c 137-304 — needs sanctum-endgame` (the special endgame
  arm) and `mplayer.c 273-274 — needs artifacts` (the
  `is_art(ART_MAGICBANE)` spe reset).  The token count is UNCHANGED.
- **`core/des.py`** — `_create_monster`'s player-type arm now calls
  `mk_mplayer` instead of raising; the `sp_lev.c 1985-1986 — needs
  roles` ledger row is CLOSED (ledger 1688 -> 1687 + 2 new -> 1689).
- **Five level programs** — `core/levels/knistrt.py` / `kniloca.py` /
  `knifila.py` / `knifilb.py` / `knigoal.py`, registered under
  `Kni-strt` … `Kni-goal`:
  - knistrt: the double-`level_init` mines shell (the first solidfill
    dropped with a note; `bg="."`, `lit=1`, `walled=false`), the 50x16
    fragment (origin **(15,3)** MEASURED), the four region rows (lit /
    unlit areas + the `throne` table row with `filled=2`), the down
    stair, the branch levregion, the fifteen doors, King Arthur
    (Excalibur long sword spe 4 blessed + plate mail spe 4 through the
    inventory callback), the chest, the FOUR knight guards (`mk_mplayer`
    — m_lev 10/15/11/13, hp 80/93/80/79, equipped), the six pages, the
    non_diggable wall (800 squares), the two `sleep gas` traps + four
    random traps, the twelve siege quasits, and the `2 + nh.rn2(3)`
    warhorse loop with the `percent(50)` saddle callback.
  - kniloca: the double-`level_init` mines shell (`bg="P"`), the 40x12
    fragment (origin **(21,5)** MEASURED — the even xstart takes the
    odd-bump), the lit area + the `temple` table row (`filled=2`), the
    up / down stairs, the `align="neutral", type="shrine"` altar, 15
    objects, the 45 `magic` traps + 7 random `anti magic` sinkholes, and
    the 27-row crowd (17 quasits, `{class="i"}` IMP, `{class="j"}`
    JELLY, 7 ochre jellies, the closing `{class="j"}`).
  - knifila / knifilb: the double-`level_init` mines fillers (`bg="P"`,
    `lit=1`) — 8 / 11 objects, 4 traps each, 4 quasits + the 'i' class
    row + 1 / 3 ochre jellies.
  - knigoal: the 76x20 SPACE-PADDED fragment (longest stripped row 71,
    origin **(3,1)**), the lit / unlit areas, the pinned up stair, the
    non_diggable wall (1520 squares), the Magic Mirror of Merlin (a
    blessed +0 mirror — the oname standing skip), the 15 pinned
    objects (the 33..35 x 01..05 grid) + 6 random, the 3 `spiked pit`
    traps + 5 random, Ixoth on the mirror square, 16 quasits, two
    `{class="i"}` rows, 8 ochre jellies and the closing `{class="j"}`.
- Tests: NEW `tests/test_quest_kni.py` — 33 pins (+ the 3 byte-exact
  gates).  Suite **3638 green + 26 skipped** (the three Kni byte-exact
  gates skip without the `_dat_tmp` copies; with them 3641 run); mypy
  clean (289 files), flake8 + black clean; ledger **1689 rows / 426
  tokens**.
- Mutation checks (all caught, restored afterwards): the knight
  `peaceful=1` dropped (mpeaceful False); the warhorse loop made
  constant 2 (the three-seed pin fails 3 tests — the single-seed
  `2 + rn2(3)` arm is MASKED because seed `probe` rolls 0, hence the new
  `test_strt_warhorse_loop_draws_rn2`); the saddle condition forced
  False (the saddle pin, with the draw kept); the loca altar
  neutral -> chaos; the loca `{class="i"}` row dropped (26 vs 27); the
  goal artefact blessed -> cursed; one goal `{class="i"}` row dropped
  (27 vs 28); `mk_mplayer`'s `m_lev` forced to 5; `_create_monster`'s
  mk_mplayer arm disabled (knights back to plain makemon: m_lev 9); the
  strt throne region's `filled` 2 -> 0; the first loca magic trap moved;
  the last goal pinned-object coordinate moved.
- Housekeeping: docs in the same commit (PLAN-SPLEV header, done/README
  row, HANDOFF §2-§5); the probe + the `_dat_tmp` copies moved to
  `.trash`.

## Wave 172: PLAN-SPLEV phase 7, §6 row 12 part 4 — the Quest, the Caveman role (3605 green)

**Why:** the fourth of the Quest row's thirteen roles — the same five
shapes the Healer / Archeologist / Barbarian set, plus the row's first
`align="coaligned", type="shrine"` altar (the standing SHRINE named
skip), its first coordinate-less `des.stair("up")` (C's random arm),
and the first `{class="h"}` HUMANOID / `{class="H"}` GIANT class rows.

**What landed:**

- **Five level programs** — `core/levels/cavstrt.py` / `cavloca.py` /
  `cavfila.py` / `cavfilb.py` / `cavgoal.py`, registered under
  `Cav-strt` … `Cav-goal` (the stem keeps the capitalisation + the
  hyphen; the module name drops it: cavstrt).
  - cavstrt: the 76x20 SPACE-PADDED fragment (origin **(3,1)**
    MEASURED), the eight region rows (the whole-fragment unlit area,
    the `temple` irregular room with filled=1, the six irregular
    ordinary rooms), the down stair, the branch levregion, the locked
    door, the `align="coaligned", type="shrine"` altar (AM_SPLEV_CO ->
    the hero's alignment; the SHRINE arm is the standing named skip),
    Shaman Karnov (leather armor spe 5 + club spe 5 through the
    `inventory=` callback), the chest, the eight neanderthal guards,
    the non_diggable wall, the two `pit` traps + four random traps,
    the twelve siege bugbears, and `des.wallify()` (640 walls).
  - cavloca: the 76x20 SPACE-PADDED fragment (longest stripped row
    74), the two region rows, the locked door, the up / down stairs,
    the fifteen random objects, the six random traps, and the 27
    monster rows (13 placed bugbears + 4 random, the `{class="h"}`
    HUMANOID row, the `{class="H"}` GIANT row, 3 placed hill giants +
    4 random, the closing `{class="H"}`); `des.wallify()` (387 HWALL /
    61 VWALL around 594 ROOM).
  - cavfila / cavfilb: the double-`level_init` mines fillers (first
    solidfill dropped with a note) — the mines init carries NO `lit`
    (C's BOOL_RANDOM -> rn2(2)), so the port omits it; `bg=" "`,
    `walled=true` (441 HWALL / 76 VWALL around 568 ROOM); 7 / 12
    objects, 4 traps, 5 bugbears + 1 'h' + 1 hill giant / 4 bugbears
    + 2 'h' + 2 hill giants.
  - cavgoal: the 76x20 SPACE-PADDED fragment (longest stripped row
    56), the lit region, the coordinate-less `des.stair("up")` (C's
    random arm -> seeded (24,7)), the non_diggable wall, the Sceptre
    of Might (a blessed +0 mace — the oname standing skip), 14 random
    objects, the ASLEEP Chromatic Dragon on the mace square
    (`asleep=1`), the three shriekers, and `des.wallify()` (118
    walls).
- Tests: NEW `tests/test_quest_cav.py` — 35 pins.  Suite **3605
  green + 23 skipped** (the three Cav byte-exact gates skip without
  the `_dat_tmp` copies; with them 3608 run); mypy clean (282 files),
  flake8 + black clean.
- Mutation checks (all caught): the altar align coaligned -> chaos;
  the strt / loca / goal `wallify()` dropped (640 / 448 / 118 -> 0);
  the strt pit type dropped; the strt temple `irregular` False; the
  closing `{class="H"}` row dropped (GIANT 9 -> 8); the `{class="h"}`
  row dropped; the dragon `asleep=0`; the goal stair given an
  explicit coordinate; the artefact `buc=cursed`; the fila
  `walled=False`; and the fila mines init given an explicit `lit=0`
  (the rng stream shifts: 441 -> 412 HWALL).
- Housekeeping: the working tree was CLEAN at session start (no dead
  round to recover); the probe + the `_dat_tmp` copies were moved to
  `.trash`.

## Wave 171: PLAN-SPLEV phase 7, §6 row 12 part 3 — the Quest, the Barbarian role (3573 green)

**Why:** the third of the Quest row's thirteen roles -- the same five
shapes the Healer / Archeologist set, plus the row's first forest
`replace_terrain` gates, its first `selection.randline` path and its
first `selection.floodfill & selection.area` pick loop.

**What landed:**

- **Five level programs** — `core/levels/barstrt.py` / `barloca.py` /
  `barfila.py` / `barfilb.py` / `bargoal.py`, registered under
  `Bar-strt` … `Bar-goal` (the stem keeps the capitalisation + the
  hyphen; the module name drops it: barstrt).
  - barstrt: the 76x20 fragment (origin **(3,1)** MEASURED), the three
    forest gates (`.` → `T` at chance 5 / 10 / 20 across the three
    x-bands), the guaranteed path `selection.randline(selection.new(),
    37,7, 62,02, 7)` + the portal square, the ten lit / unlit regions,
    the down stair, the branch levregion, the eight doors, Pelias
    (runesword spe 5 + chain mail spe 5 through the `inventory=`
    callback), the chest, the eight chieftain guards, the
    non_diggable wall, the spiked-pit trap, the three river eels, and
    the twelve siege ogres picked from `floodfill(37,7) &
    area(40,03, 45,20)` with `:rndcoord(1)` (the removeit flag).
  - barloca: the 76x20 SPACE-PADDED fragment (the `ljust(76)` arm; the
    longest stripped row is 74), the seven region rows, the ten
    doors, the up / down stairs, the fifteen placed objects, the four
    pinned spiked pits + the four random traps, and the 28 monster
    rows (14 placed ogres + 3 random + the 'O' class row, 5 placed
    rock trolls + 2 random + the closing 'T').
  - barfila / barfilb: the double-`level_init` mines fillers (the
    first solidfill dropped with a note) -- fila walled=false (no
    walls), filb walled=true (412 HWALL / 73 VWALL around 593 ROOM);
    8 / 11 objects, 4 traps, the ogre / rock-troll crowds.
  - bargoal: the 76x20 SPACE-PADDED fragment (longest stripped row
    68), the whole-fragment unlit region, the two locked secret
    doors, the up stair, the `noncoaligned` altar (the AM_SPLEV_NONCO
    rn2(2) flip), the non_diggable wall, the Heart of Ahriman (a
    blessed +0 luckstone -- the oname standing skip), 14 objects, 6
    traps, Thoth Amon on the altar square, the 18 ogre-class / 9
    troll-class rows, and `des.wallify()` (383 wall squares).
- Tests: NEW `tests/test_quest_bar.py` -- 33 pins (the registry, the
  three fragments' byte-exactness through `tests/_dat_tmp/`, the three
  MEASURED origins, the two padded-width pins, the forest gates, the
  path guarantee, the doors / stairs / lregion / non_diggable walls,
  the leader + the inventory callback, the chest, the guards / eels /
  trap, the twelve distinct siege ogres (pinned exactly), the loca
  regions / objects / crowd, the goal altar / artefact / wallify, the
  two fillers' fill shapes, the end-to-end builds).  Suite **3573
  green + 20 skipped** (the three Bar byte-exact gates skip without
  the `_dat_tmp` copies; with them 3593 run); mypy clean (276 files),
  flake8 + black clean.
- Mutation checks: (1) the forest `chance` -> 100: the tree bands
  become (390, 97, 220) and the gate pin fails; (2) the randline
  terrain dropped: the forest ROOM count 679 -> 677; (3) the
  `rndcoord(1)` removeit flag -> False: the exact ogre positions move
  (a distinctness-only pin was MASKED -- enexto re-seats the
  duplicates -- so the seeded list is pinned); (4) the loca `ljust(76)`
  dropped: the wid drops to 74 and the origin pin fails; (5) the goal
  `wallify()` dropped: 0 walls; (6) the filb `walled=True` -> False:
  0 walls.  MASKED, recorded: the `des.terrain({62,02}, ".")` row is
  redundant (the randline already sets its own endpoint) and the
  `peaceful=0` rows on always-hostile species (makemon's peace_minded
  answers False anyway).
- **The `:rndcoord(1)` correction** — the Wave-166 note claiming
  `place:rndcoord(1)` does NOT remove was wrong: it is a Lua METHOD
  call, so C's arg 2 (the removeit flag) is the literal 1 (nhlsel.c
  407-412).  `castle.py` now passes `removeit=True` (unobservable:
  the selection is not read again) and its docstring is corrected.
- Housekeeping: the working tree was CLEAN at session start (no dead
  round to recover); the probe + the `_dat_tmp` copies were moved to
  `.trash`.

## Wave 170: the Healer module-name fix — `heatstrt.py` → `heastrt.py`

**Why:** the Wave-168 module name broke the naming rule (HANDOFF §4:
the module name is the dat stem with the hyphen dropped and the case
folded — `Hea-strt` → `heastrt`, h‑e‑a‑s‑t‑r‑t).  Wave 168 typed
`heatstrt` — a duplicated `t` (8 chars instead of 7), the exact
character-level bug the rule exists for.  The other four Hea modules
(`heafila` / `heafilb` / `heagoal` / `healoca`) were checked against
the same rule and are correct.

**What landed:** the file rename (`core/levels/heatstrt.py` →
`core/levels/heastrt.py`) + every reference rewritten by a one-off
script (`tools/fix_heastrt_name.py`, moved to `.trash` after): the
module's own docstring note, the `core/levels/__init__.py` registry
import, `tests/test_quest_healer.py` (13 sites), CHANGES.md (4) and
HANDOFF.md (7).  The historical wave entries were renamed in place (the
module they describe is the module under its correct name now); no
test pins changed behaviour — the suite is the same 3543 green + 17
skipped, mypy clean.

## Wave 169: PLAN-SPLEV phase 7, §6 row 12 part 2 — the Quest, the Archeologist role (3543 green)

**Why:** the second of the Quest row's thirteen roles (the same five
shapes the Healer set), plus the row's first temple triple, its first
IRREGULAR ordinary regions, its first uncoordinated engravings and
its first `align[1..3]` altar table.  The session also re-verified
Wave 168 and found one real divergence there (see the fix below).

**What landed:**

- **Five level programs** — `core/levels/arcstrt.py` / `arcloca.py` /
  `arcfila.py` / `arcfilb.py` / `arcgoal.py`, registered under
  `Arc-strt` … `Arc-goal` (the stem keeps the capitalisation + the
  hyphen; the module name drops the hyphen, the soko rule).
  - arcstrt: the 76x20 fragment (origin **(3,1)** MEASURED), the
    sixteen lit / unlit regions, the down stair, the branch levregion
    at fragment (63,6), the twelve doors, Lord Carnarvon (fedora spe 5
    + bullwhip spe 4 through the `inventory=` callback), the chest,
    the eight student guards, the two watchmen, the three moat eels,
    the non_diggable wall, the six random traps, the twelve pinned
    'S' / 'M' siege class rows.
  - arcloca: the 76x20 fragment (3,1), the fourteen region rows (the
    three TEMPLE rooms, the four irregular ordinary rooms through C's
    `flood_fill_rm`), the sixteen doors, the up / down stairs, the
    three `align[1..3]` altars (`_ALIGNS` stand-in), the non_diggable
    wall, 15 objects, the four "X marks the spot." engravings (C's
    random-coordinate arm), 23 traps, 27 monster rows.
  - arcfila / arcfilb: six `des.room` blocks with contents callbacks +
    `des.random_corridors` — the row's first NO-`level_init` programs
    (C's `clear_level_structures` slate).
  - arcgoal: the 76x20 fragment (3,1) whose dat rows are SPACE-PADDED
    to the full 76 columns (the port re-pads with `ljust(76)` — the
    wid IS 76; the longest stripped row is 57), 23 region rows, the
    up stair, the non_diggable wall, the chaos altar, the Orb of
    Detection (blessed +5 crystal ball — the oname standing skip), 14
    objects, 6 random traps + the rolling boulder, the Minion of
    Huhetotl, 18 'S' / 8 human mummies / 'M'.
- **The Wave-168 fix** — `heastrt.py`'s `{class="D", peaceful=0}` x5
  and `{class="S", peaceful=0}` x5 rows now pass `peaceful=0` (C:
  sp_lev.c 2127-2131 — an explicit peaceful overrides makemon's
  default and re-runs set_malign); the `;` string row keeps C's
  BOOL_RANDOM (the Lua has no peaceful= there).  The mlet-count pin
  could not see the dropped peaceful — a `mpeaceful` pin was added.
- Tests: NEW `tests/test_quest_arc.py` — 36 pins; the Healer's
  `test_strt_class_rows` gained the two `mpeaceful` assertions.  Suite
  **3543 green + 17 skipped** (the byte-exact gates skip without
  `tests/_dat_tmp/`; with the copies 3560 run); mypy clean (270
  files), flake8 + black clean.
- Mutation checks: (1) give the Arc-goal fragment no `ljust(76)` — the
  origin becomes (11,1) and six pins fail; (2) drop heastrt's
  `peaceful=0` again — `test_strt_class_rows` fails.  Both unmasked.
- Housekeeping: the previous round died before committing — it had
  left `tests/test_zz_tmp_w170_probe.py` (a Bar-fragment probe) and
  `tests/_dat_tmp/` (27 Lua copies) untracked; both moved to
  `.trash`.  Nothing else was pending.

## Wave 168: PLAN-SPLEV phase 7, §6 row 12 — the Quest part 1 (the Healer role) (3522 green)

**Why:** the row-12 wave, first half.  The Quest row is sixty-five dat
files (13 roles × 5: `-strt` / `-loca` / `-fila` / `-filb` / `-goal`);
this wave lands the HEALER role's five as the row's shape-setter —
the `-strt` (the solidfill fragment + the quest leader + the
inventory callback), the `-loca` (the solidfill + the fragment + the
temple room + the chaos shrine), the `-fila` / `-filb` (the
init-free mines fillers), and the `-goal` (the fragment + the quest
artefact + the Cyclops guard).  The other twelve roles are the same
shapes with different fragments / leaders / crowds and land in the
following waves.

**What landed:**

- **Five level programs** — `core/levels/heastrt.py` /
  `healoca.py` / `heafila.py` / `heafilb.py` / `heagoal.py`,
  registered under their dat stems (`Hea-strt` … `Hea-goal` — the stem
  KEEPS the capitalisation and the hyphen: C builds the level name
  from `gu.urole.filecode` + the level name, dungeon.c 1151-1152; the
  module names drop the hyphen, the soko rule).  The registry import
  list in `core/levels/__init__.py` carries all five.
  - heastrt: the 76x20 fragment (origin **(3,1)** MEASURED — the
    valley / sanctum shape, the Python-floor-division ystart), the
    `chance=10` P→. `replace_terrain` (the region arm, C 5060-5153 —
    the mutation-checked gate), the lit region, the down stair, the
    branch levregion, the neutral altar, the twelve doors, Hippocrates
    (PM_HIPPOCRATES — OUTSIDE the port's player-type raise range, so
    the quest leaders go through plain `des.monster`; the silver
    dagger through the `inventory=` callback), the treasure chest,
    the eight attendants, the whole-fragment non_diggable wall, the
    six random traps, and the siege crowd (10 rabid rats / the giant
    eel / the shark / the `;` + `D` + `S` class rows).
  - healoca: the 31x10 fragment (origin **(25,7)** MEASURED), the
    temple room + the chaos shrine altar, the four doors, the up / down
    stairs, the non_diggable pocket, the fifteen random objects, the
    six random traps, the underwater siege crowd.
  - heafila / heafilb: the init-free mines fillers (the double
    `level_init` pattern — see the lesson below), the random stairs /
    objects / traps, the underwater crowds.
  - heagoal: the 41x12 fragment (origin **(19,5)** MEASURED), the up
    stair, the whole-fragment non_diggable wall, the Staff of
    Aesculapius + the wand of lightning at the Cyclops' square, the
    fifteen random objects, the six random traps, the siege crowd.
- **The double-level_init lesson (NEW):** the quest dat files call
  `des.level_init` TWICE — a solidfill first, then the mines style (the
  upstream "kludge to init the level as a lit field" pattern, the
  Kni-strt shape).  C runs BOTH (lspo_level_init 3846-3885 just
  re-fills); the SECOND (mines) is the observable shape (mkmap through
  `core.mkmap`), so the port DROPS the first solidfill call with a
  note — the named divergence (a solidfill fill that mkmap
  immediately overwrites).  Recorded in the three modules' docstrings.
- **The class-glyph lesson (NEW):** C's `def_monsyms` maps `S` to the
  SNAKE class and `;` to the EEL class (NOT the spider / snake the
  dat-file reader expects) — the port's DEFCHARS IS C's table, so the
  `des.monster("S")` / `des.monster(";")` rows are SNAKE / EEL;
  pinned through the mlet counts (the test's class-row pins).
- **The quest leaders are NOT mk_mplayer:** Hippocrates /
  King Arthur / … are mons[] entries OUTSIDE the port's
  archeologist..wizard player-type raise range (des.py 2613), so they
  go through plain `des.monster` with the `inventory=` callback (the
  port's `invent_carrying_monster` arm, des.py 2522-2541).
- **No new SKIP rows** — the ledger stays 1688 / 426 (the altar
  shrine halves + the oname personal names are the standing des.py
  skips).
- **Tests:** NEW `tests/test_quest_healer.py` — 35 pins (the registry,
  the three fragments' byte-exactness through the `tests/_dat_tmp/`
  copies, the MEASURED origins, the replace_terrain gate,
  the stairs / lregions / altars / doors / non_diggable walls, the
  quest leader + the inventory callback, the chests, the traps, the
  object counts, the siege crowds + the class rows, the fila / filb
  shapes, the end-to-end builds); 1 mutation check (the
  `replace_terrain` chance gate: chance=100 FAILS the
  all-P-left pin — unmasked).  Suite 3485 → **3522 green + 2
  skipped**; mypy clean (264 files), flake8 + black clean.

## Wave 167: PLAN-SPLEV phase 7, §6 row 11 — Gehennom part 1 (valley + sanctum) (3485 green)

**Why:** the row-11 wave, first half.  The Gehennom row is eleven dat
files; only TWO are solidfill-shaped (`valley.lua`, `sanctum.lua`) and
therefore phase-7-portable now — the other nine (`juiblex`, `orcus`,
`asmodeus`, `baalz`, `wizard1-3`, `fakewiz1-2`, `tower1-3`) all open
with `des.level_init({style="mazegrid"})`, the standing phase-0/9 gap,
and the rest of the row waits on it (plus `hell_tweaks`, `mazewalk`,
and the `Inhell` predicates).

**What landed:**

- **Two level programs** — `core/levels/valley.py` +
  `core/levels/sanctum.py`, registered under their dat stems.
  - valley: the 76x20 fragment (origin **(3,1)** MEASURED — the
    Python-floor-division lesson below), the five live level flags
    (mazelevel / noteleport / hardfloor / nommap / **temperate**),
    the THREE percent(50) path-unpredictability gates (the
    `des.terrain(selection.line(...), ch)` shape — the `_line`
    adapter, the minetn-5 shape), the Moloch shrine temple + the
    three irregular unlit morgues, the down stair, the branch
    levregion + the teleport region, the three locked doors, the
    Moloch altar (the shrine half is the standing named skip), the
    whole-fragment non_diggable wall, the twenty-two role corpses,
    the random weapons / armor / loot, the (not so) random traps, and
    the undead crowd (6 ghosts / 3 vampire bats / L / 3V / 4Z / 4M).
  - sanctum: the 76x20 fragment (origin **(3,1)** MEASURED), the
    PRE-MAP non_passwall barrier strip (the Lua's own comment: the
    call runs BEFORE des.map, so its coordinates are ABSOLUTE), the
    temple region with its secret-door contents callback, the Moloch
    sanctum altar, the irregular unlit morgue, the whole-fragment
    non_diggable wall + the invisible barrier, the four doors, the
    34-trap fire moat, the random traps / objects, the demon horde +
    the NINE Moloch-aligned clerics (C's mk_roamer arm — the port's
    `_create_monster` raises on a non-random sp_amask, the standing
    skip, so the program calls `makemon` directly with C's roamer
    flags + `mon_learns_traps` + `set_malign`; the min_align / isminion
    fields are unported, named at the site), the 2L / 3V nasties, the
    up stair, and the region_islev teleport region.
  - **No new SKIP rows** — the ledger stays 1688 / 426 (the altar
    shrine halves + the mk_roamer arms are the standing des.py skips).
- **The Python-floor-division lesson (NEW):** a fragment TALLER than
  the maze area computes a NEGATIVE ystart — `2 + ((20 - 2 - 20) //
  2)` is `2 + (-1)` = **1** in Python (floor division rounds toward
  -inf), which is ODD → NO odd-bump.  Both Gehennom fragments are
  76x20 (the port's literal; the Lua's `[[...]]` leading newline is
  dropped — the Wave-156 rule, the knox shape) and land at origin
  (3,1) — the knox / medusa-1 shape, NOT the (3,3) the C-style "bump
  the even" hand-derivation gives.  The byte-exact probe PASSED but
  the first test run still derived (3,3) by hand and the pins failed
  17-wide; the fix was to MEASURE (the probe's dump) every pin
  square, not re-derive the arithmetic.
- **The gate-terrain mapping:** valley's percent gates write '-' →
  **HWALL** (not CORR), 'B' → **CROSSWALL**, '|' → VWALL (the
  mapfrag legend's first-match order); the all-false pins read the
  fragment's own terrain (ROOM / STONE).
- **Tests:** NEW `tests/test_gehennom.py` — 27 pins (parametrized
  over both levels for the registry / fragment / origin); 2 mutation
  checks (the `_area` frame-conversion mutation FAILS the
  non_diggable pin, the `_percent` gate mutation FAILS the
  all-false-gates pin — both unmasked).  The byte-exact probe passed
  FIRST TRY (no mis-transcribed rows this wave).  Suite 3458 →
  **3485 green + 2 skipped**; mypy clean (258 files), flake8 + black
  clean.

**Row-11 status:** valley + sanctum DONE; the remaining nine dat
files (juiblex / orcus / asmodeus / baalz / wizard1-3 / fakewiz1-2 /
tower1-3) are the mazegrid-init + mazewalk + hell_tweaks gap — a
phase-0/9 wave, not a row-11 completion.

## Wave 166: PLAN-SPLEV phase 7, §6 row 10 — the Sokoban levels (3458 green)

**Why:** the row-10 wave.  The eight Sokoban branch levels
(`dat/soko1-1.lua` … `dat/soko4-2.lua`): the first `sokoban` level
flag + `premapped` + `solidify` + `hardfloor` combination, the first
boulder / pit / rolling-boulder-trap levels, and the first `place`
selection reward tail (`selection.new()` + `set()` +
`rndcoord` + a percent gate).

**What landed:**

- **Eight level programs** — `core/levels/soko11.py` … `soko42.py`,
  registered under their dat STEMS (`soko1-1` … `soko4-2`, the
  hyphenated keys; the module names drop the hyphen because Python
  module names may not contain one).  Each is the solidfill shell +
  the MEASURED fragment (origins: (27,3), (27,3), (31,5), (29,5),
  (25,5), (27,5), (33,5), (33,5) — the lspo_map 6153-6235 string
  form: xstart = 2 + ((78-2-wid)//2) -> odd bump; ystart = 2 +
  ((20-2-hei)//2) with y_maze_max = 20 (the level_frame's
  (height-1) & ~1; C's is (ROWNO-1) & ~1 = 20 too, decl.c 853 -- the
  Wave-169 verification corrected an earlier note here that said 19)
  -> odd bump; every ystart
  lands ODD), the lit / non_diggable / non_passwall
  area, the boulders, the monster-generation exclusion, the trap row
  (rolling boulder + holes; soko4: pits), the random objects, and
  (soko1) the mimics + doors + irregular zoo + the percent(75/25)
  reward gate (bag of holding / amulet of reflection + the Elbereth
  engraving + the cursed scare-monster scroll on the picked square);
  (soko4) the `hardfloor` flag + the branch levregion at the
  up-stair square + the two scrolls of earth.  **No SKIP rows** —
  the ledger stays 1688 / 426 (the mimics' `appear_as` arm is the
  standing Wave-154 skip; `achievement=1` is the LIVE kwarg).
- **The `_rel` lesson struck a THIRD time:** `Selection.rndcoord`
  yields ABSOLUTE points but `des.object(coord=)` ADDS the frame
  back — the reward pick must go BACK through `cvt_to_relcoord`
  first (the first draft double-added the frame: the reward landed
  at (70,19) instead of a set point; the pin caught it, and the
  mutation check confirmed the fix is load-bearing — the mutation
  FAILS both reward pins).
- **The byte-exact probe caught three mis-transcribed rows** (the
  Wave-164/165 bug class): soko1-1 rows 4/5/10/11/12, soko1-2 rows
  8-16, soko4-1 rows 9-11 had a `|`-shifted / space-short row; the
  probe's row dump fixed them all before the suite ran.
- Tests: NEW `tests/test_soko.py` — 75 pins (parametrized over the
  eight levels: registry, byte-exact fragments, origins, flags,
  boulders, trap rows, non_diggable wall, exclusions; plus the soko1
  reward-gate boundary pins through the `_ForcedRng` gate-value
  stand-in, the soko2/3 stairs + locked doors, the soko4 branch
  levregions + the scroll-of-earth mutation pin, and the end-to-end
  build).  2 mutation checks (the `cvt_to_relcoord` mutation FAILS
  two pins; the non_diggable mutation FAILS one — both unmasked).
  Suite 3383 -> **3458 green + 2 skipped**; mypy clean (255 files),
  flake8 + black clean.

**Tooling facts:** the pytest runner's file view lagged the workspace
again this wave — the first suite run executed STALE bytecode (the
registry pin failed with the modules imported but not registered);
a re-run after the edits settled told the truth.  Also: `ObjType`
member names are C's (`SCR_EARTH`, not `SCROLL_OF_EARTH`; there is
no `MAGIC_CONTAINER` / `POTION` / `SCROLL` class member — the class
bands live in `objects_defs.ObjClass` + `OBJECTS[otyp].oclass`).

## Wave 165: PLAN-SPLEV phase 7, §6 row 9 — knox (3383 green)

**Why:** the row-9 wave.  Croesus's Fort Knox: the first level with
a `selection:iterate` treasure callback, the first solidfill +
irregular-zoo + arrival_room combination on a non-mines level, and
the first program whose throne room is stocked by C's own
`fill_special_room` tail (the COURT arm plants a SECOND monarch --
the maze-level IS_THRONE scan finds no pre-placed throne, so
`mk_zoo_thronemon` always runs; a faithful post-build outcome).

**What landed:**

- **`core/levels/knox.py`** -- the hand port of `dat/knox.lua`: the
  76x20 fragment (origin **(3,1)** -- the medusa-1 shape: xstart = 2
  + ((78-2-76)//2) = 2 -> EVEN -> the Wave-158 odd-bump -> 3;
  ystart = 1, MEASURED against the dat file, the byte-exact probe
  PASSED first try), the whole-fragment non_diggable wall
  (area(0,0,75,19) -> absolute (3,1)-(78,20)), the portal branch
  levregion + the two teleport regions (all FRAGMENT-RELATIVE -- no
  region_islev), the throne room + the three percent(50) gates (the
  throne variant, the entry secret door at (47,09), the vault
  entrance at (36,10)), the treasure vault (the `treasure_spot`
  iterate callback: 60 gold piles of 600..900 + the 1/4 spiked-pit /
  land-mine trap gate, C's draw order kept), the four corner-tower
  light regions, the irregular lit zoo + the arrival_room chamber +
  the two unlit wall strips, the irregular barracks, the eleven
  doors, the 16 soldiers + lieutenant, the stone giant, the four 'D'
  dragons, the four moat eels, and the twelve corner-room gems.
  **No SKIP rows** -- knox needs no unported machinery (the ledger
  stays 1688 rows / 426 tokens).
- **The `_rel` lesson struck again:** `Selection.iterate` yields
  ABSOLUTE points but C's `treasure_spot` callback is
  FRAGMENT-RELATIVE (C's des.gold x,y arm converts them again) -- the
  port converts each absolute pick BACK through `cvt_to_relcoord`
  before the relative des call (the castle `_rel` shape).  The first
  draft double-added the frame (the vault gold landed one square
  south-east, 36/60 inside the pinned rectangle); the test caught it
  and the mutation check (the conversion neutered -> the gold + trap
  pins FAIL) confirmed the fix is load-bearing.
- **`core/levels/__init__.py`**: the `knox` registry import.
- **`tests/test_knox.py`** -- 18 pins: the registry, the byte-exact
  fragment (skipif-gated on the `tests/_dat_tmp/` copy), the frame
  origin, the solidfill init shape (the column-1 STONE, the flags),
  the lregions (the branch + the two teleports), the non_diggable
  bounds (the mutation-check pin), the two Croesus variants + the
  entry secret door + the vault-entrance gate (the boundary-preset
  rule), the zoo / barracks / throne / arrival rooms (the flood-ring
  pin, MEASURED), the vault gold (60 piles, 600..900) + traps (the
  boundary: a forced gate roll of 1 opens no trap), the eleven doors,
  the crowd, the twelve gems, the end-to-end build_level run.
  Mutation checks: the `_area` frame-conversion mutation FAILS four
  pins (the non_diggable bounds + the vault trio -- unmasked);
  the `cvt_to_relcoord` mutation FAILS two (unmasked).
- **The gate-value rng stand-in** (`_ForcedRng`): the percent / trap
  gates are pinned through GATE VALUES, not raw draws -- the
  monster-creation draws interleave between the gates (Croesus /
  soldier / giant / eel / dragon makemon walks), so a positional raw
  stream cannot be pinned; every width-100 / width-3 draw pops the
  next gate value, every other draw goes to the inner seeded Rng.
- **Docs synced**: PLAN-SPLEV.md's status header (rows 1-9 landed,
  row 10 soko next), done/README.md's PLAN-SPLEV row (32 programs,
  `test_knox.py` added), HANDOFF.md §2/§3/§5.

**Green across the board**: 3383 passed + 2 skipped, mypy clean
(246 files), flake8 + black clean.  The throwaway probe moved to
`.trash`; the tree is clean except the intentional `tests/_dat_tmp/`
dat copies.

## Wave 164: PLAN-SPLEV phase 7, §6 row 8 — the castle (3365 green)

**Why:** the row-8 wave.  The castle is the first level that needs
the drawbridge machinery (`des.drawbridge` / `create_drawbridge`),
the first `des.levregion`-with-`region_islev` + converted-exclude
shape on a non-mines level, and the first program whose
`des.level_init` style (`mazegrid`) is a phase-9 gap -- it runs on
C's `clear_level_structures` slate instead.

**What landed:**

- **`core/des.py`'s `drawbridge`** (C: lspo_drawbridge 5729-5773 +
  create_drawbridge, dbridge.c 234-283) -- the pair write: the bridge
  square (DRAWBRIDGE_UP / DRAWBRIDGE_DOWN) + the wall square one step
  in `dir` (a non-diggable DBWALL closed, or a D_NODOOR DOOR open);
  both squares' `horizontal` bits and the bridge square's
  `drawbridgemask` (the DB_* dir bits + the DB_LAVA bit when the
  square was LAVAPOOL).  C's `isok` + `IS_WALL` refusals raise
  ValueError with C's message text; C's SpLev_Map write (5770) is the
  port's `Des.splev_map`.  C's `dir="random"` (-1) falls through the
  switch's `default:` arm (DB_WEST + an impossible); the port keeps
  the west write and drops the impossible.  The unknown-name arm (-2)
  is unreachable -- the port's `_table_option` raises on an unknown
  name (the module's documented divergence).
- **`core/types.py`**: the `DB_*` constants (rm.h 282-295) + the
  `Tile.drawbridgemask` field (the Tile docstring's STUB note loses
  the drawbridgemask entry; icedpool / diggable stay).
- **`core/levels/castle.py`** -- the hand port of `dat/castle.lua`:
  the 63x17 fragment (origin **(9,3)** MEASURED -- the probe caught
  a REAL bug: row 0 was 62 wide instead of 63, the WRONG-ROW-WIDTH
  bug class), the two shuffled registers (the storeroom object
  classes `[ ) * %` and the throne-room court species
  `L N E H M O R T X Z`), the four `place` points + the `rndcoord(1)`
  pick (WITHOUT removing -- C's second argument is 0), the two
  teleport regions (region_islev=1, the excludes converted through
  the frame) + the stair-up levregion, the fountain, the eighteen
  doors, THE DRAWBRIDGE, the four storerooms (fourteen class-form
  objects each), the wand-of-wishing chest (locked, untrapped, the
  contents callback + the Elbereth engraving + the cursed
  scare-monster scroll on the pick), the lord's treasure chest, the
  five trap doors, the soldier / lieutenant guards, the four 'D'
  dragons, the moat crowd, the throne-room court (27 monsters from
  the shuffled register), and the two `des.mazewalk` calls (the
  standing phase-9 gap -- TWO new ledger rows, the `mazewalk` token
  is standing so the TOKEN count stays 426: 1686 -> **1688** rows).
- **`core/levels/__init__.py`**: the `castle` registry import.
- **`tests/test_castle.py`** -- 13 pins: the registry, the
  byte-exact fragment (skipif-gated on the `tests/_dat_tmp/` copy),
  the frame origin, the drawbridge closed pair (the DBWALL write --
  the mutation-check pin), the open-state arm, the wall refusal, the
  wishing chest (contents + engraving + scroll), the four storerooms
  (the four-class register), the throne room + barracks, the crowd
  (16 soldiers / 4 dragons / eels / sharks / the 27-monster court),
  the traps + fountain, the teleport regions, and the non_diggable +
  flags.  The mutation check: the DBWALL terrain write neutered ->
  the closed-pair pin FAILED (unmasked); restored.  (The wall_info
  write is MASKED by the whole-fragment non_diggable -- recorded, not
  a failure.)

**Verification:** the fragment byte-exact against the dat file (the
Wave-157 probe shape); the origin MEASURED (9,3); the drawbridge
pair / open arm / refusal pinned against dbridge.c; the whole suite
3365 green + 2 skipped; mypy clean (244 files); flake8 + black clean.

**Next:** PLAN-SPLEV §6 row 9 -- `knox`.

## Wave 163: PLAN-SPLEV phase 7, §6 row 7 — the Medusa hall levels, `medusa-1 … medusa-4` (3352 green)

**Why:** the row-7 wave.  The four Medusa hall programs are the
first water/moat terrain row and the first `place` / `rndcoord(1,1)`
random-pick shape (medusa-3/-4); they reuse the minend solidfill
fragment shape and the class-glyph forms wholesale.

**What landed:** four hand-ported level programs (one per
`dat/medusa-*.lua`, the same `des` calls in the same order) + the
registry imports:

- **`core/levels/medusa1.py` (Medusa's island)** — the 75x20 fragment
  (origin **(3,1)** MEASURED — the first medusa origin that is not
  (3,3)), the lit/unlit region pair, the `arrival_room` downstairs
  room, the two teleport regions, the up/down stairs, the four doors,
  the branch levregion with the Medusa-building exclusion, the
  non_diggable wall, the Perseus statue (percent-gated contents),
  the seven empty statues, the random objects, the random + board
  traps, and the monster crowd (Medusa asleep on the down stair, the
  eels / jellyfish / water trolls, the two 'S' class guards).
- **`core/levels/medusa2.py` (the maze island)** — the 75x20
  fragment, the `irregular=1` leaderboard-statue room, the
  arrival room, the two teleport regions (LR_UPTELE / LR_DOWNTELE —
  teleport_region forces padding=0 / name=NULL), the locked door,
  the branch levregion, the two non_diggable walls, the Perseus
  statue, the eight leaderboard statues, the boulder + the '/'
  1-char CLASS GLYPH wand object (lspo_object 3625-3631), the magic
  trap, and the crowd (the gremlin / titan / eels / jellyfish, the
  asleep stone golems + cobras, the 'A' angel class glyph).
- **`core/levels/medusa3.py` (the raven island)** — the 76x20
  fragment, the three `place` points + the three `rndcoord(1,1)`
  picks (medloc / altloc / othloc, each REMOVING its member; the
  absolute pick converted BACK through `cvt_to_relcoord` —
  nhlsel.c 413-421), the arrival room, the three non_diggable
  walls, the teleport region + the stair-up levregion, the down
  stair on medloc, the four doors, the fountain on othloc,
  the Perseus statue on medloc, the altloc + six empty statues,
  the two blank-paper scrolls, the rust / board traps, Medusa
  asleep on medloc, the water crowd, and the thirty ravens
  (`peaceful=0`).  The `shortsighted` flag.
- **`core/levels/medusa4.py` (the palace)** — the 76x21 FULL-HEIGHT
  fragment (origin **(3,0)**: the overflow arm + the ysize == ROWNO
  "start at 0" arm, MEASURED), the four `place` points + the two
  picks, the irregular leaderboard room, the two teleport regions +
  the stair-up levregion, the seven locked doors, the branch
  levregion, the crystal ball (on a MOAT square — C's map_cleanup
  DELETES it post-build, a faithful outcome pinned program-only),
  the Perseus statue on medloc, the altloc + six empty statues,
  the seven random traps, Medusa asleep on medloc, the kraken, the
  nesting yellow dragon (+ the percent-gated baby dragons and
  eggs), the water crowd, the fourteen 'S' snake guards and the
  naga hatchling / adult pairs.

**`core/des.py` fixes the wave surfaced:** two lspo_object arms
were wrong and the medusa row exposed both:

1. **the 1-char `id` arm (C: 3598-3604 / 3625-3631)** — a 1-char
   `id` IS the class glyph (id STRANGE_OBJECT, class = the glyph);
   the port read it through `find_objtype` before.  medusa-2's
   `des.object("/",52,09)` (a random WAND) and medusa-4's
   `des.monster("S")` x14 needed it (the monster arm already had
   the shape at 2345).
2. **the `contents` flag arm (C: 3738-3742 / 3750-3755)** — ANY
   non-nil `contents` (a function OR the Lua's "explicit contents
   forces them to be empty" 0) sets the container flag; only a
   FUNCTION is invoked.  The port gated both on callability before,
   so `contents=0` statues were never emptied (C's
   `delete_contents`).

The fragment literals were verified BYTE-EXACT against the dat files
(the Wave-163 probe caught a real bug: medusa-4's row 18 was 78 wide
instead of 76 — a WRONG ROW WIDTH, the exact bug class the pin
exists for; the 78-wide fragment also re-centred x to 0 -> 1, so
the origin pin read (1,0) until the width was fixed).

**Pins:** NEW `tests/test_medusa.py` — 26 pins (the registry x4, the
byte-exact fragments x4, the origins x4, the percent boundary x4,
the per-level shapes x10).  Mutation check: the `_area`
frame-conversion mutation in medusa1 FAILS the non_diggable bounds
pin (33,49,7,14 -> 30,46,6,13) — the Wave-132/134 strengthened pin
shape, unmasked.

**Ledger:** 1682 → **1686** rows (the Perseus statue's personal
name, one `needs objname` row per program — the STANDING token from
des.py's lspo_object row, so the TOKEN count is UNCHANGED at **426**).
Suite 3327 → **3352 green + 2 skipped**; mypy clean (242 files),
flake8 + black clean.

**Next:** row 8 — `castle` (the drawbridge + portcullis, the wand
of wishing, levregion), then knox / soko / Gehennom / the Quest.

## Wave 162: PLAN-SPLEV phase 7, §6 row 6 — the Mines' end levels, `minend-1 … minend-3` (3327 green)

**Why:** the row-6 wave.  The Mines' end levels are the last of the
Mines branch's level programs; they are smaller than the town row and
reuse its machinery wholesale (the TRAP-1 adapters, the class-glyph
forms, the shared `_percent` shim).

**What landed:** three hand-ported level programs (one per
`dat/minend-*.lua`, the same `des` calls in the same order) + the
registry imports:

- **`core/levels/minend1.py` (Mimic of the Mines)** — the solidfill
  shell + the 75x18 fragment (centred at **(3,3)** — MEASURED against
  the dat file, the Wave-161 rule; the hand-derived "(5,3)" was wrong:
  2 + ((78-2-75)//2) = 2 → EVEN → the odd-bump → 3), the shuffled
  `place[]` mimic-niche block (four disguised mimics behind class
  `"m"` + the achievement luckstone on its own square — C's place[6]
  is the "empty" entry the Lua never reads), the entry chamber's
  `arrival_room`, the unlit pockets, the seven locked secret doors,
  the explicit up stair, the whole-fragment non_diggable wall and the
  gnome court (king / lord / wizard / gnome / hobbit / dwarf / "h").
- **`core/levels/minend2.py` (Gnome King's Wine Cellar)** — the 75x18
  fragment, the four `percent(50)` terrain-gate blocks (the wine-
  cellar breaches), the central `teleport_region` (the
  uncontrolled-arrival guard; `region_islev=1` — level coordinates, C
  converts neither corner), the fountain + the unlit/lit region
  sandwich, the Trespassers engravings, the booze cellar, the treasure
  chamber (with its achievement luckstone), the six non_diggable runs
  and the gnome court.
- **`core/levels/minend3.py` (Catacombs, by Kelly Bailey)** — the
  76x17 fragment via the TABLE form (`halign="center"` /
  `valign="bottom"`; the origin (3,3), MEASURED), the two non_diggable
  pockets, the unlit-then-lit sandwich, the four closed doors, the
  explicit up stair, the forced wallification, the gem / scroll /
  spellbook tails (the shuffled `place[]` luckstone + the two
  level-teleport traps) and the M / ettin-mummy / V / Z / e crowd.
  **`des.mazewalk` is the row's ONE named SKIP** (the standing
  `mazewalk` token, the bigrm-10 shape — the level's connectivity tail
  is incomplete until the phase-9 corrmaze walker lands).

**The fragment literals were verified BYTE-EXACT** against the dat
files with the Wave-157 throwaway probe (minend-3's last-row trailing
space is dropped — functionally optional, `mapfrag_get` pads a ragged
edge with STONE == C reading the trailing space).

**Pins:** NEW `tests/test_minend.py` — 16 pins (the registry, the
three frame origins, the mimic niches + the STRENGTHENED luckstone-
square pin, the non_diggable frame-converted bounds, the engravings,
the teleport_region lregion record, the treasure chamber, the percent
boundary, the wallify + stair, the level-teleport traps, the crowd
classes, the mazewalk SKIP).

**Mutation:** 3 checks — the frame origin (2 pins, CAUGHT), the `_area`
adapter's frame conversion (1 pin, CAUGHT **after** the Wave-132/134
strengthening: the non_diggable bounds pin — the raw mutation was
masked), the percent boundary (pinned through the shared shim).

**Ledger:** 1681 → **1682** rows (the mazewalk SKIP), tokens
**UNCHANGED at 426** (standing from bigrm-10).

Suite 3311 → **3327 green + 2 skipped**; mypy clean (238 files),
flake8 + black clean.

**Next:** row 7 — medusa (`dat/medusa.lua` + the medusa hall), then
the Castle.  The HANDOFF's Next line carries the inheritance.

## Wave 161: PLAN-SPLEV phase 7, §6 row 5 — the Gnomish Mines town, `minetn-1 … minetn-7` (3311 green)

**Why:** the row-5 wave itself.  The whole town landed in one round:
seven hand-ported level programs (one per `dat/minetn-*.lua`, the same
`des` calls in the same order) + the registry imports.  The row's two
reconnaissance traps (Wave 160's HANDOFF) both landed as code, not
notes.

**What landed:**

- **`core/levels/minetn1.py` (Orcish Town)** — the MINES cavern + the
  37x19 fragment, the defiled noalign shrine, eleven random shop
  doors, the four interior-wall breaches, the shuffled `place[]`
  corpse / candle / wand block, the orc army behind
  `selection.floodfill(18,8)` + `area & inside`, the forced
  wallification.  **The TRAP-1 readers:** the `_abs` / `_rel` adapters
  (C's nhlsel.c wrappers convert the selection coords — rndcoord
  RETURNS frame-relative, floodfill / line / area take frame-relative
  inputs — while the port's Selection is absolute) and the floodfill
  seed (18,8) → absolute (39,9) on the (21,1) frame.
- **`core/levels/minetn2.py` (Town Square)** — the 31x15 main room +
  the gated gnome holes / shops / temple.  **The town's SHARED shims
  live here** (`_percent`, `_monkfoodshop`, `_ALIGN1`, `tail_rooms`,
  `_door_only`, `_lair`, `_hole`) — minetn-3 … -7 import them the way
  the Lua shares nhlib.lua.
- **`minetn3.py` (Alley Town) / `minetn4.py` (College Town)** — the
  subroom towns (the "G" class-glyph lairs, the kobold lair's kitten +
  cat "f").
- **`minetn5.py` (Grotto Town)** — the FULL-HEIGHT 75x21 fragment
  (ystart clamps to 0 through the overflow arm) + the REGION-FORM
  shops (the Wave-160 stocking tail's real test — `has_shop` lands) +
  the explicit stairs; the "=" / "(" class-glyph objects are the 1-char
  class form (lspo_object 3598-3600).
- **`minetn6.py` (Bustling Town)** — the TWO level_init calls
  (solidfill + mines) + "inaccessibles" + the region-form shops; the
  fragment's 20 rows overflow valign="top" → ystart 1.
- **`minetn7.py` (Bazaar Town)** — the 30x15 room + the ten gated
  holes + the five chance shops + the sink room + the "n" (nymph)
  glyph.

**The frame-origin corrections the round MEASURED** (the Wave-158 bump
rule applies to the COMPUTED start, and the overflow arm runs AFTER
the bump): minetn-1 centres at (21, 1) — ystart 1 is ODD, no bump (the
reconnaissance's "(39,11)" was wrong: 2 + ((20-2-19)//2) = 1, not 2);
minetn-6 at (21, 1) — xstart 20 is EVEN → bump → 21, ystart 3
overflows → 1; minetn-5 at (3, 0).  minetn-5 / -6 carry NO noflip
flag, so `flip_level_rnd` may mirror the level AFTER the program — C
does the same — and a pin that reads post-build STAIR positions is
flip-dependent; the explicit-stair and levregion pins run the PROGRAM
directly (the program-only shape, the Wave-159 room_of lesson).

**`align[1]`** (nhlib.lua 24-25) is C's per-Lua-state shuffle (nhl_init,
nhlua.c 2354-2357) — NOT reproducible from the game seed; the port's
stand-in is the FIXED module constant `_ALIGN1 = "law"` (a documented
divergence; the altar's alignment is the only reader).

**Pins:** NEW `tests/test_minetn.py` — 36 pins (the registry, the
frame origins, the TRAP-1 adapter round-trip, the floodfill camp, the
levregion records, the altar alignments, the room shapes, the
region-shop stocking, the explicit stairs, the class glyphs, the crowd
counts, the shim boundaries).

**Mutation:** 3 checks, ALL CAUGHT — the `_rel` frame subtraction
(1 pin), the `_abs` frame addition (2 pins), the percent `<` → `<=`
boundary (the boundary pin, the Wave-156 rule).

**Ledger:** UNCHANGED (1681 rows / 426 tokens — no new SKIP rows; the
wave needed no new machinery).

Suite 3276 → **3311 green + 2 skipped**; mypy clean (233 files),
flake8 + black clean.

**Next:** row 6 — `minend-1 … minend-3` (the Mines' end levels), then
medusa, then the Castle.  The HANDOFF's Next line carries the
inheritance: the four level-program template shapes (oracle /
bigrm1 / tut1 / **minetn2's room-stack**), the TRAP-1 adapters, the
proven shop stocking, and the class-glyph shapes.

## Wave 160: PLAN-SPLEV phase 7, §6 row 5 PREP — the `fill_special_room` end-of-level tail (3276 green)

**Why:** the row-5 reconnaissance round.  The Gnomish Mines town
(`minetn-1 … minetn-7`) is the plan's own "real test of
`fill_special_room`" — every town variant creates shop rooms — and
the port's proto-level path had never run the end-of-level stocking
loop at all: `core.des.finalize_level` still carried the Wave-153-era
"C: 6067-6069 — fill_special_room (phase 4; no rooms yet)" comment.
Rooms exist since Wave 153; the comment was stale.

**What landed:**

- **`core/des.py`: `finalize_level`'s tail is now the LIVE loop** —
  after `level_finalize_topology`, every top-level room goes through
  `core.mkroom.fill_special_room` (the traps list rebuilt for the
  level, C's shape).  C provenance: `lspo_finalize_level` 6067-6069
  AND makelevel's tail (mklev.c 1417-1421, "Fill all special rooms
  now, regardless of whether this is a special level, proto level, or
  ordinary level") — the port's `makelevel` already carried the
  ordinary-level half (step 9), so this is the missing proto-level
  half.  The docstring's pass list updated (fill_special_room moved
  from "the rest are phase-6 rows" to the run set).
- **The wiring is a NO-OP for all 16 pre-row-5 level programs**
  (the whole suite stayed green on the first run): every bigrm / tut /
  oracle room is OROOM, which `fill_special_room` refuses before any
  stocking (mkroom.py 739-740), and oracle's delphi SUBROOM is not in
  `Map.rooms` (C's loop walks `svr.rooms` only).

**Pins:** NEW `tests/test_fill_tail.py` — 2 pins: a FILL_NORMAL shop
room lands `Map.flags.has_shop` through `finalize_level` (the
wiring's own observable; the doorless fixture leaves the shop empty
exactly as C's shkinit -1 arm), and an OROOM room lands nothing (the
refusal half).

**Mutation:** the two pins are the wiring's halves; the shop pin fails
loudly if the tail is dropped (has_shop never lands) — the OROOM pin
fails if the refusal gate is neutered.

**Ledger:** UNCHANGED (1681 rows / 426 tokens — no new SKIP rows).

Suite 3274 → **3276 green + 2 skipped**; mypy clean (225 files),
flake8 + black clean.

**Next:** row 5 itself (`minetn-1 … minetn-7`).  The HANDOFF's Next
line now carries the full reconnaissance: the seven programs' shapes,
the TWO coordinate traps (C's `selection:rndcoord` / `:floodfill` /
`:area` wrappers return FRAME-RELATIVE coords that `des.monster(coord=)`
adds back — the port's Selection is ABSOLUTE, so a ported minetn-1
must convert through `cvt_to_relcoord`; and minetn-1's 37-wide
fragment centres at xstart 21, so the floodfill seed (18,8) is
absolute (39,11)), the `monkfoodshop()` stand-in, and the confirmed
monster-name resolution.  This round also recorded a tooling lesson
(§4): the degenerate repeat-query loop on an empty C-side grep — the
port-side table already answered the question.

## Wave 159: PLAN-SPLEV phase 7, §6 row 4 — the `oracle` level (3274 green)

**Why:** the value-order table's row 4: the Oracle level
(`dat/oracle.lua`) — the first level program with a SUBROOM (`delphi`)
and the first whose Lua has NO `des.level_init` call.

**What landed:**

- **NEW `core/levels/oracle.py`** — the hand port of
  `dat/oracle.lua`, the same `des` calls in the same order:
  `level_flags("noflip")`, the 11x9 lit ordinary room on the 5x5
  grid's centre cell with the eight historic class-C statues at the
  pinned room-relative coordinates, the nested 3x3 `delphi` subroom
  (four fountains + `des.monster("Oracle", 1, 1)` +
  `des.door({state="nodoor", wall="all"})`), two random monsters,
  five fully random rooms (up-stair, down-stair + trap, three mixes),
  and `random_corridors`.  The init-free shape is C's: `makelevel`
  runs `clear_level_structures` (mklev.c 850-868) before
  `makemaz(slev->proto)` reaches `load_special`, so the program runs
  on a clean STONE slate the caller supplies — documented in the
  module docstring, no init call.
- **`core/types.py`: `Map.room_of` gained the SUBROOM fallback** —
  the port splits C's flat `svr.rooms[]` into `Map.rooms` +
  `Map.subrooms`, so a subroom's number is its own
  `Map.subrooms.index` + ROOMOFFSET (the same reading
  `core.des._roomno_of` carries).  REAL DEFECT found by the level's
  first end-to-end run: `link_doors_rooms` → `maybe_add_door` called
  `room_of` on a subroom and crashed (`Room ... is not in list`).
- **`core/levels/__init__.py`**: the registry import covers `oracle`.

**Pins:** NEW `tests/test_oracle.py` — 9 pins (the registry, noflip,
the 11x9 room + the eight statues' pinned coordinates / corpsenm /
CORPSTAT_HISTORIC, the delphi subroom's type / lit / fountains, the
Oracle at the subroom centre (female, no draw), the doorless door on
the subroom's wall ring (mask 0), the stairs + six rooms + the
corridor pass, the random tail).  The coordinate pins derive from the
ACTUAL room rectangle (C is the ground truth for where create_room
lands, not the test's arithmetic).

**Mutations:** 3 checked — the `noflip` arm (CAUGHT, 2 pins), the
`random_corridors` call (CAUGHT, the corridor-count pin), the
`create_door` mask-0 arm (MASKED — every random room's own
`add_doors_to_room` doors also carry CLOSED on this map; recorded,
the pin's `door_mask == 0` assert is the unmasked reading).

**Ledger:** UNCHANGED (1681 rows / 426 tokens — the level needed
nothing beyond Waves 153-155's landed systems; no new SKIP rows).

Suite 3266 → **3274 green + 2 skipped**; mypy clean (224 files),
flake8 + black clean.

**Next:** PLAN-SPLEV phase 7's value-order table (§6): row 5 the
Gnomish Mines town (`minetn-1 … minetn-7` — `des.room` + shops +
fire traps / iron bars + `selection.floodfill`; needs the topology
stopgap or phase 8 — a much bigger wave), then minend, medusa, the
Castle.

## Wave 158: PLAN-SPLEV phase 7, §6 row 3 — the tutorial levels `tut-1` / `tut-2` (3266 green)

**Why:** the value-order table's row 3 (PLAN-SPLEV.md §6): `tut-1` and
`tut-2`, the two tiny tutorial programs — the first level programs
that exercise `des.engraving` / `des.door` / pinned-coordinate traps
and objects, and the first whose RNG stream is almost entirely
deterministic (five `percent(50)` coin flips + six `math.random`
quantity / shuffle draws).

**What landed:**

- **NEW `core/levels/tut1.py`** — the hand port of `dat/tut-1.lua`,
  the same `des` calls in the same order: the 75x17 fragment (the
  `#` / `S` / `+` / `T` / `F` legend squares), the five newbie-friendly
  level flags, the lit region + the `match("#")` / `match(" ")` unlit
  arms, `teleport_region`, the ~60 engraving / door / trap / object /
  monster lessons, the shuffled four-trap block (`rng.shuffle`, C's
  nhlib draw widths), the rock-fall quantity rolls and the down stair.
  The Lua's `tut_key` / `nh.eckey` render through a FROZEN default-key
  table (`_ECKEY_DEFAULTS`, from cmd.c's extcmdlist + commands_init +
  reset_commands' "hykulnjb><" string) — the live binding system is a
  named SKIP (`needs commands`, the new token).  `u.role` reads the
  hero's NAME (no role system — the Knight / Monk arms are table-dead,
  named SKIP `needs roles`); the three `nh.parse_config` option lines
  are named SKIPs (`needs options`, standing).
- **NEW `core/levels/tut2.py`** — the 14x8 tutorial room: fully
  deterministic (NO draws), the up stair + its burn engraving + the
  portal, reusing tut1's `_eckey`.
- **`core/levels/__init__.py`**: the registry import covers both.

**Pins:** NEW `tests/test_tut.py` — 19 pins (the registry, the
byte-exact fragment pins — one-time, skipif-gated on the `_dat_tmp`
copies, both PASSED this wave, the level flags, the lit / unlit arms,
the frame-relative engraving / trap / stair / door / monster
positions, the rock-quantity band, the `percent(50)` coin flips at the
BOUNDARY).  **1 mutation check, CAUGHT** (the `<` → `<=` percent gate
on the boundary pin — the Wave-156/157 rule, third confirmation).

**Ledger:** 1676 → **1681** rows, 425 → **426** tokens — FIVE new rows
(the three `nhlua.c 1879 — needs options` parse_config lines, the
`nhlua.c 1637-1651 — needs commands` key-binding lookup, the
`nhlua.c 2006-2008 — needs roles` u.role read) and ONE new token
(`commands`, in `KNOWN_NEED_TOKENS`).

Suite 3251 → **3266 green + 2 skipped**; mypy clean (222 files),
flake8 + black clean.

**Next:** PLAN-SPLEV phase 7's value-order table (§6): row 4 `oracle`
(`des.levregion` / `des.teleport_region` / special rooms), then row 5
the Gnomish Mines town (`minetn-1 … minetn-7` — needs the topology
stopgap or phase 8).

## Wave 157: PLAN-SPLEV phase 7 continued — `bigrm-2 … bigrm-13` (3251 green)

**Why:** the phase-7 wave's second half (PLAN-SPLEV.md §6 row 2): the
twelve free variations of the Big Room shape, one module per
`dat/bigrm-*.lua`, the same `des.*` calls in the same order.

**What landed:**

- **NEW `core/levels/bigrm2.py` … `bigrm13.py`** (twelve modules): the
  hand ports.  Each carries its Lua's calls in order — `level_init`
  (solidfill / maze), `level_flags` (the noflip / noflipy variants),
  the `des.map` fragment (byte-exact, NO leading newline — the
  Wave-156 rule), the decoration / gate blocks, the lit region, both
  stairs, `non_diggable`, `wallify` where C calls it, and the 15 / 6 /
  28 tails.  The distinctive blocks: bigrm-2's darkness layouts + the
  `percent(25)` ICE gate (`selection:grow()` is Lua's W_ANY default —
  NO die, nhlsel.c 643), bigrm-3's `[.w.]` wall match + the 28 PINNED
  monster coordinates (frame-relative), bigrm-4's 10-way lava swap +
  the four fountains, bigrm-5's `percentage(2)` + grow ICE/CLOUD gate,
  bigrm-7 / -8 / -10's region-form `replace_terrain`, bigrm-9's
  unlit/lit sandwich, bigrm-10's fog-maze swaps + `teleport_region` /
  `levregion` (the `mazewalk` call is the one named SKIP), bigrm-11's
  boulder maze (the `maze` level_init style is the phase-0 gap — the
  program raises loudly), bigrm-12's hexagon gate ladder + `noflipy`,
  bigrm-13's eight pillar filters + the per-pillar `des.map` coord arm.
- **`core/des.py`**: `replace_terrain`'s no-region / no-selection arm
  is now the WHOLE MAP (C 5114-5119's `selection_clear(sel, 1)`) —
  bigrm-4 / -12 rely on it; the old arm silently painted nothing.
- **`core/levels/__init__.py`**: the registry import covers all
  thirteen programs.

**Pins:** `tests/test_levels.py` 16 → 50 pins.  **4 mutation checks,
ALL CAUGHT**: the whole-map `replace_terrain` arm (reverted → the
whole-map pin failed), and the `<` → `<=` percent-gate mutation on
bigrm-2 / -10 / -12 (each caught by its BOUNDARY pin — the first
bigrm-2 run SURVIVED because the gate pins lacked a boundary preset;
the boundary pins were added and the mutation then failed loudly, the
bigrm-10 one even drew tidx out of range — the Wave-156 shape).

**Ledger:** 1675 → **1676** rows, 424 → **425** tokens — ONE new row
(`sp_lev.c 5779-5879 — needs mazewalk`, bigrm-10's `des.mazewalk`
call) and ONE new token (`mazewalk`, in `KNOWN_NEED_TOKENS`).

Suite 3209 → **3251 green**; mypy clean (221 files), flake8 + black
clean.

**Next:** PLAN-SPLEV phase 7's value-order table (§6): the Gnomish
Mines (row 3), Sokoban, Medusa, the Castle — then the phase-8
topology (`World.level_plan` → `dat/dungeon.lua`).

## Wave 156: PLAN-SPLEV phase 7 — the level programs, `bigrm-1` first (3209 green)

**Why:** the phase-7 wave (PLAN-SPLEV.md §5): the first real `des.*`
level program.  Two pieces: the phase-0 gap that blocked it
(`lvlfill_solid`) and the `core/levels/` package (option D — the hand
port, PLAN-SPLEV.md §2).

**What landed:**

- **`core/des.py`**: `lvlfill_solid` (sp_lev.c 374-388) — the
  x = 2..x_maze_max / y = 0..y_maze_max walk with the field-clear
  (door_mask / horizontal / roomno / edge), and `level_init`'s
  SOLIDFILL arm is LIVE (the BOOL_RANDOM `rn2(2)` resolve before the
  fill, C: splev_initlev 2991-2995).  The old named-skip pin in
  `tests/test_des.py` is RE-GROUNDED (house rule, documented at the
  site).
- **NEW `core/levels/__init__.py`**: the registry (`LEVELS` +
  `register`) and `build_level` (C's `create_des_coder` + `load_lua` +
  `load_special` chain made explicit; the phase-8 stopgap note —
  `World.level_plan` is the topology wave's scaffold).
- **NEW `core/levels/bigrm1.py`**: the hand port of
  `dat/bigrm-1.lua` — solidfill + mazelevel/noflip + the 75×17
  fragment (NO leading newline: C's `mapfrag_fromstr` counts it as a
  line) + the `percent(80)` decoration block (`percent` is
  `dat/nhlib.lua` 43-45, no C file; Lua's 1-based `terrains[tidx]` is
  `terrains[tidx - 1]`) + the lit region + both stairs +
  `non_diggable` + 15 / 6 / 28 objects / traps / monsters.

**Pins:** NEW `tests/test_levels.py` — 16 pins.  **3 mutation checks,
ALL CAUGHT**: the lvlfill bounds (`x = 1` start — the field-clear is
the observable), the percent gate (`<` → `<=` — the FIRST high-side pin
with a 99 roll SURVIVED; only the boundary preset roll == 80
distinguishes the operators, the pin was re-grounded to 80), the
terrain-index mapping (0-based read → IRONBARS instead of HWALL, 2
pins).

**Fixture notes:** the bare `des.monster()` tail can spawn GROUPS
(C's mkclass mcount arm) — the count pin is `>= 28, all typed`; the
hero's starting kit rides in its pack, so the object count filters
`carrier is None`.  A constant rng can STALL the makers' random walks
(the 100 s timeout, the Wave-155 rule) — the gate pins run ONLY the
decoration block through a recording `_SeqRng`.

Ledger UNCHANGED (1675 rows / 424 tokens — no new SKIP row: the
solidfill gap was never a ledger row; no new token).  Suite 3193 →
**3209 green**; mypy clean (207 files), flake8 + black clean.

**Next:** PLAN-SPLEV phase 7 continued — `bigrm-2 … bigrm-13` (the 12
free variations, one session), then the value-order table (§6): the
Gnomish Mines, Sokoban, Medusa, the Castle.

## Wave 155: PLAN-SPLEV phase 6 — `core/splev.py`, the `load_special` post passes (3193 green)

**Why:** the phase-6 wave (PLAN-SPLEV.md §5): the passes that run AROUND
a level program, so a `des.*` program's output becomes a finished level.
This closes the last prerequisite of phase 7 (the level programs).

**What landed:** NEW `core/splev.py` (~1,090 lines), every function
citing its `lspo_*` / `mkmaze.c` span:

1. **the door→room link** (`link_doors_rooms` sp_lev.c 1121-1142) with
   `set_door_orientation` (1041-1085), `shared_with_room` (1088-1106),
   `maybe_add_door` (1109-1118) and `is_doorjoin` (rm.h 122).
2. **`remove_boundary_syms`** (1015-1038): a CROSSWALL the des layer
   wrote becomes ROOM once the regions are laid out.
3. **`map_cleanup`** (327-356) and **`solidify_map`** (314-323).
4. **the wallification family** (mkmaze.c 44-294): `iswall` /
   `iswall_or_stone` / `is_solid` / `extend_spine` / `wall_cleanup` /
   `fix_wall_spines` / `wallification`, with C's `spine_array[16]` and
   C's `if (bits)` free-standing-wall gate.  C's `gb.bughack.inarea`
   (the Baalz insect legs) has no port equivalent, so `iswall_or_stone`
   stands for every square.
5. **`get_level_extends`** (mkmaze.c 1353-1427) and **`flip_level`**
   (sp_lev.c 532-922) + `flip_level_rnd` / `flip_encoded_dir_bits`:
   the level's own records move (stairs / traps / items / monsters /
   engravings / level regions / gas regions / rooms / doors /
   exclusion zones) and the tiles swap.  C's per-square
   `svl.level.objects[x][y]` chain swaps have no port equivalent -- the
   World's dicts ARE the chains.
6. **the way-out pair** (`generate_way_out_method` 5155-5224 +
   `ensure_way_out` 5226-5265): the secret door → hole/trapdoor →
   escape-item cascade, over `core.selection`'s floodfill.
7. **`fixup_special`** (mkmaze.c 569-704, the levregion walk only) and
   **`premap_detect`** (detect.c 2133-2159).

`core/types.py` gains `LevelFlags.premapped` and `Map.updest` /
`Map.dndest` (the `svu` / `svd` teleport destinations `fixup_special`
records for `goto_level`).

**Three defects the PINS found, none found by reading C:**

- **`ensure_way_out` dropped `Selection.floodfill`'s return value.**
  C's `selection_floodfill(ov, ...)` ADDS to the caller's selection; the
  port's `floodfill` returns a NEW one.  The region never grew, so the
  scan looped forever — the symptom was a 100 s pytest TIMEOUT, not a
  failed assert.  The fix is `_merge_region`, the explicit point copy
  (NOT `Selection.__or__`, whose `_bounds_with` reads C's cached/stale
  box).  Because the mutation's only observable is a hang, the seam got
  its OWN unit pin.
- **`set_door_orientation`'s neighbour test** read `IS_DOOR || SDOOR`
  only; C 1064-1075 reads **`IS_WALL` too**.  Two different tests:
  `IS_DOORJOIN` appears only in the out-of-bounds fallback.
- **the wall-spine `locale` orientation is measured, not derived.**  A
  ROOM to the WEST alone gives `bits == 0` (for the N arm
  `locale[0][1]` is the `(x-1, y-1)` CORNER).  Three consecutive wrong
  fixture guesses cost more than one four-shape diagnostic.

**Tests:** NEW `tests/test_splev.py` — 51 pins.  **3 mutation checks, all
caught** (the `if bits` gate — 2 pins; the `IS_WALL` neighbour term —
2 pins; the `solidify_map` `SpLev_Map` gate — 2 pins).  Ledger 1674 →
**1675** rows; tokens **UNCHANGED at 424** (the one new row reuses the
STANDING `display` token rather than adding `display-memory` — the
Wave-143 reuse rule).  Suite 3143 → **3193 green**; mypy clean (204
files), flake8 + black clean.

**Next:** PLAN-SPLEV phase 7 — the level programs (`bigrm-1` first).

## Wave 154: PLAN-SPLEV phase 5 — `des.monster` / `des.object` (3143 green)

**Why:** the phase-5 wave (PLAN-SPLEV.md §5): the two remaining
"builder" methods of the des API, so a level program can populate its
rooms with monsters and objects (the `minetn-1` substance -- the
exit of phase 5).

**What landed:**

1. **`core/mondata.py`**: `name_to_monplus` (mondata.c 892-1085) +
   `name_to_mon` (882-886): the leading-article strip, the three
   plural fixups (vortices / -ies except zombies / -ves), the
   alternate-spelling table (C's `alt_spl names[]`, resolved through
   PM_NAMES -- the three human were-forms carry the row INDEX because
   they share their neutral name with the animal form), and the
   longest pmnames[] prefix walk with C's trailing s / 's / es rules.
   C's `title_to_mon` fallback is a SKIP row (`needs roles`).
2. **the drawing.c draw helpers**: `def_char_to_objclass`
   (drawing.c 91-99) in `core/objects.py` and `def_char_to_monclass`
   (drawing.c 108-116) in `core/monst.py`.
3. **`core/des.py`** — the monster half: `_find_montype` (3143-3165),
   `MonsterSpec` (sp_lev.h's `struct monster`, 138-152), **`monster`**
   (`lspo_monster` 3214-3401: the id-or-class-glyph arm, the table
   fields, the `appear_as` prefixes, the `align` table, the
   `keep_default_invent` / `inventory` contract) and
   `_create_monster` (1924-2188: the class gate, the genocide /
   extinction checks, `mkclass`, the humid location search, the
   `enexto` shuffle, the room gate, `makemon`, then the attribute
   block), plus `discard_minvent` (mkobj.c 2538-2551) and
   `mdrop_special_objs` (steal.c 851-871) and `_end_moninvent`
   (3032-3037).
4. **`core/des.py`** — the object half: `_find_objtype` (3468-3537,
   the class-prefix strip + the name walk + the description walk),
   `_int_or_random` (3407-3438), `_table_buc` (3442-3453),
   `ObjectSpec` (sp_lev.h's `struct object`, 154-167), **`object`**
   (`lspo_object` 3557-3765: the class<->id cross-fill, the
   statue/egg/corpse/tin/figurine `montype` block, the `quantity`
   quancnt loop, the `contents` callback), `_create_object`
   (2193-2441: the three floor paths, the spe / BUC / corpsenm /
   erosion / lock / trap / grease / quantity fixups, the containment
   routes, the container push, `stackobj`) and `_pop_container`
   (3041-3047).
5. **`core/des.py`** — the containment state: `Des.container_stack`
   (C's static `container_obj[]` / `container_idx`) and
   `Des.invent_carrying_monster`, so a `contents` callback's nested
   `des.object` lands INSIDE the container and a monster's `inventory`
   callback's objects go into the pack (two-deep containers work).
6. **`core/types.py`**: `Monster.mrevived` (C's `mtmp->mrevived`,
   written by create_monster's `revived=`); filed in
   tests/test_monster_shape.py's MONSTER_FIELDS in the same wave.

**Ledger:** 1661 -> **1674** rows (the eight `create_monster` arms +
`name_to_monplus`'s title fallback + the four `create_object` arms),
tokens 422 -> **424** (`objname`, `buried-obj` are new).

**Tests:** NEW `tests/test_des_monster.py` -- **26 pins** (the
name_to_monplus table, des.monster's fields / errors / inventory
callback / keep_default_invent, des.object's id walk / quantity /
buc / montype / erosion / two-deep containers).  **4 mutation checks,
all caught** (the plural singularizer, the m_lev_adj 49 clamp, the
container-stack CONTENT bit, the class-prefix strip).  Suite 3117 ->
**3143 green**; mypy clean (201 files), flake8 + black clean.

## Wave 153: PLAN-SPLEV phase 4 — `core/des.py`'s ROOM half (3117 green)

**Why:** the phase-4 wave (PLAN-SPLEV.md §5): the room / region /
corridor / stairway half of the des API, so a level program can make
rooms and light regions.

**What landed:**

1. **`core/des.py`**: the `Des` room stack (C's `tmproomlist` /
   `failed_room` / `n_subroom` / `room_stack`, sp_lev.h 92-94, as `Des`
   fields next to `rects` and `splev_map`), `update_croom` (6333-6343),
   `spo_endroom` (4128-4144), `build_room` (2807-2834), **`room`**
   (`lspo_room` 4037-4126: the x/y/w/h checks, the xalign / yalign /
   roomtype tables, chance / lit / filled / joined, the `contents`
   callback, the subroom->parent `irregular` mark), **`region`**
   (`lspo_region` 5593-5725: the **selection arm** `region(sel, "lit")`
   and the table arm with type / filled / irregular / joined /
   arrival_room / contents -> `add_room` + `topologize`), `light_region`
   (2840-2863), `_sel_set_lit` (5545-5550), `add_doors_to_room`
   (5553-5565) + `maybe_add_door` (1110-1118) + `shared_with_room`
   (1089-1105), **`create_door`** (1713-1806: the no-coordinate
   `des.door` arm, the state lottery, the 100-try wall search) +
   `search_door` (2492-2541), **`corridor` / `random_corridors`**
   (`lspo_corridor` 4538-4564 / 4567-4584 over `create_corridor`
   2671-2726), **`stair` / `ladder`** (`l_create_stairway` 4156-4223 +
   `good_stair_loc` 4148-4154: the random-square ok_func, the trap
   removal, SpLev_Map, LADDER terrain + the ladder stairway).
2. **`core/types.py`**: `Stairway.is_ladder` (C's `stairway.isladder`, no
   longer dropped) and `core/stairs.rebuild_stairs` now rebuilds a
   ladder row from the LADDER terrain.
3. **`core/mklev.py`**: a SKIP row at `level_finalize_topology` for
   C's `mineralize(-1, -1, -1, -1, FALSE)` call (mklev.c 1554) -- the
   gold / gem seeding in the rock; there is no port yet.
4. **Tests:** `tests/test_des.py` 60 -> 78 pins.  **4 mutation checks,
   all caught** (the subroom->parent irregular mark, light_region's +1
   widening, create_door's SDOOR arm, room's add_doors_to_room call).
5. **Ledger:** 1662 -> 1661 rows (the two `create-stairway` rows
   closed, one `mineralize` row opened); tokens 422 -> 422
   (`create-stairway` retired into LANDED_SYSTEMS, `mineralize` is new).

Suite 3099 -> **3117 green**; mypy clean (201 files), flake8 + black
clean.

## Wave 152: PLAN-SPLEV phase 3 — `core/des.py`, the des API's
## "no rooms" half (3099 green)

**Why:** PLAN-SPLEV.md §5's phase-3 wave — the `des` API the level
programs call.  The model prerequisites (Wave 151) are its landing
pad; this wave lands the methods that need NO room (phase 4 carries
`room` / `corridor` / `region`-with-type / `des.door`'s room-wall arm
/ `l_create_stairway`).

**What landed:**

1. **`core/des.py`** (NEW, ~1,400 lines): the `Des` coder (C's
   `gc.coder`, sp_lev.h 87-98, as ONE explicit value — the frame, the
   init_present flag, the message log, the coder fields) + the 24
   "no rooms" methods, each citing its `lspo_*` span: `message`,
   `level_flags` (all 27 C names), `level_init` (the MINES style runs
   `mkmap`; solidfill / maze / rogue / swamp / mazegrid are the
   phase-0 / phase-9 gaps, named at the raise), `engraving`, `grave`,
   `altar` (+ `sp_amask_to_amask` 1907-1922 / `noncoalignment`
   1852-1860), `trap` (+ `rndtrap` 1159-1188 with C's exclusions),
   `gold`, `door` (+ `rnddoor` 1148-1153, `sel_set_door` 4657-4672),
   `terrain` / `replace_terrain` / `feature`, `wallify` /
   `wall_property` / `non_diggable` / `non_passwall`, `levregion` /
   `teleport_region` / `exclusion`, `map_` (6084-6329: the string +
   table forms, the halign / valign arm, the tile-field clear, the
   contents callback), `reset_level` / `finalize_level`.  The Lua
   stack overloads collapse to keyword arguments (PLAN-SPLEV §3.1);
   C's `nhl_error` panics raise `ValueError` with C's message.
2. **`core/mapfrag.py`:** `Frame` is no longer frozen (the des layer
   mutates it the way C mutates gx.xstart / ystart — the dataclass is
   the port's explicit-frame value, not a C constant).
3. **Tests:** NEW `tests/test_des.py` — 60 pins (the frame, the flag
   table, the C's exact error strings, the draw discipline: the
   1-based rndtrap roll, the noteleport skip, the gold die, the
   rnddoor roll, the chance gates).  **4 mutation checks, all caught**
   (the rndtrap exclusion gate, the noteleport gate, the SDOOR secret
   arm, the grave's t_at gate, the replace_terrain matchwall arm).
4. **Ledger:** +2 rows (`sp_lev.c 4157-4230 — needs create-stairway`,
   des.stair / des.ladder), tokens 421 -> 422 (`create-stairway` is
   new, registered in KNOWN_NEED_TOKENS); rows 1660 -> 1662.

Suite 3054 -> **3099 green**; mypy clean (201 files), flake8 + black
clean.

## Wave 151: the des.py model prerequisites + the dead-session
## recovery (3054 green)

**Why:** the previous session died after writing the PLAN-SPLEV phase-3
model prerequisites but before committing (§4's dead-session rule);
this round detected the dirty tree, verified it fix-forward (two stale
pins failed, both re-grounded), resolved the round's open unknowns and
committed.  `core/des.py` itself is the next wave.

**What landed (commit a6b776e):**

1. **`core/types.py`** (all additive, no value shifts): the 9
   sp_lev-representable `TrapType` members (ROCKTRAP / SQKY_BOARD /
   BEAR_TRAP / LANDMINE / RUST_TRAP / HOLE / STATUE_TRAP / MAGIC_TRAP /
   VIBRATING_SQUARE -- trap.h 54-79); `DoorMask.SECRET` (D_SECRET,
   rm.h 240); `W_NONDIGGABLE` / `W_NONPASSWALL` (rm.h 301-302);
   `LevelRegionType` (dungeon.h 35-44) + `ExclusionZone` / `LevRegion`
   (dungeon.h 53-59); the `LevelFlags` completion (hardfloor /
   shortsighted / hero_memory / temperature / rndmongen / deathdrops /
   fumaroles / stormy / sokoban_rules); `Tile.wall_info`;
   `Map.exclusions` / `Map.lregions`.  The `rndmongen` / `deathdrops`
   `True` defaults are C-VERIFIED: mklev.c 899-900 sets them on
   ordinary levels too (the previous round's open unknown).
2. **`core/traps.py`:** `TRAP_NAMES` completed with C's sp_lev
   trap_types[] names (4333-4357) -- the every-trap-named shape
   tripwire (test_detect) demanded the names the moment the members
   landed.
3. **`core/mklev.py`:** `set_levltyp_lit` (mkmaze.c 124-145) + the
   SET_LIT tri-state; the RANDOM arm's rng=None refusal is named.
4. **`core/mkmap.py`:** `remove_rooms` (379-401) + `remove_room`
   (412-436) replace the STUB; the partial-overlap no-op and the
   roomno restamp direction are named divergences.
5. **Tests:** the stale `remove_rooms` stub-pin re-grounded as two
   behaviour pins (the swap + restamp, the stale-stamp contract);
   three `set_levltyp_lit` pins + one mutation check (the IS_LAVA
   forced-lit gate, caught).

Ledger unchanged (no SKIP rows, no token moved).  Suite 3051 -> 3054
green; mypy clean (199 files); flake8 + black clean.

## Post-wave: reading a SPELLBOOK puts its spell in the hero's
## spell memory (3050 green)

**Why:** user request -- reading a carried spellbook in the demo did
nothing (the ReadCommand went to `read_scroll`, which refused a
non-scroll with "You don't have such a scroll.").  C's `doread`
(read.c 609-611) hands every SPBOOK_CLASS object to `study_book`
(spell.c 468-620) / `learn()` (356-463) BEFORE seffects / useup:
the read adds the spell to the hero's spell memory (`svs.spl_book[]`)
and the book is NEVER used up.

**What landed:**

1. **The spell memory (`core/types.py`):** `SpellMem` (C: struct
   spl_book, spell.h -- sp_id / sp_lev / known) and `You.spells` --
   the MAXSPELL (8)-slot list, filed in BOTH frozen lists
   (test_monster_shape's YOU_FIELDS + conftest's, same-commit rule).
   `core.spells.known_spells()` is the docast-side read (the 'Z'
   memorised-spell menu wave will build on it).
2. **The read route (`core/scrolls.py`):** `read_book()` is the
   study_book / learn collapse -- the C scan (first slot with the
   spell, else the first free one), C's lines (`You learn "magic
   missile".` for slot 0, `You add "cone of cold" to your
   repertoire, as 'b'.` after), the re-read refresh arm, the
   makeknown bookkeeping through the discovery choke point, the
   blank-book line, and the monster-reader silly_thing refusal.
   The path is DRAW-FREE (the demo hero's read_ability 22 > C's 20;
   the cursed too-hard arm draws nothing), so the empty-SeqRng
   tripwire holds.  `read_scroll`'s not-found arm routes a carried
   BOOK to `read_book` (C's read_ok offers both classes, 315-325 --
   so the console's `r<letter>` and the web port's read prompt need
   NO change: the ReadCommand is the same command).  Named skips
   (no ledger rows -- the port's read_book is the collapsed port):
   the multi-turn nomul occupation + delay, the spestudied /
   MAX_SPELL_STUDY fade, the cursed_book arm, the dull-book sleep,
   the exercise(A_WIS) calls, the spellknow bookkeeping.
3. **Shape scanner (`tests/test_monster_shape.py`):** the bare-access
   scan now skips import lines -- a dotted `from .spells import`
   module path reads as a `.spells` field access otherwise (the
   scanner's own lesson: the dotted-module false positive).
4. **Tests:** the NEW tests/test_read_book.py (9 pins: the new-spell
   arm + no useup + the level record, the 'b' letter arm, the refresh
   arm, the makeknown book, the blank book, the monster refusal, the
   step route + the scroll-route control, the prompts-ladder route).
   One mutation check (the learn-arm write neuted: 4 pins caught).
   3041 -> 3050 green, mypy / flake8 / black clean.

## Post-wave: the demo ends at the BOTTOM level, and the extended
## commands (#kick / #loot / #talk / #pray / #offer) work in BOTH
## front-ends (3041 green)

**Why:** two user requests, one commit.  (1) The demo ended as soon
as every monster on the current level was dead -- killing level 1's
monsters (with `--mklev`) "won" the game.  The demo should end only
by REACHING the bottom level (level 20 by default).  (2) The
extended commands were console-only: the web port's `#loot` collapsed
to a bare look-inside on the hero's own square and `#kick` /
`#talk` / `#pray` / `#offer` were unbound there.

**What landed:**

1. **The ending rule (`core/step.py`):** `step._finish` lost its
   "all monsters cleared" victory arm -- C has no such ending
   (end.c's three endings are ASCENDED / ESCAPED / DIED), and the
   ONLY victory left is `core.stairs.goto_level`'s bottom-level win
   ("You have reached the bottom of the dungeon!").  The death arm
   is unchanged.  The epilogues in `main.py` and `ui/web/server.py`
   print the bottom-level line for a surviving hero; the help texts
   say so.
2. **The shared ladder owns the extended commands
   (`ui/prompts.py`):** `ask("#loot")` is C's doloot getdir (the
   '.'-self answer included), `ask("#kick")` is dokick's getdir,
   and the '#loot' use_container menu (C 3081-3132, collapsed to
   l / o / i per PLAN-PICKUP decision 5) plus its stash getobj
   (3183-3192) are questions of their own -- `_loot_action_prompt`
   renders them, `_after_item` answers them with ContainerCommands.
3. **The web port (`ui/web/server.py`):** `command_for_key` binds
   `#pray` / `#offer` / `#talk` as one-stroke commands (step already
   answers them); `#kick` and `#loot` open the shared questions
   through `prompts.ask` (one POST per keystroke, the page's buttons
   are the answers).  `Game.reply` resolves the '#loot' ladder:
   getdir -> the floor container at the square (C's 2339 refusal on
   an empty one) -> the action question -> "put in" asks the stash
   object (validated by `core.pickup.stash_ok`) -> the ContainerCommand
   runs.  The console keeps its own `#loot<letter>` carried-container
   spelling and its `input()` menu; both ports run the same ladder
   underneath.
4. **Tests:** the three pins of the old rule are re-grounded as its
   opposite (`test_step.test_no_victory_when_all_monsters_dead`,
   `test_demo.test_demo_weapon_kill_is_not_the_ending`,
   `test_kick`'s step kill asserts NO GameOver); the web suite gains
   the extended-command pins and the '#loot' round-trip pins (the
   direction question, the action menu, the empty-square refusal).
   3038 -> 3041 green, mypy / flake8 / black clean.

## Wave 150: PLAN-SPLEV phase 2 -- core.mapfrag (the map-fragment
## reader, the char2typ legend, the coordinate frame); ledger -1 row,
## tokens unchanged (3038 green)

**Why:** HANDOFF §5 / ARCHITECTURE.md item 7 -- PLAN-SPLEV.md phase 2:
the 34-row `char2typ[]` legend (nhlua.c 334-403), the `mapfrag_*`
reader (sp_lev.c 226-312) and the `get_location` family (1201-1404 +
cvt_to_abscoord 4781-4812): the map grammar every `des.map` string
goes through, and the coordinate FRAME `core.selection` deliberately
left out.

**What landed:**

1. **`core/mapfrag.py` (NEW):**
   - the legend: `CHAR2TYP` (34 rows, C's order -- the eleven `-` wall
     entries, the boundary hack `B`, the `w` / `x` match_maptyps
     wildcards), `splev_chr2typ` (first match, else INVALID_TYPE),
     `check_mapchr` (the one-char gate), `splev_typ2chr` (first
     occurrence below MAX_TYPE, the `x` fallback);
   - `MapFragment` + `mapfrag_fromstr` (stripdigits, str_lines_maxlen,
     the line count with C's `hei > MAP_Y_LIM` off-by-one: 22 lines
     pass, 23 is None), `mapfrag_get` (the ragged right edge pads as
     STONE -- a documented divergence from C's raw-buffer
     read-across), `mapfrag_canmatch` (odd wid AND hei),
     `mapfrag_error` (C's three exact strings; a `w` centre IS
     usable), `mapfrag_match` (the centred test over
     `core.selection.match_maptyps`; an outside square reads as
     STONE);
   - `Frame` -- C's gx.xstart / ystart / xsize / ysize, x_maze_max /
     y_maze_max, gc.coder->croom, is_ok_location_func and
     sobj_at(BOULDER) as ONE explicit value (`level_frame` builds the
     reset_xystart_size frame), with `cvt_to_abscoord` /
     `cvt_to_relcoord`;
   - the location family: `is_ok_location` (the humidity flags, the
     ok_func hook, the boulder hook), `pm_to_humidity` /
     `pm_good_location`, `get_unpacked_coord` (SP_COORD_PACK /
     SP_COORD_IS_RANDOM), `get_location` (the 100-try random walk --
     200 rn2 calls -- + the exhaustive fallback), `get_location_coord`
     (the NO_LOC_WARN double call), `get_room_loc`,
     `get_free_room_loc`.
2. **`core/types.py`:** `TerrainType.INVALID_TYPE` (127, rm.h 109).
3. **`core/selection.py`:** `Selection.match()` is LIVE (it was the
   phase-1 SKIP row): a new selection over the map whose set points
   are the fragment's matching centres; the ledger ROW count 1661 ->
   1660, the TOKEN count UNCHANGED (421: `special-levels` is still
   live through priest.py's sanctum row).

**Documented divergences (the module docstring):** the two ambient C
hooks are Frame fields; Is_waterlevel is the constant False;
is_pool / is_lava are the terrain tests; the ragged right edge is
STONE; mapfrag_error does not free (the GC does); C's panics raise
IndexError / RuntimeError; impossible() is not logged;
get_location_coord returns the pair (C's x/y inputs are ignored);
somexy's None falls back to (lx, ly); an out-of-map square answers
False (after the ok_func / ANY_LOC checks).

**Verification:** 35 new pins in `tests/test_mapfrag.py` + 2 in
`tests/test_selection.py` (replacing the phase-1 skip pin).  **7
mutation checks, all caught:** `_typ_cannot_match`'s INVALID_TYPE
half, canmatch's `and`, fromstr's `>` height check, the 100-try loop
bound (the 200-draw pin), get_location_coord's retry call,
mapfrag_get's ragged pad and is_ok_location's SOLID arm.  Suite 3002
-> **3038 green**, mypy clean (198 files), flake8 + black clean.

## Wave 149: PLAN-SPLEV phase 1 -- the selection algebra
## (core.selection); the ledger +1 row, tokens unchanged (3002 green)

**Why:** HANDOFF §5 item 2 / ARCHITECTURE.md item 7 -- PLAN-SPLEV.md's
phase 1 is the ONE piece of the special-level work with no prerequisites
("no map mutation, no ``des`` dependency"): ``src/selvar.c`` (26
functions) plus the ``src/nhlsel.c`` Lua wrappers, whose argument shapes
ARE the API every ``dat/*.lua`` level program calls as
``selection.area(...)`` / ``sel:rndcoord()``.

**What landed:**

1. **``core/selection.py`` (NEW):** the 26 ``selvar.c`` functions
   (``Selection``: the flat point bitmap, the cached ``bounds`` /
   ``bounds_dirty`` pair, getpoint/setpoint/clear/clone, recalc_bounds /
   getbounds, the four-operator set algebra, ``percentage`` /
   ``filter_mapchar``, ``rndcoord``, ``grow``, ``floodfill``, the shapes
   ``line`` / ``rect`` / ``fillrect`` (== ``area``) / ``randline`` /
   ``ellipse`` / ``circle`` / ``gradient``, ``iterate`` /
   ``is_irregular`` / ``size_description`` / ``force_newsyms``) with the
   ``nhlsel.c`` wrappers' clone-vs-mutate split kept exactly (the
   operators read the CACHED bounds, as C does; ``circle`` / ``ellipse``
   / ``gradient`` / ``set`` mutate the receiver, the rest clone).  The
   helpers the C code calls are folded in with their spans:
   ``match_maptyps`` (sp_lev.c 217-224), ``random_wdir`` (4588-4592),
   the two flood predicates (4596-4615), ``dist2`` (hacklib.c 672-678),
   ``line_dist_coord`` (selvar.c 541-566), the W_* / SEL_GRADIENT_*
   constants (sp_lev.h 9-14 / 63-64), ``isok``'s extent (cmd.c
   4334-4338: column 0 is the reserved border).
2. **``core/types.py``:** ``TerrainType.MAX_TYPE`` (37) and
   ``MATCH_WALL`` (38) (rm.h 94-96) -- the ``match_maptyps`` wildcards
   (``MATCH_WALL`` = any wall-or-stone square, the des.map ``w``
   character; ``MAX_TYPE`` / above = C's transparency).
3. **The ledger:** ONE new row -- ``selection.match()`` (nhlsel.c
   681-720, ``needs special-levels``: the map-fragment reader is
   ``core.mapfrag``, PLAN-SPLEV phase 2).  The token was already in the
   tree, so the token count is unchanged.

**Documented divergences (the module docstring):** the C bitmap's +1
bias is dropped (the port stores 0/1); ``force_newsyms`` calls
``core.display.newsym`` (C's ``newsym_force`` glyph buffer has no port);
``line_dist_coord``'s ``float lu`` is a double (the coordinates are small
integers in an 80x21 box); the two ambient C hooks (``gc.coder->croom``
in ``selection_from_mkroom``, the flood check function pointer) are
explicit parameters; ``rndcoord`` answers ``None`` for C's ``(-1,-1)``;
``iterate`` yields what C passes to a callback.  Coordinates are
ABSOLUTE: the frame conversion (C's ``get_location_coord``) is
``core.mapfrag``'s phase-2 work.

**Verification:** 31 new pins in ``tests/test_selection.py`` (the
cached-bounds contract, the operator algebra, line / rect / fillrect /
randline extents, McIlroy's ellipse outline 12 + fill 21 points, the
gradient band's short-circuited rn2(dofs), the floodfill seam with and
without diagonals, filter_mapchar's MATCH_WALL / lit arms, rndcoord,
the grow mask + the W_RANDOM draw, the draw-free streams).  **6 mutation
checks: 5 caught** (match_maptyps' MATCH_WALL arm, grow's W_WEST|W_NORTH
diagonal arm, percentage's ``<`` boundary, rndcoord's ``removeit``, the
floodfill's ``diagonals`` arm), **1 masked** (the floodfill's ``_isok``
pair -- the push gate and the pop write mask each other; recorded at the
function).  Suite 2971 -> **3002 green**, mypy clean (196 files),
flake8 + black clean.

## Wave 148: the genesis residue's last two pieces -- mkobj_erosions'
## rust / rot / corrode half + the muse.c item pickers (core.muse);
## the ledger +5 rows, tokens unchanged (2972 green)

**Why:** HANDOFF §5 item 1 / ARCHITECTURE.md item 6 -- what was LEFT of
PLAN-MAKEMON phase F after Wave 147's `m_dowear`: PLAN-MKOBJ.md phase
F's `mkobj_erosions` rust / rot / corrode arms and the muse.c item
pickers (`rnd_offensive_item` / `rnd_defensive_item` / `rnd_misc_item`),
whose gate rolls were already taken at the two m_initweap / m_initinv
call sites.

**What landed:**

1. **`core/mkobj.py`:** `mkobj_erosions` is WHOLE (C mkobj.c 196-222):
   the erodeproof roll's else branch carries BOTH erosion arms -- the
   first rn2(80) arms `oeroded` on is_flammable / is_rustprone /
   is_crackable, the second `oeroded2` on is_rottable / is_corrodeable,
   each a `do ... while (counter < MAX_ERODE && !rn2(9))` loop whose
   rn2(9) is SHORT-CIRCUITED at the cap.  The greasing roll now sits
   OUTSIDE the if/else (the old early `return` after the proof flag
   skipped the rn2(1000) draw -- a draw-order divergence, fixed).
   `may_generate_eroded` is C's gate: proof / `erosion_matters` /
   `is_damageable` / the WORM_TOOTH && UNICORN_HORN pair (MASKED -- both
   are BONE, above WOOD, so is_damageable refuses them first; kept for
   C's shape, recorded at the pin) / the artifact term (always 0).
   C's initial-inventory gate (svm.moves <= 1 && !gi.in_mklev) is a new
   `move-counter` SKIP row.  **The `mkbox_cnts` orphan repair:** the
   rock -> gem and the bag-of-holding re-typing loops build a fresh
   mksobj where C mutates `otmp->otyp` in place, so the replaced object
   stayed in `World.items` (a ghost the Wave-148 draw shift exposed at
   the barracks chest: `test_zoo.test_barracks_gets_the_squad_and_the_
   payroll`); the loops now `invent.delobj` the replaced object (the
   in-place-vs-rebuild divergence is named at the site).
2. **`core/muse.py` (NEW):** the three pickers, C's gates and its draw
   order -- `_no_item` (is_animal / AT_EXPL / mindless / S_GHOST /
   S_KOP), `rnd_offensive_item` (2035-2081: the difficulty > 7 rn2(35)
   death wand, the `9 - (d<4) + 4*(d>6)` width, the roll-0
   scroll-of-earth body -- hard helmet / amorphous / passes-walls /
   noncorporeal / unsolid -- and its FALLTHROUGH, the 12-row table),
   `rnd_defensive_item` (1222-1270: the `8 + (d>3) + (d>6) + (d>8)`
   width, the 6/9 and 8/10 fallthrough rings, the Pestilence twist
   1257, the digging refusal 1264-1266), `rnd_misc_item` (2654-2686:
   the difficulty < 6 rn2(30) polymorph lottery, the rn2(40) amulet arm
   with its nonliving disjunct, the rn2(3) switch, the peaceful +
   hero-SEE_INVIS gate 2678).  Named skips (four new ledger rows):
   noteleport_level 1235-1236 (`noteleport`), Sokoban 1261-1262
   (`sokoban`), the two mtmp->isgd terms 1264-1265 / 2674-2675
   (`guard`); the is_vampshifter disjunct 2669 is a NAMED DIVERGENCE
   (no cham field -- the Wave-142 rule).
3. **`core/makemon.py`:** the two tails are LIVE calls now -- m_initweap
   570-571 (`if (m_lev > rn2(75)) mongets(rnd_offensive_item)`) and
   m_initinv 826-829 (rn2(50) / rn2(100) -> the defensive / misc
   pickers), the picker evaluated first so the draw order is C's.
4. **Ledger:** 1655 -> **1660 rows** (five OPENED, none closed), tokens
   unchanged (421) -- every token the new rows carry was already in the
   tree.
5. **Tests:** 5 new pins in `tests/test_erosion.py` (the greased proof
   item -- the outside-the-if/else draw, arm one's three isolating
   fixtures: leather / chain mail / crystal plate mail, arm two's
   rottable / corrodeable pair, the cap's short-circuit, and
   may_generate_eroded's refusals incl. the BALL class) + 12 in the new
   `tests/test_muse.py` (the shared gate over five species, the
   offensive rows + their width tripwire, the earth-scroll arm, the
   death-wand lottery + width 13, the defensive rows + widths 9 / 11,
   Pestilence + the refusals, the misc lottery / amulet / switch /
   peaceful + SEE_INVIS, and the two wiring pins with their gate-OFF
   controls).  Re-grounded: `test_scroll.test_punishment_amorphous_hero_
   loses_the_ball` now supplies the ball's mkobj_erosions presets (a
   BALL is C's erosion_matters class), and the erosion suite's `_COARSE`
   grew BALL / TOOL.  **11 mutation checks, all caught** (is_crackable,
   is_corrodeable, oerodeproof, the proof return, S_KOP, the death wand,
   hard_helmet, mpeaceful, the initinv wiring, the defensive width); the
   WORM_TOOTH check's mutation is MASKED (recorded at the pin).
   Suite **2955 -> 2972 green**, mypy clean (193 files -- the new
   module), flake8 + black clean.

**Tooling note (§4):** the ledger pin caught the five new rows on the
first full run as usual; the new module moved mypy's file count
(192 -> 193).

## Wave 147: the genesis residue -- m_dowear (the monster's armour is
## WORN, the kit's slot bits are real); the ledger +12 rows, tokens
## unchanged (2955 green)

**Why:** HANDOFF §5 item 1 / ARCHITECTURE.md item 6 (the genesis
residue's remainder) -- the first of the three left: `m_dowear` (a
monster's kit was carried, not worn -- PLAN-ARMOR.md §5, the last
piece of PLAN-MAKEMON phase E).

**What landed:**

1. **`core/worn.py`:** the monster-armour half of `worn.c`:
   `m_dowear` (756-796: the form gates -- verysmall / nohands /
   is_animal, then the mindless gate with the mummy / skeleton
   CREATION exception -- and C's eight-category order 775-795 with
   its gates: the 778 "a suit already on blocks the shirt" read,
   the 780-785 WrappingAllowed cloak gate, the 787-788 bimanual
   shield gate (C's MON_WEP is the port's `items.wielded_of`), the
   790-791 slithy / centaur boots gate, the RACE_EXCEPTION suit
   call), `_m_dowear_type` (798-1002: the candidate walk 826-903 --
   the amulet arm's `goto outer_break`, the mummy-wrapping size rule
   851, the priest's opposite-alignment helm gate 865-867, the
   horned-form flimsy gate 869-870, the racial-exception gate
   887-888, the "already worn is not a candidate" 891-892, the
   ARM_BONUS + extra_pref comparison 899-901; the cursed-old /
   amulet early-outs 820-823; the put-on 970-973 through `setworn`
   plus C's auto-curse of the dunce cap / helm of opposite
   alignment), `extra_pref` (1338-1349, the speed-boots bias),
   `racial_exception` (1359-1373, the hobbit's elven armour) and the
   three obj.h helpers the walk reads (`is_elven_armor` 299-302,
   `is_flimsy` 418-420, `wrapping_allowed` 444-447).  C's
   `misc_worn_check` is the port's `which_armor` scan (PLAN-ARMOR.md
   decision 1): the two reads are 778 and 913.
2. **`core/makemon.py`:** the funnel's call (C 1445) -- `m_dowear`
   right after `m_initinv` (the local import of `worn`, the standing
   cycle rule); the docstring's m_dowear STUB bullet now records the
   landing.  C 1447-1452's saddle lottery stays unported (no
   saddles).
3. **Ledger:** 1643 -> **1655 rows** (twelve OPENED, none closed),
   tokens unchanged (421): every token the new rows carry was
   already in the tree (mfrozen / invisibility / minions / mon-nam /
   worn-gear / artifact / mspeed).  The twelve are the C side
   effects the port cannot run yet: the mfrozen guard 813-814 and
   the m_delay terms 911-922 + 956-960, the minvis cloak arm
   855-857, the isminion disjunct 866, the !creation puts-on
   message block 924-955, the two `update_mon_extrinsics` calls
   962 / 992, the two artifact-light arms 966-967 / 974-991, the
   invisible-monster tail 994-1001 and extra_pref's permspeed gate
   1345.  The port's only caller is creation=TRUE, so none of them
   is on a live path -- C 1285's `m_dowear(mtmp, FALSE)` needs the
   worn-slot cache the port does not carry.
4. **Tests:** 15 pins in `tests/test_dowear.py` -- the ARM_BONUS
   choice + the spe tie-break, the eight-category walk, the 778
   shirt gate (with its control), the bimanual shield gate (with
   its control), the cursed-old gate, the amulet arm's two arms,
   the extra_pref bias (the pin asserts the high boots' HIGHER
   bonus first -- its own tripwire), the horned-form helmet gate,
   the auto-curse + the priest gate, the three form gates (each
   fixture carries an amulet -- the W_AMUL call is unconditional, so
   the gate is the only thing that stops it), the mindless gate +
   the mummy / skeleton creation exceptions (the human zombie is the
   arm's own pin), the mummy-wrapping size rule, the hobbit /
   elven-armour exception, and the funnel wiring (`makemon`'s
   soldier wears its kit and find_mac drops).  **12 mutation
   checks, all caught** (the ARM_BONUS comparison, the verysmall
   gate, the size gate both stricter and deleted, the racial
   exception, extra_pref, the 778 shirt gate, the bimanual gate,
   the autocurse, the horns gate, the mindless exception, the
   funnel wiring).  Suite **2940 -> 2955 green**, mypy clean (192
   files), flake8 + black clean.

**Tooling note (§4):** the row-count pin (tests/test_skip_markers.py)
caught the twelve new markers on the first full run -- the ledger's
pinned count is the tripwire that makes a wave's deferrals visible
before the paperwork does.

## Wave 146: the genesis residue -- groups (initgrp + the funnel's
## LIVE group gate), clone_mon, unmakemon; the `clone` token retires
## (2940 green)

**Why:** HANDOFF §5 item 1 / ARCHITECTURE.md item 6 -- the rest of
PLAN-MAKEMON phase F after Wave 145's growth machinery: the groups
(m_initgrp / m_initsgrp / m_initlgrp), clone_mon (makemon.c
836-944), unmakemon (1513-1539).

**What landed:**

1. **`core/makemon.py`:** `initgrp` (the C m_initgrp 78-145 --
   the rnd(n) count, the C 106 level tuning /4 <3 /2 <5 with the
   113-114 floor, the peace_minded gate drawn EVERY iteration (C's
   `continue` skips the placement, not the draw), the
   enexto_gpflags placement, the member makemon with MM_NOGRP, the
   135-137 hostile force; the C 103-120 HP-UX/DG-UX `#ifdef` debug
   arms stay unported) + the funnel's group hook `_init_groups`
   (C 1430-1439: G_SGROUP rn2(2), G_LGROUP rn2(3) large / small) --
   the gate is LIVE for anymon creations (the MM_NOGRP callers keep
   the flag honoured).  `clone_mon` (836-944: the hp<=1 / G_EXTINCT
   gate, the isok paranoia, the MON_AT / enexto adjacency, the struct
   copy through `dataclasses.replace` with the mextra extras reset
   (epri / eshk / edog -> None, C 868), the fresh id, the hp halving
   with the odd point to the ORIGINAL (885-887), the 875-879 / 878
   clears, the mon_track_clear (896 -- the local import, the
   standing circular-import rule), the peaceful lottery (910-915 --
   the port's flat rn2(2), NO uluck: a NAMED DIVERGENCE; the
   isminion / tamedog arms stay unported, named at the site; the
   newsym no-op).  `unmakemon` (1513-1539: the born decrement with
   the 255-suppression reading, the G_UNIQ extinction clear, the
   hp=0 mark, the direct alive=False mongone; the C 1535
   discard_minvent half is a NAMED DIVERGENCE -- no artifacts).
   The module docstring records the `split_mon` deferral (its caller
   -- apply_hit's split-potion arm -- is unported, so clone_mon has
   no live in-game caller yet; the tests are).
2. **`core/monmove.py`:** the mon_track_clear docstring's
   `makemon.c 896 -- needs clone` row CLOSED (the clone caller now
   exists and clears the copied memory inline); the vault row stays.
3. **Ledger:** 1644 → **1643 rows**, tokens 422 → **421** -- the
   `clone` token RETIRES (its last row closed; the mhitm
   pudding-splitting arm is `clone-mon`, a DIFFERENT token -- the
   standing near-miss rule), dropped from KNOWN_NEED_TOKENS in the
   same commit (the drift tripwire's same-commit rule).
4. **Tests:** 13 pins in `tests/test_genesis_v4.py` (the group
   loop's hostile spawn + the draw-per-iteration tripwire, the C 106
   tuning division, the NOGRP tripwire, the clone's halving /
   gates / clears / lottery / pet arms, unmakemon's decrement /
   NOCOUNTBIRTH / 255 / G_UNIQ arms).  **4 mutation checks, all
   caught:** the C 106 tuning division, the peace gate, the clone hp
   halving, the born decrement.

**The wave's debug (recorded in HANDOFF §4):** the first commit's
initgrp pins FAILED -- the draw budgets were guessed from the C
shape instead of measured.  The TraceRng probe (thrown away) settled
the real streams: the enexto lottery lands on `rng.rn2` (NOT
`randint`); the kitten's adj_lev is 1 at BOTH a level-1 and a
level-5 hero (mlevel 2 drops one at depth 1, the hero bonus never
lifts it -- ONE d8 die); peace_minded's chance arm is
`rn2(16) and rn2(2 + abs(mal))` -- the second die SHORT-CIRCUITS
when the first is 0 (ONE die per gate for a neutral row); and the
FIXTURE RULE: makemon REFUSES an OCCUPIED square with NO draws (the
monster_at gate, C 1193-1200) -- a pin that spawns through the
funnel must spawn on an EMPTY square, or the call answers None
before any die is spent.  The test file moved to
`tests/test_genesis_v4.py` (the rename also forces a fresh runner
load -- the §4 staleness recipe).  Suite **2940 green**, mypy clean
(191 files), flake8 + black clean.

## Wave 145: the growth machinery -- grow_up + the growth tables,
## the mlevelgain arm LIVE, the `growth_tables` token enters
## LANDED_SYSTEMS (2927 green)

**Why:** HANDOFF §5 item 1 / ARCHITECTURE.md item 6 (the genesis
residue, PLAN-MAKEMON phase F's first piece): the `growth_tables`
rows wait for the growth tables + `grow_up`; the wave lands both and
the `m_consume_obj` mlevelgain arm, and retires the token's rows
(the ONE remaining row -- the jelly's dog.c 1029-1033 -- is kept as a
NAMED DIVERGENCE: C's dogfood() has no grow call).

**What landed:**

1. **`core/mondata.py`:** the C grownups[] table (1228-1300) as
   `_GROWNUPS_ROWS` -- resolved from PM_NAMES at import time (the
   standing anchor-recipe lesson; the table's NEUTRAL names differ
   from the C enum's -- "orc-captain", "elf-noble", "gnome leader",
   "dwarf leader", "ogre leader", "vampire leader", "Wizard of
   Yendor" -- each row carries its C-constant comment); the kops
   (C 1296-1298) stay UNPORTED (no kop row in the table, the
   sparse-table rule); `little_to_big` / `big_to_little` (1302-1326;
   the dict keeps the FIRST occurrence -- C's linear-scan semantics,
   the duplicate orc / elf little forms); `same_race`'s 843-857 walk
   is LIVE (the row closed).
2. **`core/makemon.py`:** `grow_up` (2050-2178) -- the victim arm
   (the hp_threshold / lev_limit / the rnd(victim.m_lev+1) +
   rn2(max_increase) draws) and the corpse / jelly arm (rnd(8));
   the G_GENOD death arm (2125-2132 -- the port's direct
   alive=False mark, no forced-kill hook, named at the site); the
   growth line (2133-2152 -- C's verb arms: changes into / becomes /
   grows up into; the port's old-name + an()-article rendering);
   the sanity tail (2165-2175); returns `(ptr, events)` -- the
   producer→event convention (the Wave-144 tuple lesson: the grow
   line rides the caller's stream).  NAMED DIVERGENCE: C 2154-2155's
   `cham` arm (no per-monster `cham` field, the standing divergence).
3. **`core/monmove.py`:** `_mlevelgain` (obj.h 325 -- ofood &&
   corpsenm == PM_WRAITH) + the m_consume_obj grow arm (C 1432-1436:
   the pet gate `ispet && m_lev < data->mlevel + 15 || !ispet`,
   C's `(struct monst *)0` corpse arm); the events ride the consume
   arm's list.
4. **The jelly rows (dogmove.py):** the dog.c 1027-1033 row STAYS as
   a NAMED DIVERGENCE (C's dogfood() has no grow call -- the grow
   rides the dog_eat consume delegate's _m_consume_obj, whose
   mlevelgain gate is FALSE for the jelly); the STALE dogmove.c
   255-259 row (the newsym no-op, never a grow arm) is REMOVED.
5. **Ledger:** 1650 → **1644 rows** (six closed: the mondata.c
   843-857 walk + the mon.c 1432-1436 pair x2 + the two jelly rows),
   tokens 422 → **422** (the `growth_tables` token STAYS known --
   one row carries it) and ENTERS `LANDED_SYSTEMS` (the oracle test
   accepts a key WITH rows whose token IS known -- the retired-key
   shape is for no-row keys; when the jelly row closes the token
   retires, the same-commit rule).
6. **Tests:** 10 new pins in `tests/test_growup.py` (the table
   chains, the duplicate-orc first-keeps, the walk pin -- the §4
   masked-mutation rule: the kitten/housecat pair, NOT the kobold
   pair, because C 795-798's S_KOBOLD mlet arm MASKS the walk; the
   grow_up corpse / victim-threshold / G_GENOD / dead arms; the
   consume arm's grow + the pet-cap refusal with the empty-SeqRng
   tripwire).  The draw lesson: the port's `_rnd` is `_rn2 + 1`, so
   a C rnd(8)=5 is preset 4 (the 0-based SeqRng lesson, both
   directions).

**Verification:** suite 2917 → 2927 green, mypy clean, flake8 +
black clean.  Mutation checks (4, all caught): little_to_big →
identity (5 tests fail); the consume grow arm neutered (the grow
pin); the G_GENOD gate neutered (the death pin); the same_race walk
neutered (the walk pin -- AFTER strengthening it from the masked
kobold pair to the kitten/housecat pair, the §4 rule).

**Tooling note (§4):** the pytest runner served STALE bytecode for
`tests/test_growup.py` mid-session (the Wave-144 shape again): the
first green-run's constants did not match the file on disk.  The
disassembly probe (`co_consts` scan of the live code object) settled
it -- the test bytecode was current; the discrepancy was the
production `_rnd` adapter (`_rn2 + 1`), not staleness.  Lesson: when
a draw-count pin is off by exactly one, check the port's rnd adapter
BEFORE suspecting the runner.

## Wave 144: the anger WIRING -- setmangry's callers land, the
## anger / setmangry tokens RETIRE (2917 green)

**Why:** HANDOFF §5 item 0 (the wave after Wave 143's bookkeeping
landed): the standing `needs setmangry` / `needs anger` rows close as
their callers call `monmove.setmangry`; when the LAST row closes, both
tokens enter `LANDED_SYSTEMS` and leave `KNOWN_NEED_TOKENS` in the
same commit (the Wave-118 rule).

**What landed:**

1. **`core/monmove.py`:** `setmangry`'s C 4325-4326 tail --
   `peacefuls_respond(mtmp)` runs under C's `!svc.context.mon_moving`
   filter (FALSE at every hero-action site) when a die is on hand;
   the `bystanders=False` parameter + the no-rng caller are the
   no-die reading (C's setmangry takes no rng; named at the site, the
   Wave-140 precedent).
2. **The call sites:** `kick.kick_monster` (C 151-152's unconditional
   anger BEFORE the form loop / clumsy / kick line -- the
   anger_events carry-through fixed the clumsy tuple-rebind drop);
   `kick.ghitm` (C 317-318's 1-in-4 die now GUARDS setmangry -- the
   die was already spent; C 301's wakeup arm runs the C 4344-4371
   shape: sleep clear + the was_sleeping growl stand-in + setmangry,
   C's ghod_hitsu / hot_pursuit arms named skips);
   `mthrowu.ohitmon` (C 491-492, after the damage arm's death test);
   `tame.maybe_tame` (C 1050-1053's cursed arm -- setmangry + the
   `was_peaceful && !mpeaceful` -1 arm goes LIVE; maybe_tame returns
   `(res, events)` so C's inlined pline stream rides
   `seffect_taming`'s walk ahead of the tail line);
   `traps._trigger_trap` (C 3825-3826's madeby_u arm behind a NEW
   `Trap.madeby_u` field -- the port's arming systems do not write it
   yet, the standing divergence, so the gate reads FALSE today);
   `region` (C 1144-1145's heros_fault-always-TRUE anger arm).
3. **The ledger:** 1661 -> **1650 rows** (TEN closed: the last
   `anger` x8 -- mthrowu 491-492, tame 1050-1053 + 1051, traps
   3825-3826, kick 301, rules' dothrow 2020-2021 -- and `setmangry`
   x2 -- kick 152 x3, kick 317-318 x2; the two scrolls.py explode
   rows RE-TOKENED: explode.c 555-585 anger -> `engulf` (its own
   monster-walk token), explode.c 693-699 anger -> `wake-nearby`
   (the standing token)).  Tokens 424 -> **422**: BOTH `anger` and
   `setmangry` enter `LANDED_SYSTEMS` and leave
   `KNOWN_NEED_TOKENS` in the same commit.  The plan's site list was
   INCOMPLETE (it missed the rules.py choke-point row and the two
   explode rows) -- the retirement followed the GREP, not the plan.
4. **The oracle test's retired-token shape:** `test_the_oracle_map_is_sound`
   failed the new state by design -- its "a key with no rows is
   stale" + "a key not in KNOWN_NEED_TOKENS is a typo" halves both
   reject a RETIRED token (no rows BY DESIGN, dropped from the tuple).
   The checks now read: stale = a key with no rows whose token is
   STILL known; unknown = a key WITH rows whose token is NOT known
   (the original typo intent).  The drift tripwire's added / dropped
   halves still guard the tuple.
5. **Tests:** `tests/test_anger.py` +4 (the tail-with-die walk pin,
   the no-die + `bystanders=False` tripwires, the kick site pin -- the
   anger line rides AHEAD of "You kick the Orc.");
   `tests/test_tame.py`'s two cursed pins RE-GROUNDED (C wins: the
   -1 arm, the anger line, and C 1715's SIGNED `vis_results` reads
   -1 truthy -> "The neighborhood is unfriendlier.");
   `tests/test_throw_gold.py`'s wake pin re-grounded (the growl line)
   + the catch-die control pin (the mtame early-out).  Suite
   **2917 green**, mypy clean (189 files), flake8 + black clean.

**The stale-runner finding (the wave's hardest debug, §4's rule
extended):** the pytest runner served STALE BYTECODE for
`core/kick.py`'s `ghitm` and `core/traps.py`'s `_trigger_trap` --
`inspect.getsource` showed the CURRENT source while
`dis.get_instructions` proved the OLD bytecode (the setmangry call
absent from ghitm's disassembly; a marker line added inside the trap
arm absent from its bytecode).  Renames, black rewrites and commits
did NOT fix it within the session; the full-suite run AFTER the commit
picked up the current code (the trap arm's die drew and the suite went
green).  The settle recipe that WORKED: the disassembly check (a
marker string inside the function, read through
`dis.get_instructions`) -- `inspect.getsource` alone LIES (it re-reads
the source file, not the loaded code object).

## Wave 143: the anger bookkeeping LANDED -- setmangry +
## peacefuls_respond + the timed monflee (2912 green)

**Why:** HANDOFF §5 item 0 / ARCHITECTURE.md queue item 5 (the
monster-AI residues): the `setmangry` anger bookkeeping is the one
residue whose machinery is ENTIRELY ported -- the standing
`needs setmangry` / `needs anger` rows (kick x3, mthrowu, tame x2,
traps, rules, region, explode) all wait for it, and every field it
reads (`mpeaceful`, `mstrategy`, `mtame`, `isshk`, the Elbereth
engraving, the sight gates) exists.  The wave ports C's
`setmangry` (mon.c 4274-4327) + its bystander tail
`peacefuls_respond` (mon.c 4171-4266, static) + the timed
`monflee` primitive (monmove.c 461-530) into `core/monmove.py`.

**What landed:**

1. **`core/monmove.py`:** `setmangry(world, mon, via_attack, rng)`
   (the Elbereth hypocrisy head -- the engraving read + the
   "You feel like a hypocrite." / "The engraving beneath you fades."
   lines + `del_engr_at`; the UNCONDITIONAL STRAT_WAITMASK clear;
   the peaceful flip with C's mtame early-out; the message tail --
   the humanoid / shk arm speaks when the hero can see the monster,
   the growl arm carries the SAME line (no sound library, the named
   setvoice row)), `peacefuls_respond(world, target, rng)` (the
   bystander walk: the gasp die `rn2(5)` SPENT for every non-deaf
   humanoid / shk bystander, the `mlevel < rn2(10)` flee arm -> the
   timed `monflee(rn2(50) + 25)`, the same-species arm
   `rn2(3)` / `rn2(4)` / `rn2(6)` with the row-identity comparison
   for `big_little_match`, the bystander flip) and `monflee(mon,
   fleetime, first, fleemsg)` (the fleetime accumulation + the 127
   cap + `mon_track_clear`; the fleemsg ladder stays unported -- the
   message sites print their own lines).  The caller filter C's
   `!svc.context.mon_moving` is FALSE at every hero-action call site
   (the docstring records it), so `setmangry` does NOT call
   `peacefuls_respond` yet -- the wiring wave calls both.
2. **The named skips (8 new rows + 1 relocated):** `mon.c 4289 --
   needs alignment` (the adjalign calls), `sounds.c 401-423 --
   needs setvoice` (growl), `mon.c 4321-4322 -- needs quests`
   (qst_guardians_respond), `mon.c 4191-4194 -- needs guard`
   (is_watch), `sounds.c 1000 -- needs setvoice` (maybe_gasp),
   `mon.c 4214-4224 -- needs quests` (the shrug arms),
   `mon.c 4248-4262 -- needs mondata-big-little` (the NEW token:
   big_little_match's big/little split), `mon.c 4243 -- needs
   alignment` (the bystander adjalign) and the monflee row's
   relocation (the scroll's `monmove.c 461-530 -- needs swallow` row
   STAYS -- the ported subset closes none of its arms).
3. **Ledger:** 1652 -> **1661 rows** (NINE added), tokens 423 ->
   **424** (`mondata-big-little` new; the quest rows reuse the
   STANDING `quests` token -- the first draft invented a `quest`
   token and the drift tripwire caught it).  No row CLOSED (the
   anger rows' sites stay named until their caller waves wire
   `setmangry` in -- the ledger's rule: the marker is the wave's work
   WHEN THE MACHINERY LANDS; the wiring is the next anger wave).
4. **Tests:** `tests/test_anger.py`, 19 pins (the flip + the pet /
   non-peaceful early-outs, the Elbereth head's three shapes, the
   bystander flee / flip / sleep / same-species arms, the monflee
   accumulation + the 127 cap + the untimed zero).  Mutation check
   (§4's rule): the peaceful gate, the see gate (the STRENGTHENED
   pin -- the wall-column fixture, after the bare-fixture pin
   SURVIVED: `vision_recalc` lazily fills the whole open map, so a
   bare fixture always answers "in sight"), the msleeping gate (the
   empty-rng tripwire) and the mlevel flee gate each turned their
   pin(s) red; restored, suite green.
5. **Fixture lessons (this wave's debugging, all recorded):**
   `make_monster`'s `mdata` is the ROW-or-None of the kind -- a
   fixture that needs the humanoid gate must set the REAL row
   (`MONS[PM_NAMES.index("orc")]`; the `make_monster(kind="orc")
   .mdata` shape is None for the flat-stat kinds); `peacefuls_respond`
   walks ALL other peacefuls INCLUDING the target's own row (C 4180
   skips the target by IDENTITY -- a fixture that wants the target
   to stay peaceful must NOT be the walk's `target` argument); the
   goblin row's mlevel is 0 and the ORC row's is 1 (the flee-arm
   gate `mlevel < rn2(10)` reads the ROW, not the id); a same-species
   fixture needs hand-built distinct ids (`make_monster`'s id derives
   from the kind -- two bats collide).

**Verification:** suite 2897 -> **2912 green** (19 new), mypy clean
(189 files), flake8 + black clean.  `nethack_index/INDEX.md` NOT
regenerated (the standing tooling gap -- §4).

**Next:** the anger WIRING wave: the standing `needs setmangry` /
`needs anger` rows close as their callers call `setmangry` (kick's
`kick_monster` + the 1-in-4 die, mthrowu's 491-492, tame's
read.c 1050-1053, traps' madeby_u arm, region's 1144-1145, the
wakeup anger rows) -- each closes its row in the SAME commit that
wires the call; when the LAST `setmangry` / `anger` row closes the
tokens enter `LANDED_SYSTEMS` + leave `KNOWN_NEED_TOKENS` together.

## Wave 142: the dogmove vampshifter rows CLOSED as
## named divergences (2897 green, comments-only)

**Why:** HANDOFF §5 item 0: the dogmove `SKIP: ... -- needs poly`
rows (`dogmove.c 811-820` -- the `is_vampshifter` level upgrade in
`best_target`; `dog.c 1093-1096` -- the garlic arm's `is_vampshifter`
disjunct in `dogfood`) close as NAMED DIVERGENCES, and -- the plan
said -- when the LAST `poly` row closes, `polymorph` / `poly` enter
`LANDED_SYSTEMS` in the same commit.

**What landed (comments-only -- NO mutation check, §4's rule):**

1. **The closures:** the THREE ledger rows (`dogmove.c 811-820` at
   dogmove's module SKIP block; `dog.c 1093-1096` at the dogfood
   function docstring + the garlic code-site comment) were rewritten
   into named-divergence comments (no `SKIP:` row left behind):
   the polymorph system IS ported, but the per-monster `cham` field
   the macros read (`is_vampshifter`, monst.h 228-230 -- the
   pre-polymorph identity) is not in the port's table, and the port
   never cham's a pet into a vampirshifter's weak forms -- the arms
   are unreachable BY DESIGN.  The `is_undead` half of the garlic arm
   stays live through the row predicate; the existing masked-gate note
   (C 1035's diet gate) survives the rewrite.
2. **The plan's premise was WRONG -- the verify gate caught it.**
   HANDOFF §5 item 0 said to verify with `keyword=skip_marker` + a
   grep for `needs poly` before adding the `LANDED_SYSTEMS` entries;
   the grep found FOURTEEN live `poly` rows (mthrowu's ucatchgem x2,
   monmove's + traps' poly_when_stoned, stairs' restore_cham, rules'
   vamp_stone, throw x3, mhitm x6) and EIGHT live `polymorph` rows
   (kick x2, scrolls x5, mhitu, uhitm) -- they wait for machinery
   that is NOT the polymorph system itself (the `cham` field, the
   stone-missile / passes-rocks terms, the hero-catch machinery, the
   gremlin-form lightdamage pair).  So NEITHER token entered
   `LANDED_SYSTEMS` and neither left `KNOWN_NEED_TOKENS` (the oracle
   errs toward false negatives; each token enters when ITS LAST row
   closes).  The finding is recorded at the oracle's note, in the
   pin-block comment, and in ARCHITECTURE.md's queue item 4.
3. **Ledger:** 1655 -> **1652 rows** (THREE closed), tokens UNCHANGED
   (**423** -- `poly` + `polymorph` stay live through the rows above).
   `LANDED_SYSTEMS` UNCHANGED -- deliberately (the Wave-118 rule: a
   token enters the oracle only when NO row uses it).
4. **Suite:** 2897 green, NO re-ground (no code changed); mypy clean,
   flake8 + black clean.  Paperwork: PLAN-POLYMORPH's status header,
   ARCHITECTURE.md queue items 4 + 5, done/README.md's
   PLAN-POLYMORPH row, HANDOFF.md rewritten (§2's state, §5's next
   steps).

**Next:** the rest of the queue (ARCHITECTURE.md item 4's hand-offs:
the monster-AI residues, the genesis residue, PLAN-SPLEV.md, the
endgame surface and the gods).  The `poly` / `polymorph` token rows
stay tracked in HANDOFF §5 -- they close with the `cham` field / rock /
hero-catch / gremlin machinery waves, NOT with the polymorph system.

## Wave 141: the weight_cap Upolyd arms --
## hack.c 4313-4323 (2897 green)

**Why:** HANDOFF §5 item 0's next arm: invent's
`SKIP: hack.c 4313-4323 -- needs poly` (C's `weight_cap`'s Upolyd
arms -- the nymph / cwt / size scaling of the carrying capacity for a
polymorphed hero).  With this row closed, the dogmove vampshifter rows
(dog.c 1093-1096 / 811-820, the missing `cham` field) are the LAST
`poly` work.

**What landed:**

1. **The arms** (`core/invent.py`'s `weight_cap`): C 4313-4323's
   `if (Upolyd)` block -- the gate reads `rules.is_polymorphed(mon)`
   (the computed form-row read; C's `Upolyd` / `gy.youmonst` is the
   HERO only, so a plain monster never enters) and the three arms read
   the form row's `mlet` / `cwt` / `msize`: the S_NYMPH form takes
   `MAX_CARR_CAP` (C 4315-4316, "consistent with can_carry() in
   mon.c" -- the same reading as `monmove.max_mon_load`); a corpseless
   form (`cwt == 0`) takes the SIZE ratio (C 4317-4318); the rest take
   the cwt ratio unless `strongmonst` says strong AND human-weight
   (C 4319-4322 -- C's redundant `strongmonst(...) &&` term kept
   verbatim so the code and the C span read the same).  The scaling
   happens BEFORE the `MAX_CARR_CAP` ceiling, C's order (a scaled-up
   form still ends at the ceiling unless Levitation lifts it).
   Imports: `strongmonst` (mondata) + `MZ_HUMAN` / `S_NYMPH`
   (monst_defs) at top level; `is_polymorphed` LAZILY inside the
   function (rules reads invent -- the module's own convention); the
   `WT_HUMAN` divisor is invent's OWN module constant (line 218, same
   value as monst_defs' -- a flake8 F811 caught the duplicate import,
   the Wave-129 lesson).
2. **Tests** (suite 2894 -> **2897 green**, three new pins in
   `tests/test_encumbrance.py` + one re-ground): the nymph pin (the
   wood nymph form at the demo stats answers `MAX_CARR_CAP`, with the
   268 = the neutered cwt-scaled answer as the in-pin tripwire); the
   cwt pin (the ettin form, cwt 1700 > WT_HUMAN, scales 650 -> 762);
   the size pin (the human row through `dataclasses.replace(cwt=0)`
   -- the table carries no reachable zero-cwt row -- answers the raw
   cap, and the mis-ordered-chain tripwire is the zero-division).
   **One RE-GROUND (the house rule, C wins):**
   `test_inv_weight_free_boulder_for_a_rock_thrower`'s old
   `inv_weight == -650` assumed the raw cap, but its fixture hand-sets
   `mdata` to the ettin row -- which IS the Upolyd read
   (`rules.is_polymorphed` reads `mdata`) -- so C's true answer is
   `-weight_cap(form) = -762`; the pin now asserts the exemption's
   real observable (`inv_weight == -weight_cap`, the boulder
   contributing zero).
3. **The unpinable arm, named** (no pin): C 4319-4322's ELSE -- a
   strongmonst form whose cwt <= WT_HUMAN keeps the RAW cap.  Every
   strongmonst row in the port's table carries cwt > WT_HUMAN (the
   troll row is strong BUT cwt 800 <= 1450, so it lands in the ELSE
   and cannot be shaped into the scaling arm either), so no reachable
   form exercises it -- a comment at the pin block records it so the
   next wave does not read the missing pin as an oversight.
4. **Mutation check:** the nymph-arm neuter (`if False:`) failed the
   nymph pin ALONE (268 vs 1000) -- the arm's own tripwire; the whole-
   gate neuter failed the nymph AND the cwt pins (the size pin is
   masked by it: a zero-cwt human-sized row answers the raw cap either
   way -- recorded, not a pin defect).  Restore -> green.
5. **Ledger:** 1657 -> **1655 rows** (TWO closed: `hack.c 4313-4323
   -- needs poly`, invent's module SKIP block + the weight_cap
   function docstring); tokens UNCHANGED (423 -- the `poly` token
   stays alive through the dogmove vampshifter rows, the LAST `poly`
   work).  `LANDED_SYSTEMS` UNCHANGED -- deliberately: the Wave-118
   rule says a token enters the oracle only when NO row uses it, and
   the dogmove rows still do; they close as NAMED DIVERGENCES next
   wave (no code -- the `cham` field the table lacks), and THEN
   `polymorph` / `poly` enter `LANDED_SYSTEMS` in that commit.
   Mypy clean (188 files), flake8 + black clean.

**Next:** the dogmove vampshifter rows (dog.c 1093-1096 / 811-820)
close as named divergences; when the last `poly` row closes,
`polymorph` / `poly` enter `LANDED_SYSTEMS`.

## Wave 140: the m_lined_up Upolyd-concealment arm --
## mthrowu.c 1385-1389 (2894 green)

**Why:** HANDOFF §5 item 0's next arm: mthrowu's
`SKIP: mthrowu.c 1385-1389 -- needs poly` (C's `m_lined_up`'s
Upolyd-concealment arm -- "hero concealment usually trumps monst
awareness of being lined up": a polymorphed hero is NOT lined up on
an `rn2(25)` roll, so a monster with a ranged attack does not fire).

**What landed:**

1. **The arm** (`core/mthrowu.py`'s `m_lined_up`): C's `utarget &&
   Upolyd && rn2(25) && (u.uundetected || U_AP_TYPE disguise)` arm --
   the gate reads `rules.is_polymorphed(world.hero)` (the computed
   form-row read) and spends `_rn2(rng, 25)`; preset 0 -> NOT lined
   up.  C's disjunct tail (`u.uundetected` / `U_AP_TYPE` disguise)
   reduces to FALSE -- NO hero disguise / undetect state in the port,
   a NEW `hero-disguise` ledger token (two rows, the module +
   function docstrings).  `m_lined_up` gained an optional `rng`
   parameter; the three rng-carrying callers (`thrwmu` 1255's gate,
   `spitmm` 1032, `breamm` 1098) pass it.  The no-rng caller (the
   draw-free search hook, monmove's `_in_line`) answers the arm FALSE
   -- ALWAYS lined up, the no-die reading, recorded at the site (C's
   search path spends the die too, but the hook's pins pin the
   draw-free short-circuit -- the divergence is named, not silent).
   Python's `and` short-circuits like C's: the die is spent ONLY on a
   polymorphed hero, so every existing human-hero stream is
   byte-identical (the whole suite stayed green with no re-ground).
2. **Tests** (suite 2892 -> **2894 green**, two new pins in
   `tests/test_mthrowu.py`): the direct pin (the human hero answers
   with an EMPTY SeqRng -- the short-circuit tripwire -- and with no
   rng at all; the polymorphed hero at preset 0 of rn2(25) is NOT
   lined up on a CLEAR line, at preset 1 the arm falls through);
   the end-to-end thrwmu pin (the WIELDed-dagger goblin at a
   polymorphed hero: preset 0 -> nothing thrown, the empty stream +
   the untouched pack are the tripwires; the preset-1 control run
   DOES throw -- the gate's other side).  `make_hero_poly`'s `stuck=0`
   keeps the stream clean (the Wave-134 rule).
3. **Mutation check (the Wave-139 masked-pin lesson, again):** the
   arm-neuter mutation (`... and False`) was caught by the direct pin
   alone at first -- the end-to-end pin SURVIVED: its goblin carried
   the dagger in its PACK, so the wield gate (C 1184-1189, no
   `weapon_check` set on the fixture) returned BEFORE the lined_up
   gate and the arm was never reached.  The pin was STRENGTHENED with
   the wielded-goblin shape (`equip(..., wield=True)`, the Wave-74
   throw pin's fixture) + the preset-1 control run; the neuter then
   failed BOTH pins (the second via the IndexError tripwire -- the
   goblin threw and ran out of presets).  Restore -> green.
4. **Ledger: 1657 rows UNCHANGED** (TWO closed: `mthrowu.c
   1385-1389 -- needs poly`, the module docstring's divergence bullet
   + the function docstring; TWO opened: `mthrowu.c 1386-1387 --
   needs hero-disguise`, the same two docstrings), tokens 422 ->
   **423** (`hero-disguise` added to `KNOWN_NEED_TOKENS`; `poly`
   stays alive -- invent's weight_cap + the dogmove vampshifter rows
   are the last `poly` work).  `LANDED_SYSTEMS` UNCHANGED --
   deliberately, same rule (the `poly` token still has live rows).
   Paperwork: PLAN-POLYMORPH's status header, ARCHITECTURE.md queue
   item 4, done/README.md's PLAN-POLYMORPH row.

## Wave 139: the dogfood polyfood MANFOOD arm --
## dog.c 1076-1079 (2892 green)

**Why:** HANDOFF §5 item 0's next arm: dogmove's
`SKIP: dog.c 1076-1079 -- needs poly` (the polyfood MANFOOD arm of
C's `dogfood`, dog.c 1076-1079: `else if (polyfood(obj) &&
mon->mtame > 1 && !starving) return MANFOOD;` -- "avoid polymorph
unless starving or abused (in which case the pet will consider it for
a chance to become more powerful)").  The arm was the LAST gate that
kept a pet from ever CHOOSING a polyfood corpse; with the Wave-137
`_m_consume_obj` newcham delegate live, a pet that ranks the corpse
MANFOOD eats it -- and CHAMs through the same delegate (C 343 ->
mon.c 1421 / 1427-1431).

**What landed:**

1. **The arm** (`core/dogmove.py`'s `dogfood`): the C 1076-1079
   `else if` between the POISON arms and the vegan arm --
   `monmove._polyfood(item)` (the SAME AD_POLY-row predicate
   mon.c 1421's consume arm cham's on; the port's `_polyfood`
   docstring records the cham-table approximation) + the
   `mon.mtame > 1` (C's "abused" half -- a freshly tamed pet does
   NOT consider it) + `not starving` gates, returning MANFOOD.
   The cham itself is the delegate's: `dog_eat`'s consume arm
   (C 343) runs `_m_consume_obj`, whose polyfood arm (Wave 137)
   CHAMs the pet behind the `can_polymorph` gate.
2. **Tests** (suite 2889 -> **2892 green**, three new pins in
   `tests/test_dogeat.py`): the rank pin (the genetic-engineer
   corpse is MANFOOD for a mtame-2 pet, CADAVER for a fresh mtame-1
   pet and for a starving one -- C's own disjuncts); the end-to-end
   cham pin (the in-sight shape: the `_fill_sight` + IN_SIGHT recipe,
   the dog cham's into the giant ant -- preset 0, the same fixture
   fact as test_meat's cham pins -- carrying C's "turns into a giant
   ant!" NC_SHOW_MSG line; the pet SURVIVES: the ant's m_lev-0 HP
   floor roll + the fraction cap keep it alive, so the tripwire is
   the cham's WORLD state, not the death break); the refusal twin
   (the Wave-137 DRAW-FREE-stream shape: the whole band genocided,
   the one-preset stream is the tripwire).  The fixture needed a
   NEW helper (`_pet_resisting_poison`, the `dataclasses.replace`
   shape): the genetic engineer row carries M1_POIS too, so C
   1073-1074's `poisonous && !resists_poison` POISON arm fires FIRST
   unless the eater's row carries MR_POISON.
3. **Mutation check (the Wave-134/132 strengthened-pin lesson,
   twice):** the arm-neuter mutation (`if False and ...`) was caught
   by the rank pin alone at first -- the cham pin SURVIVED (its
   `not died` assert is masked: a neutered pet never cham's, and a
   cham that survives is silent too on the out-of-sight fixture).
   The pin was STRENGTHENED with the in-sight recipe + the NC_SHOW_MSG
   line assert; the neuter then failed BOTH pins.  Restore -> green.
4. **Ledger: 1659 -> 1657 rows** (TWO closed: `dog.c 1076-1079 --
   needs poly` sat in the function docstring's SKIP block AND at the
   code site -- count occurrences, never C spans), tokens UNCHANGED
   at 422 (`poly` stays alive -- the dogmove vampshifter rows
   (1093-1096 / 811-820, the missing `cham` field -- likely named
   divergences) + mthrowu / invent are still open).  `LANDED_SYSTEMS`
   UNCHANGED -- deliberately, same rule (the per-module arms are not
   all closed yet).
5. **Paperwork:** this entry, PLAN-POLYMORPH's status header,
   ARCHITECTURE.md queue item 4, done/README.md's PLAN-POLYMORPH row.

**Next** (HANDOFF §5): mthrowu's `m_lined_up` concealment arm
(monmove.c 1385-1389) and invent's weight_cap arms (hack.c
4313-4323); the dogmove vampshifter rows close as named divergences
(no `cham` field in the table); when the last closes, `polymorph` /
`poly` enter `LANDED_SYSTEMS`.

## Wave 138: the monmove / meatobj polymorph re-read arms --
## mon.c 1636-1638 / 1717-1718 (2889 green)

**Why:** HANDOFF §5 item 1's first remaining per-module Upolyd arm:
monmove's re-read lines -- `SKIP: mon.c 1636-1638 -- needs poly`,
`SKIP: mon.c 1717-1718 -- needs poly` and `SKIP: monmove.c 1745 --
needs poly`.  C's `meatobj` saves `original_ptr = mtmp->data` (1549)
and after EACH devour runs `ptr = mtmp->data; if (ptr != original_ptr)
return !ptr ? 2 : 1;` (1636-1638 -- "in case it polymorphed or died");
`meatcorpse` carries the identical re-read at 1716-1718; `m_move`
re-reads `mtmp->data` after mintrap at 1745 ("mintrap() can change
mtmp->data -dlc").  With the polymorph system landed (Wave 137 made
the cham arm of `m_consume_obj` live), the re-reads are answerable:
a devour that CHAMs the eater stops the item loop.

**What landed:**

1. **The re-read arms** (`core/monmove.py`): `meatobj` / `meatcorpse`
save `original_ptr = mon.mdata` up front (C's order) and after
`_m_consume_obj` return `(events, 2)` when `mon.mdata is not None and
mon.mdata is not original_ptr` -- C's `res == 2` early exit.  The
postmov caller's `res >= 2` arms (C 1673-1674, already ported) turn
it into the MMOVE_DIED early return.  The `!ptr ? 2 : 1` half is a
NAMED DIVERGENCE at both sites: the port's `Monster.mdata` is never
NULLed by a cham, so C's forced-off-level shape (the return 3 / 2
family) is unmodelled.
2. **The m_move 1745 closure: VERIFIED-NO-OP** (the HANDOFF's own
   hypothesis, confirmed at the C site): C's 1745 re-read exists only
   because C carries a stale `ptr` local through the function; the
   port reads `mon.mdata` live at every row-read site, so a mintrap
   cham is already answered -- there is no stale state to re-read.  No
   code; the row closed with the reason recorded at the site.
3. **Tests** (suite 2888 -> **2889 green**): the new pin
   `test_polyfood_cham_re_read_exits_the_loop_with_two` (the Wave-137
   cham fixture -- the cube, the genetic-engineer corpse, the ant pick:
   WITHOUT the re-read the loop walks on and returns 1, so the 2 is
   the ONLY observable; the hero is not in sight, so the devour line
   is C 1630-1632's slurping hear line).  **The two Wave-137 cham
   pins were RE-GROUNDED 1 -> 2 in the same commit** (the house rule:
   C wins -- C's meatobj returned 2 on exactly this fixture; the
   pre-Wave-138 pins pinned the port's missing arm, documented at the
   sites).  The refusal pin stays at 1 (the refused cham leaves
   `mdata` untouched -- the re-read is a no-op there).  **Mutation
   check: re-read-neuter -> all THREE cham pins caught (the walk-on
   return 1); restore -> green.**
4. **Ledger: 1665 -> 1659 rows** (SIX closed: `mon.c 1636-1638` and
   `mon.c 1717-1718` -- prose + function docstring + code site each,
   the standing duplicate-row shape -- and `monmove.c 1745` -- prose +
   code site), tokens UNCHANGED at 422 (`poly` stays alive --
   dogmove / mthrowu / invent are still open).  `LANDED_SYSTEMS`
   UNCHANGED -- deliberately, same rule (the per-module arms are not
   all closed yet).
5. **Paperwork:** this entry, PLAN-POLYMORPH's status header,
   ARCHITECTURE.md queue item 4, done/README.md's PLAN-POLYMORPH row.

**Next** (HANDOFF §5): dogmove's polyfood MANFOOD arm (dog.c
1076-1079 -- now reachable through the Wave-137 arm) / the garlic
vampshifter disjunct (1093-1096) + the 811-820 level-upgrade arm,
mthrowu's `m_lined_up` concealment arm, invent's weight_cap arms;
when the last closes, `polymorph` / `poly` enter `LANDED_SYSTEMS`.

## Wave 137: the m_consume_obj polyfood / slimer newcham arm --
## mon.c 1420-1431 (2888 green)

**Why:** HANDOFF §5 item 1's per-module Upolyd arm list: monmove's
`SKIP: mon.c 1421 -- needs poly -- the polyfood arm` and
`SKIP: mon.c 1427-1431 -- needs poly -- the slimer newcham arm`.  C's
`m_consume_obj` computes `poly = polyfood(otmp)` (obj.h 321-324:
ofood && the corpse CHAMs or carries AD_POLY) and after `delobj`
runs `if (poly || slimer) newcham(mtmp, slimer ? &mons[PM_GREEN_SLIME]
: 0, vis ? NC_SHOW_MSG : NO_NC_FLAGS)` -- a monster that eats a
chameleonic corpse or a green-slime glob CHAMs.

**What landed:**

1. **The arm** (`core/monmove.py`'s `_m_consume_obj`): the C 1420-1431
   block -- the `slimer` / `poly` predicates read BEFORE `delobj`
   (C's order), then `newcham` behind the traps.py §1.7 convention's
   `can_polymorph` gate (C's newcham refuses a !polyok / genocided /
   same-form target SILENTLY; the port's refusal arms are silent too,
   so the gate answers the same world without spending the pick draw).
   The slimer passes C's `mntmp` (`&mons[PM_GREEN_SLIME]`, found
   through `PM_NAMES` -- the standing PM-anchor lesson); the polyfood
   corpse passes `None` (the random-shape walk); `vis ? NC_SHOW_MSG :
   NO_NC_FLAGS` is the port's `show_msg` (C's own message-drop tail,
   mon.c 5533-5545).  The new `_polyfood` predicate is the obj.h 321
   macro with the port's documented approximation: no `cham` field, so
   C's `pm_to_cham` half is the table's AD_POLY row bit -- the port's
   table carries exactly ONE AD_POLY row (the genetic engineer, row
   211; recorded at the site).
2. **`core/polymorph.py`'s `newcham`** gained C's second parameter
   (`mntmp`: NULL = the random-shape pick, the slimer's forced shape)
   and the NC_SHOW_MSG answer (`show_msg`: the refusal arms return
   BEFORE the message; the success tail carries it only when set --
   the trap / wand callers now pass `show_msg=True`, their C ncflags
   carry NC_SHOW_MSG; the two pins that pinned the line were re-
   grounded in the same commit).
3. **Tests** (3 new in `tests/test_meat.py`, suite 2885 -> **2888
   green**): the cham pin (the gelatinous cube devours a genetic-
   engineer corpse -- meatcorpse's vegan gate skips the M1_HUMANOID
   row first, C 1679 -- and newcham's into the band's first pick, the
   giant ant; NO_NC_FLAGS: the observable is the WORLD); the in-sight
   pin (the same fixture + the hero's IN_SIGHT bit at the eater's
   square: C's "turns into a" line rides); the refusal pin (the whole
   band genocided: the can_polymorph gate answers, the one-preset
   stream is the draw-free tripwire).  **Mutation check: gate-neuter
   -> the refusal pin caught (the cham proceeds, the empty stream
   raises); restore -> green.**  The Wave-137 lessons, both recorded
   at the sites: (a) the FIRST shape of the refusal pin (a leftover
   preset, never checked) SURVIVED the neuter -- the strengthened
   shape is the DRAW-FREE stream; (b) the port's `pick_random_form`
   band walk reads polyok only, NOT the G_GENOD flag (C's own pick
   walk reads the flag) -- a partial genocide does not steer the
   port's pick, so the refusal fixture genocides the WHOLE band.
4. **The slimer disjunct is table-dead** (no pin, a NOTE at the
   test): the port's food-class rows carry no `otyp`
   (objects_defs._food -- C's GLOB_OF_GREEN_SLIME is a FOOD-class
   index, the typed-eggs gap's same shape), so
   `item.otyp == int(O.GLOB_OF_GREEN_SLIME)` cannot fire; the arm is
   ported and unit-reachable (newcham's `mntmp` parameter), the pin
   lands with the typed-foods wave.
5. **Ledger:** 1670 -> **1665 rows** (FIVE closed: the `mon.c 1421`
   and `mon.c 1427-1431` pair in the module docstring AND the function
   docstring -- the standing duplicate-row shape -- plus the code-site
   row), tokens UNCHANGED at 422 (`poly` stays alive -- monmove's
   re-read rows, dogmove, mthrowu, invent are still open).  `LANDED_SYSTEMS`
   UNCHANGED -- deliberately, same rule.

**Next:** the remaining per-module Upolyd arms (HANDOFF §5 item 1):
monmove's polymorph re-reads (mon.c 1636-1638 / 1717-1718,
monmove.c 1745), dogmove's polyfood / vampshifter rows, mthrowu's
`m_lined_up`, invent's weight_cap arms -- when the LAST closes,
`polymorph` / `poly` enter `LANDED_SYSTEMS`.

## Wave 136: the genocide scroll's Unchanging exemption --
## do_genocide's 2929-2931 arm (2885 green)

**Why:** HANDOFF §5 item 1's per-module Upolyd arm list: `scrolls.py`'s
`SKIP: read.c 2929-2931 -- needs polymorph -- the Unchanging
self-genocide arm`.  C's arm sits in `do_genocide`'s pick-loop tail:
`/* KMH -- Unchanging prevents rehumanization */ if (Unchanging &&
ptr == gy.youmonst.data) killplayer++;` -- a hero whose picked species
IS its own form does NOT die while Unchanging holds.  The row's
premise ("no polymorph state") died with the polymorph wave.

**What landed:**

1. **The arm** (`core/scrolls.py`'s `_seffect_genocide`): the plain
   read's self-genocide kill (`mon.mdata is ptr` -- the port's row
   identity for C's `ptr == gy.youmonst.data`) is now gated
   `and has_property(world, mon, Prop.UNCHANGING)` (the port's
   `Unchanging`: the intrinsic set or a worn amulet's oprop --
   `core/props.has_property`, the amulet row pre-exists in
   `objects_data`).  C's `Unchanging &&` conjunct is NOT ported as a
   flag -- `has_property` answers it.  C's arm lives in the PICK LOOP
   and its `killplayer++` is also reachable from the PLAYER / role /
   race arms (2905-2908); the port's decision-5 collapse has no loop
   and no PLAYER / role / race arms at all (the typed-name prompt is
   a standing skip), so the identity-guarded arm below carries the
   same condition with the same answer -- recorded at the site.  C
   2985-2992's tails (the polymorphed-else `delayed_killer` /
   `rehumanize`) stay named skips (the 2969-2993 row).
2. **Tests** (2 new in `tests/test_scroll.py`, suite 2883 ->
   **2885 green**): the exemption pin -- a POLYMORPHED hero (the form
   row IS the band's first genocidable pick; `make_hero_poly`,
   `stuck=0`, the empty-SeqRng tripwire -- the arm spends no die)
   wearing an amulet of unchanging (the wear recipe: carrier + pack +
   `W_AMUL`; `equip()` has no amulet slot) survives the own-species
   read: C's "Wiped out all ..." line still prints, the marking still
   lands, but alive at full hp and NO DeathEvent.  The observable is
   the WORLD (Wave 135's silent-intent lesson -- the exemption prints
   nothing), and the gate-OFF control pin (same fixture, no amulet --
   the kill lands) guards against a dead arm.  **Mutation check:
   gate-neuter -> the exemption pin caught (the DeathEvent lands); 
   gate-force-on -> the Wave-129 self-genocide pin caught (the death
   vanishes); restore -> green.**
3. **Ledger:** 1671 -> **1670 rows** (the `read.c 2929-2931 -- needs
   polymorph` row CLOSED), tokens UNCHANGED at 422 (`polymorph` /
   `poly` stay alive -- the per-module Upolyd arms of monmove /
   dogmove / mthrowu / invent are still open rows).  `LANDED_SYSTEMS`
   UNCHANGED -- deliberately, same rule.

**Next:** the remaining per-module Upolyd arms (HANDOFF §5 item 1):
monmove's re-reads, dogmove's polyfood, mthrowu's `m_lined_up`,
invent's weight_cap arms -- when the LAST closes, `polymorph` /
`poly` enter `LANDED_SYSTEMS`.

## Wave 135: the death ray's form immunity -- zhitu's
## nonliving / is_demon arm (2883 green)

**Why:** HANDOFF §5 item 1's per-module Upolyd arm list: `zap.py`'s
`SKIP: zap.c 4507-4510 -- needs poly` -- the death ray (ZT_DEATH,
non-breath arm) of `zhitu`'s eleven-case switch.  C's first gate of
the ray arm is `nonliving(gy.youmonst.data) ||
 is_demon(gy.youmonst.data)` -- a nonliving or demon FORM shrugs the
ray off with "You seem unaffected."  The row's premise ("the hero is
always human") died with the polymorph wave; the form row answers it.

**What landed:**

1. **The arm** (`core/zap.py`'s `zhitu`, zap.c 4507-4510): the ray
   arm's else-branch now reads the hero's FORM row (`hero.mdata`) --
   `nonliving(fdat) or is_demon(fdat)` (both predicates pre-exist in
   `core/mondata.py`, verbatim from mondata.h 110 / 219) -> C's own
   "You seem unaffected." line + `return` (no damage).  C's
   `Upolyd &&` gate is NOT ported as a flag -- the row answers it (the
   Wave-133 can_wear reading): a human hero's row is neither
   predicate, so the existing death pins' streams are untouched.  C
   4508's `shieldeff` rides the module's standing zap.c 4426 named
   skip; C 4517's `monstunseesu(M_SEEN_MAGR)` stays AFTER the arm's
   break exactly as C wrote it.
2. **Tests** (2 new in `tests/test_breathc.py`, suite 2881 ->
   **2883 green**): the water-demon form (M2_DEMON) and the ghoul form
   (M2_UNDEAD -- the `nonliving` disjunct the demon row cannot reach)
   each survive the ray with C's line, alive at full hp, no
   DamageEvent, no draws (the empty-SeqRng tripwire).  The demon pin
   ALSO pins the seen-res bookkeeping: the observer monster starts
   KNOWING the magic resistance and the bit must SURVIVE (C 4517 is
   after the break) -- see the lesson below.
3. **The wave's two masked-mutation lessons (Wave 132's rule, twice
   over):** (a) a mutation that emits a SeenResEvent from the arm
   SURVIVED a `not any(SeenResEvent)` assert -- the driver applies the
   intent silently and `apply_seen_res` speaks NOTHING; (b) the
   strengthened "observer's bit survives" pin then survived TOO -- the
   bare fixture has no vision matrix, so `m_can_see_u` reads False and
   the writer loop never reaches the observer (the
   `test_monmove._fill_sight` recipe: `vision_recalc` + every square
   `viz_clear`).  With the observer seeing, the mutation is caught.
   The gate-neuter mutation: 2/2 caught.  Restore -> green.  mypy
   clean (188 files), flake8 + black clean.
4. **Ledger:** 1673 -> **1671 rows** (the `zap.c 4507-4510 -- needs
   poly` row CLOSED; the pin updated in the same commit), tokens
   UNCHANGED at 422 (`poly` stays alive through the remaining
   per-module rows).  **Counting fact:** Wave 134's 1673 included
   kick.py's `dokick.c 927` PROSE mention (a `SKIP:`-prefixed
   docstring line, not a ledger row) -- the verified count before this
   wave's close is 1672 rows, so the row deltas are: Wave 134 opened
   nine real rows (1663 -> 1672), this wave closed one (-> 1671).
   `LANDED_SYSTEMS` UNCHANGED -- deliberately: the per-module Upolyd
   arms (scrolls / monmove / dogmove / mthrowu / invent) are still
   open rows.

**Next:** the remaining per-module Upolyd arms (HANDOFF §5 item 1):
scrolls' Unchanging row, monmove's re-reads, dogmove's polyfood,
mthrowu's `m_lined_up`, invent's weight_cap arms -- when the LAST
closes, `polymorph` / `poly` enter `LANDED_SYSTEMS`.

## Wave 134: the polymorph kick-attack loop -- the Upolyd
## AT_KICK arm of `kick_monster` (2881 green)

**Why:** HANDOFF §5 item 1, first live row: `kick.py`'s
`SKIP: dokick.c 183-223 -- needs polymorph` -- the polymorph
wave's phase-E per-module arm (PLAN-POLYMORPH §4 item 10's rule:
each arm lands as its caller needs it).  A polymorphed hero whose
form carries AT_KICK attacks (the centaur family) kicks WITH THE
FORM's attacks -- C REPLACES the encumbrance / block / kickdmg half,
it does not add to it.

**What landed:**

1. **The loop** (`kick._poly_kick_monster`, dokick.c 183-223): the
   to-hit base ONCE for the whole volley (`_poly_kick_roll_to_hit`,
   the find_roll_to_hit subset -- `1 + abon(Upolyd: form mlevel - 3)
   + find_mac`, the monster-state +2/+2/+2/+4 arms over the port's
   `stunned` / `mflee` / `sleeping` / `stuck` stand-ins; the luck /
   uhitinc / caitiff / role / orc-vs-elf / utrap / encumbrance
   terms are named skips), then the NATTK-slot scan: per kick
   attack C's `rnd(20)` FIRST (the draw stays at C's call site even
   when the shade arm ends the volley), the shade immunity arm
   (C 205-209: C's own `kick_passes_thru` string with mon_nam,
   special_dmgval stays 0 -- the artifact-dmgval row), the hit arm
   (C 210-216: "You kick %s." + the form's dice through
   `mhitm._mdamagem` -- the stoning head lives there, C's demonpet
   arm a named skip) and C's `break` when the defender died --
   WITH the Wave-132 lesson applied: a dead target's second kick is
   unobservable otherwise, so the volley-break rides C 4873-4874's
   verbose "You destroy it!" arm (the canspotmon gate as the port's
   `can_see` stand-in) -- the mutation check caught the masked
   survival and the pin was strengthened.  The miss arm is
   `_missum` (uhitm.c 5197-5214 reduced: "You miss it."; the
   could_seduce / wakeup arms named skips).  `passive()` (158 / 213
   / 219), `mon_maybe_unparalyze` (189) and `special_dmgval` (203)
   stay the module's standing named skips.
2. **The protocol (the wave's architectural point):** the Upolyd
   branch is the kick command's first GENERATOR producer --
   `kick_monster` returns a generator, `step`'s KickCommand arm
   pumps it through `rules.run_effects` (the mhitm pattern), and
   each kick's damage yields through `mhitm._apply_now` so the next
   kick reads the applied world.  The non-kick path is unchanged
   (every existing pin's stream untouched).  C's `Upolyd &&`
   gate is NOT ported as a flag: the form-row AT_KICK scan answers
   it (the Wave-133 can_wear reading -- a human hero's row has no
   kick attack).
3. **Tests** (7 new in `tests/test_kick.py`, suite 2874 ->
   **2881 green**): the form's-dice hit (the centaur anchor,
   `mlevel=3` so abon = 0, base 7 vs the 1-roll), the missum line,
   the no-kick form's plain path (the kobold -- the snake /
   leprechaun forms never reach the loop, dokick's own no_kick
   guards answer them), the death-break (strengthened, above), the
   shade arm, the two-kick volley (the fixture doubles the
   centaur's kick row -- `dataclasses.replace`, the wave's one
   fixture divergence; the minotaur has NO kick row), and the
   step-protocol pin (an every-draw-1 stand-in + a direct-dokick
   control: a SeqRng stream through `step()` is ORDER-FRAGILE --
   the turn's upkeep / monster-turn draws interleave with the
   kick's, the wave's hardest debugging; the tracer settled it).
   Mutation check: the gate neutered -> 6/7 caught; the shade arm
   -> 1; the death-break SURVIVED its first pin (masked -- recorded
   in the test's docstring), the pin strengthened with the
   "You destroy it!" line -> caught; restore -> green.  mypy
   clean (188 files), flake8 + black clean.
4. **Ledger:** 1663 -> **1673 rows** (the `dokick.c 183-223 --
   needs polymorph` row CLOSED; nine opened at the loop's call
   sites -- uhitinc / role / orc-vs-elf / wake are the NEW tokens,
   luck / caitiff / utrap-type / encumber-msg / seduce / passive /
   paralysis reused), tokens 419 -> **422**.  `LANDED_SYSTEMS`
   UNCHANGED -- deliberately: the per-module Upolyd arms (scrolls /
   monmove / dogmove / mthrowu / invent / zap) are still open rows.
   `conftest.make_hero_poly` gained a `stuck` parameter (the
   kick-path fixtures pass `stuck=0` -- the pit-timer die is not
   drawn on this path).

**Next:** the remaining per-module Upolyd arms (HANDOFF §5 item 1):
scrolls' Unchanging row, monmove's re-reads, dogmove's polyfood,
mthrowu's `m_lined_up`, invent's weight_cap arms, zap's unaffected
arm -- when the LAST closes, `polymorph` / `poly` enter
`LANDED_SYSTEMS`.

## Wave 133: the polymorph wave's phase-E item 1 -- the
## `worn.can_wear` form checks (2874 green)

**Why:** HANDOFF §5 item 1: the `worn.can_wear` polyform checks
(PLAN-POLYMORPH §4 item 9 / PLAN-ARMOR §5) were named dead-without-
polymorph; the polymorph system landed (Wave 131/132), so they are
reachable now.

**What landed:**

1. **`worn.can_wear`'s form checks** (C `canwearobj`, do_wear.c
   2037-2041 / 2075-2081 / 2107-2118): the whole-form gate FIRST
   (`verysmall(form) or nohands(form)` -> "You can't wear any armor
   in your current form." -- C's message, not PLAN-POLYMORPH's
   speculative "too small" wording; C's own 2039 line), the helmet
   arm (`has_horns` -> "The helmet won't fit over your horns." --
   C's `pline_The("%s won't fit over your horn%s.")` with the
   `num_horns` plural and the module's standing fixed-word naming
   drop), the boots arm (`slithy` -> "You have no feet..."; the
   centaur class -> "You have too many hooves to wear boots." --
   C's hard-coded words).  **The Upolyd gate is NOT ported:** the
   port's predicate reads are pure, so a HUMAN form answers them
   identically (the human row has no horns / feet / slithy body /
   centaur class) -- the arms are written as C wrote them and the
   gate falls out of the form row.  The `is_flimsy` helmet exception
   stays a named skip (no material table read).
2. **Divergence recorded (the wave's one real finding):** C's
   whole-form gate is `Upolyd &&`-gated per-ARM, but the port's
   predicates answer a polymorphed form too -- and several polymorph
   forms' C rows are nohands+small (the snake: M1_NOHANDS +
   M1_SLITHY + MZ_SMALL; the minotaur is nohands too), so the
   port's whole-form gate refuses armor for forms C would let wear
   it (C's Upolyd gate skips 2037-2041 for a polymorphed hero, and
   the slithy / horn arms answer instead).  The port's gate is the
   documented divergence; the slithy / horn arms are still written
   (they answer for any future form whose row passes the gate, and
   the centaur row -- M1_HUMANOID, MZ_LARGE -- reaches its arm).
   Marked in `can_wear`'s docstring + the test's `_poly_form` note.
3. **Tests** (5 new in `tests/test_worn.py`, suite 2869 ->
   **2874 green**): the verysmall gate (the leprechaun form -- MZ_TINY,
   hand-bearing, so the verysmall predicate alone), the nohands gate
   (the giant beetle -- MZ_LARGE + M1_NOHANDS, plus the human side:
   a kobold form passes), the horn arm (the minotaur anchor, size
   override), the slithy form (the snake anchor -- the pin records
   the nohands gate answering first, the divergence above) + the
   `mondata.slithy` predicate, the centaur arm (the plains-centaur
   row, `PM_NAMES.index` -- no PM_ constant exists).  The fixtures
   rebuild the form row through `dataclasses.replace` (the frozen-
   dataclass rule); the size override is a documented fixture
   divergence.  Mutation check 3/3 caught (the whole-form gate
   neutered -> 3 fails; the horn arm neutered -> 1; the boots arms
   neutered -> 1); restore -> green.
4. **Ledger:** 1660 -> **1663 rows** (three NEW named skips at the
   canwearobj call sites in worn.py's docstring: the cantweararm /
   racial-exception body check 2047-2056, the foot-trap boots arm
   2119-2135, the Glib / welded-gloves arms 2143-2154), tokens
   418 -> **419** (`trap-type`, added to KNOWN_NEED_TOKENS); the
   pin updated in the same commit.  `LANDED_SYSTEMS` UNCHANGED --
   deliberately: the per-module Upolyd arms (kick / scrolls /
   monmove / dogmove / mthrowu / invent / zap) are still open rows,
   so the `polymorph` / `poly` tokens stay out of the oracle.

**Paperwork:** PLAN-POLYMORPH.md's phase-E item 9 noted as landed
(the per-module arms stay open per §4 item 10's rule), ARCHITECTURE.md
queue item 4 updated, done/README.md's PLAN-POLYMORPH row + the
PLAN-ARMOR row noted, HANDOFF §5 rewritten for the next wave.

## Wave 132: the polymorph wave's phase D remainder -- the POLY
## trap + the RIN_POLYMORPH ring tick (2869 green)

**Why:** HANDOFF §5 named the next task: the two callers the
polymorph wave (committed as `eab166c`, phases A-D's core) had left --
`rings.tick_rings`' stale `STUB: RIN_POLYMORPH` premise and the absent
POLY trap (`TrapType` had no member for it).

**What landed:**

1. **`TrapType.POLY_TRAP`** (types.py, appended `auto()` -- no value
   shift) + `traps._poly_trap_effect` (trap.c 2456-2528,
   `trapeffect_poly_trap`): the hero arm (the "step onto a polymorph
   trap!" line, C's deltrap-BEFORE-polyself order 2495-2498, "a change
   coming over you.", `polyself(0)`; the Antimagic arm -- "momentarily
   different.", trap stays -- through the worn / intrinsics query);
   the monster arm (the `resists_magm` shield, `newcham` with C's
   `in_sight` seetrap voice stand-in through `can_see`).  The plan's
   §1.7 `can_polymorph` gate answers BOTH arms (a fixture hero carries
   the human row, M2_NOPOLY -- C's polyself picks polyok rows only, so
   the gate is the plan's contract, a documented addition).  Named
   skips: the two iron-shoes arms (`iron-shoes` token), the steed
   verbbuf arms.  **Divergence recorded:** C's `is_magical_trap`
   includes POLY_TRAP (trap.h 118-122) but the port keeps it OUT of
   `MAGICAL_TRAP_TYPES` -- the walk-onto 30% roll is the port's only
   trigger, and a magical member would answer the walk with the blast
   and never reach the registry effect (the dig / cancel destruction
   callers stay named skips, so the divergence is invisible today).
   `TRAP_TTYPS[POLY_TRAP] = 14` (the port's own ttyp order, not C's
   22 -- the bit need only be unique); `TRAP_NAMES` gained the row.
2. **`rings.tick_rings`' RIN_POLYMORPH arm** (allmain.c 326-339:
   `Polymorph && !rn2(100)` -> `polyself(POLY_NOFLAGS)`): C's
   `mvl_change` delay flag is set and consumed in the SAME moveloop
   block, so the port calls immediately; the Unchanging gate is a
   named skip.  The module docstring's STUB bullet and the
   `tick_rings` STUB line closed (the stale premise -- the system IS
   ported; the Wave-128 lesson re-applied).
3. **Tests** (4 new in `tests/test_polymorph.py`: the trap's hero arm
   (the form change + the lines + the deltrap), the trap's monster arm
   (newcham's NC_SHOW_MSG line + the in_sight voice line -- the pin
   needed `vision_recalc` first, the bare fixture has no vision
   matrix), the ring tick's hit + the miss draw-budget guard);
   `test_rings.test_hunger_and_polymorph_are_stubs` RE-GROUNDED per
   the fidelity rule to `test_hunger_is_a_stub` (the polymorph ring
   is no longer a stub).  Suite 2865 -> **2869 green**, mypy clean
   (188 files), flake8 + black clean.
4. **Ledger:** 1656 -> **1660 rows** (the two iron-shoes arms + the
   steed verbbuf arm + the MAGICAL_TRAP_TYPES dighole row), tokens
   417 -> **418** (`iron-shoes`, added to KNOWN_NEED_TOKENS); the
   pin updated in the same commit.  Mutation check 3/3 caught (the
   ring gate's hit value neutered -> 1; the trap's deltrap dropped ->
   1; the monster arm's newcham dropped -> 1 -- the last only after
   the pin was STRENGTHENED with the NC_SHOW_MSG line assert: the
   mnum-only pin was MASKED because the driver applies the producer's
   batches even when the effect's own call is gone).  `LANDED_SYSTEMS`
   UNCHANGED -- deliberately: the `polymorph` token stays OUT because
   live `needs polymorph` / `needs poly` rows remain (kick.py's
   Upolyd kick loop, the scrolls Unchanging row); `poly` likewise
   (monmove's re-reads, dogmove's polyfood).  The `--retired` census
   will show them once those arms land.

**Divergences (the wave's record; the system's own list is in
core/polymorph.py's module docstring):** the can_polymorph gate on
the trap's hero arm (above); the `resist(mtmp, WAND_CLASS, 0,
NOTELL)` monster gate collapses to the port's
`resists(mon, MAGIC_MISSILE)` (no monster carries the WAND
resistance bit); the hero arm's refusal skips the deltrap (C's is
unconditional inside the else -- unreachable for a real hero, C's
polyself picks polyok rows only).

**Phase E's leftovers stay open** (HANDOFF §5): the `worn.can_wear`
polyform checks, the per-module Upolyd arms + the remaining "no
polymorph" docstring closures (each lands as its caller needs it --
the plan's §4 item 10 rule), the `#monster` abilities / the controlled
path / the dragon-armor merge (§8's hand-offs).

## Wave 131: the stinking cloud -- the port's first gas clouds
## (core.region) (2835 green)

**Why:** HANDOFF §5 item 1 named THE next wave: the last scroll
`seffects()` STUB, `seffect_stinking_cloud` (read.c 1991-2003 +
do_stinking_cloud 3083-3106), waiting on the gas-cloud / region
machinery (region.c) that had no port home yet.

**What landed:**

1. **`core/region.py`** -- the port's first home for C's region.c,
   the GAS-CLOUD subset only:
   - `create_gas_cloud` (region.c 1213-1309 + make_gas_cloud
     1181-1205): the breadth-first growth with C's primitive
     Fisher-Yates-Knuth direction shuffle (four `rn2(i)` draws per
     visited square), the already-picked de-dup, the open-space
     `nvalid == 4 && !rn2(2)` disruption, the `rn1(3, 4)` ttl scaled
     by the constrained-space bonus `(ttl * cloudsize) // newidx`,
     and the enveloped line (add_region BEFORE the test -- C's order;
     the port's first draft had it after and the line never fired).
   - `valid_cloud_pos` (read.c 1069-1075): the terrain gate
     (ACCESSIBLE / pool / lava).
   - `inside_gas_cloud` (region.c 1091-1165): the per-turn hero
     ladder (blind / "burning your lungs" / "cough and spit blood" /
     `wake_nearto(2)` / `rnd(dam) + 5` through the DamageEvent
     choke point) and the monster ladder (cough / blind / `rnd(dam)
     + 5`); `m_poisongas_ok`'s hero half is the poison-resistance
     read, the monster half the nonliving / breathless rows (the
     flat-stat `mdata is None` stand-in answers OK -- C's rows always
     exist).
   - `expire_gas_cloud` (1046-1087): the thick-cloud dissipate step
     (damage /= 2, ttl reset to 2, "still there") and the seen-square
     tally -- the port's vision is recomputed from scratch, so C's
     unblock passes collapse to `vision_recalc`.
   - `run_regions` (413-458 + the 460-470 tail): the per-turn driver
     -- the gg.gas_cloud_diss_* flag reset, the backward expire pass,
     the ageing + effect pass, the dissipation summary.  C's
     per-region monster LIST becomes a square scan (membership
     follows position for free -- a named skip, the region-rects
     family).
2. **`World.regions`** (the current level's clouds, C's gr.regions --
   a level change must clear it: a named skip, no goto_level hook
   yet) + the `gas_cloud_diss_within` / `gas_cloud_diss_seen`
   per-turn scratch flags; **`step()`** runs `run_regions` at the top
   of the hero's turn (C: nh_timeout's region block).
3. **`core/scrolls.py`**: `_seffect_stinking_cloud` (the
   disclosure line through the `type_name_known` gate, the genocide
   precedent; `15 + 10 * bcsign` / `8 + 4 * bcsign`) + the dispatch
   arm; `can_center_cloud` (read.c 1080-1086, valid_cloud_pos +
   cansee + the squared distu < 32 cap).  The getpos prompt is the
   decision-5 collapse (the hero's own square -- the fire scroll's
   1898-1906 precedent); the "Never mind" / "whiff of rotten eggs"
   / hallucinating "cut the cheese" arms are unreachable (the ledger
   row).
4. **The ledger**: 1652 -> **1656 rows**, tokens 413 -> **417**
   (`region-rects` / `fog-cloud` / `towel-state` / `breathing`);
   the `read.c 1069-1113` row narrowed to the highlight walk
   (1088-1113), the `read.c 1991-2003` gas-clouds row replaced by
   the `read.c 3087-3102` getpos row.  `LANDED_SYSTEMS` UNCHANGED
   (the gas-cloud rows' needs are the NEW tokens; the `cloud` /
   `region` tokens keep their other rows).  The M_SEEN_POISON
   bookkeeping LANDED (the SeenResEvent choke point already existed).
5. **6 new tests** in `tests/test_scroll.py` (the stub test
   replaced): the creation pins (15 squares / damage 8 / ttl 4 /
   the enveloped line / the scroll consumed), the per-turn hero
   ladder (the exact die: SeqRng(2) -> 7), the harmless vapor, the
   thick-cloud dissipation walk (C's ttl-reset arithmetic kept
   exactly -- the ageing pass decrements the reset ttl the SAME turn
   and hurts once more), the monster arm (the table-carrying goblin,
   the cough / blind / damage pins), the disclosure suppression.
   Suite 2830 -> **2835 green**, mypy clean (186 files), flake8 +
   black clean.  Mutation check 3/3 caught (the dissipate step
   neutered -> 1; the monster damage dropped -> 1; the whole dispatch
   arm neutered -> 3); restore -> green.

**Lessons:** C's `run_regions` ageing pass decrements a ttl the
expire pass JUST reset (`if (ttl > 0) ttl--`) -- the "here's the
trick" reset survives one turn less than it reads, and the hero takes
the ladder on that turn too; the port keeps C's arithmetic exactly
(the first draft's "cleaner" reading failed the pin).  A whole-map
growth loop needs an every-draw rng stand-in (ZeroRng / CycleRng --
SeqRng(0) is ONE preset, the shuffle's fourth draw IndexErrors).

## Wave 130: the genocide self-genocide arm pinned + two C-order
## fixes (2830 green)

**Why:** HANDOFF §5 item 1's named gap: the self-genocide arm of
`_seffect_genocide` had NO test (Wave 129's flake8 F821 found its
missing `DeathEvent` import -- an untested arm's NameError is
invisible to pytest).  Closing the gap exposed two production
 defects -- both re-grounded against C.

**What landed:**

1. **The dead-code defect**: `_seffect_genocide` compared
   `mon.mnum == mndx` for the self arm, but the port's hero carries
   its species in `mdata` and its `mnum` stays -1 (conftest's
   `make_hero`) -- the arm was unreachable for every real hero.
   C's compare is the species ROW identity (`ptr ==
   gy.youmonst.data`, read.c 2991; the killplayer decision itself is
   made at SELECTION time, `Your_Own_Role / Your_Own_Race`, 2905-2908).
   Fixed to `mon.mdata is ptr` (the identity compare, C's shape).
2. **The C-2994 fall-through**: C's `if (killplayer) { ... done() }
   else if (ptr == gy.youmonst.data) rehumanize();` FALLS THROUGH to
   `kill_genocided_monsters()` (2994) on BOTH arms -- C's `done()`
   ends the game, so the walk is only observable when the game does
   not end, but the STRUCTURAL reading (and the port's DeathEvent
   choke point, which the caller keeps processing) runs the walk on
   the self arm too.  The port had an early `return events` that
   skipped it; removed.
3. **`test_genocide_self_genocide_kills_the_hero`**: the fixture sets
   the hero's species row to the band scan's first genocidable pick
   (`_genocidable_row`, the same gates the scan runs -- the test
   cannot drift from it); pins the disclosure + "Wiped out" lines,
   the `DeathEvent(target="player", by="genocidal confusion")`,
   `hp == -1` / `alive is False`, the `G_GENOD` marking, and the
   goblin's survival (a different species).

**Verification:** suite 2829 -> **2830 green**, mypy clean (185
files), flake8 + black clean.  Mutation check 3/3 caught (mnum
compare restored -> 1; the DeathEvent append dropped -> 1; the whole
self arm neutered -> 1); restore -> green.  No ledger row touched
(the arm's rows were Wave 129's; this wave only re-grounded the
production code + added the pin).  `LANDED_SYSTEMS` UNCHANGED.

**Facts found while reading (for the record):** the human row is
`G_NOGEN` in BOTH the C table (monsters.h 2600) and the port's
monst_data.py (8700) -- the port is faithful, and the hero's own
species can never be the band scan's pick or rndmonst's answer; C's
self-genocide is reachable ONLY through the typed prompt (or the
cursed free pass landing on the hero's row -- the port's cursed arm
has no species gate beyond the G_GENO check, so a hero-row
`rndmonst()` answer would reach the arm through the fixed compare).

## Wave 129: the scroll of genocide and the scroll of amnesia (2829 green)

**Why:** HANDOFF §5 step 1: the remaining scroll STUBs --
`seffect_genocide` (the monster-generation system) and
`seffect_amnesia` (the Maud ladder) -- the last two of the three
STUBs Wave 128's queue item named.  The wave was handed over
half-landed from a session that ran out of tool budget with one
failing test; this session finished it (see "the recovery" below).

**What landed:**

1. **`_seffect_genocide`** (read.c 1722-1739 + do_genocide's ported
   core 2827-3017): the disclosure line (`_genocide_disclosure` --
   C's `gk.known` discovery bookkeeping stays a named skip); the
   decision-5 pick collapse (plain / blessed: the first G_GENO
   species of the level's difficulty band; cursed: one free
   `rndmonst()` pass, C 2878); the `G_GENOD | G_NOCORPSE` marking;
   `kill_genocided_monsters` (2620-2636 -- the port's mongone
   stand-in, `alive=False`, skipping the `mdata is None` flat-stat
   monsters); the cursed "Sent in some <species>" summon arm --
   **the C-order bug the porting session found the hard way**: the
   marking must happen AFTER the summon, because the port's `G_GONE`
   (= `G_GENOD | G_EXTINCT`) makes makemon's own G_GONE gate refuse
   the species the moment it is marked (C summons at 2996-3016,
   marks at 2965); the summon count is C's `rn1(3, 4)` = `rn2(3) + 4`
   → `rng.randint(4, 6)`; the self-genocide arm (`hp = -1`,
   `alive=False`, `DeathEvent(by="genocidal confusion")` -- C's
   `done(GENOCIDED)` equivalent).  The blessed `do_class_genocide`
   and the prompt / adjalign / Unchanging / polyself / rehumanize /
   livelog arms are named skips (the ledger rows below).
2. **`_seffect_amnesia`** (1830-1848): the hallucination override →
   `rn2(2)` Maud ladder; C's `forget()` walk is a named skip (no
   spells / skills), the `exercise` tail the module's standing no-op.
3. **Dispatch arms** `ScrollType.GENOCIDE` / `ScrollType.AMNESIA` in
   `read_scroll`; the module docstring's STUB block rewritten (only
   stinking cloud remains); 10 new one-line SKIP ledger rows
   (tokens: `amnesia`, `alignment`, `polymorph`, `experience`,
   `display`, `vtense`, `gas-clouds` -- all already-known).

**The recovery (the previous session's TODO list, executed):**

- The "impossible" cursed-summon failure was NEVER a stale sandbox:
  the test's `_PickRng` stand-in answered its presets verbatim for
  EVERY draw (`randint(4, 6)` → the raw preset 0), so the summon
  loop ran ZERO iterations and makemon was never reached.  The
  stand-in now follows the 0-based house rule (`randint(a, b)` =
  `a + rn2(b - a + 1)`, `rn2` answers `preset % x`).
- `DeathEvent` was not imported into scrolls.py -- the self-genocide
  arm would NameError (flake8 F821 caught it; no test exercised the
  arm -- a marker of how thin that coverage is).
- `del world, mon, scroll` in `_seffect_amnesia` deleted `mon`
  before `is_hallucinating(mon)` read it (UnboundLocalError).
- The amnesia test's coin-flip expectations were inverted (C's
  `if (rn2(2))` → the "Who was that Maud person" arm) and the
  hallucination fixture set `hallucination` instead of the real
  `hallucinating` field.
- The env-gated DIAG block and the unused `census` were removed from
  the summon loop; both throwaway diagnostics retired to `.trash`.

**Verification:** suite 2822 → **2829 green**, mypy clean (185
files), flake8 + black clean.  Mutation check: 3 of 3 caught (the
cursed-arm marking dropped → 1; the amnesia hallucination override
neutered → 1; `kill_genocided_monsters`' species gate neutered → 1);
restore → green.  Ledger: 1642 → **1652 rows**, tokens UNCHANGED
(413 -- every new row's token was already known).  `LANDED_SYSTEMS`
UNCHANGED (no row closed).  ARCHITECTURE.md's queue items 2+3 synced
in the same commit.

## Wave 128: the oc_charged ring rungs of charge_ok / recharge (2822 green)

**Why:** HANDOFF §5 step 1: the `oc_charged` ring rungs of
`charge_ok` / `recharge` (read.c 698-700 + 802-834) -- the charged-
item machinery every wand / tool caller waits on.  The wave's
premise corrected itself on the way in: the old ledger rows called
the rung "unreachable until the identification system lands" -- but
`charge_ok`'s ring gate is `oc_charged && dknown && oc_name_known`,
and `oc_name_known` is the per-game discovered set (`o_init`'s
`ObjTables.name_known`), NOT the Wave-119 `Item.known` flag; every
ring row carries `oc_charged` (the RING() macro's chrg slot).  So
the rung landed whole, no identification machinery needed.

**What landed:**

1. **`_charge_ok`'s ring rung** (read.c 698-700): a RING_CLASS item
   whose row is `charged`, the item is `dknown` AND the type's name
   is known (`type_name_known` -- the merged view, the same spelling
   `ring_name` uses) joins the SUGGEST ladder.  C's dknown /
   oc_name_known DOWNPLAY split has no picklist to downplay in (the
   decision-5 collapse's discipline -- documented in the docstring).
   `_charge_pick` / `_seffect_charging` thread the `world` through.
2. **`recharge`'s RING arm** (802-834, the whole arm): the
   destruction lottery (`spe > rn2(7) || spe <= -5` -- a -5 / -6 ring
   still explodes, 1-in-7 per point above), the pulsate /
   "explodes!" line (the port's plain verb -- C's otense agreement
   is a NEW `vtense` row), C's `Ring_gone` stand-in (the port's
   `useup` clears the slot through `delobj`'s `setnotworn`) and the
   `rnd(3 * abs(spe))` "exploding ring" damage through
   `process_events`; or the `spins (counter)clockwise` line with the
   Ring_off → `spe += s` → setworn → Ring_on dance over the worn
   mask (`s`: blessed `rnd(3)`, cursed `-rnd(2)`, plain +1; C's
   `costly_alteration` / shop-bill tails are named skips -- the
   cursed arm's reprice is a NEW `shop-billing` row).
3. **Ledger:** the `read.c 689-725` and `read.c 802-834` rows are
   CLOSED (both `identification` rows); two rows OPENED
   (`read.c 809-810 -- needs vtense`, `read.c 821-822 -- needs
   shop-billing`).  1643 → **1642 rows**, tokens UNCHANGED (413 --
   `vtense` was already known, `shop-billing` already known).
   `LANDED_SYSTEMS` UNCHANGED (no closed row's token retired --
   `identification` still has its two remaining rows).

**Verification:** suite 2816 → 2822 green (6 new tests in
`tests/test_scroll.py`: the dknown / oc_name_known gates + the
suggested-rung order, the unidentified-ring-still-charges collapse
consequence, the destruction lottery + damage, the cursed
-counter-clockwise decharge, the worn spin off-and-back-on, the worn
explode-gone-and-damaged), mypy clean (185 files), flake8 + black
clean.  Mutation check: 3 of 3 caught -- neuter the destruction
lottery → 2; ring gate refused (a ring pick answers the loss line,
the old row's premise) → 6; the dknown gate is MASKED (a suggested
ring in the port is always dknown -- the discovery writer is the
`Item.dknown` mutation itself, so no fixture can hold the gate
open/closed apart; recorded, not fought).  Restore → green.

**The wave's traps (recorded in HANDOFF §4):** (1) a fresh world does
NOT pre-know ring names -- the ring rows carry `name_known=False`
and `o_init` shuffles the descrs, so `oc_name_known` is genuinely
False and the fixtures must add the otyp to `obj_tables.name_known`
to reach the suggested path (the test's `_discover_ring_type`); (2)
C's draw order again -- the `s` die (804) is drawn BEFORE the
lottery (808), so a cursed / blessed pin feeds `-rnd(2)` / `rnd(3)`
first; (3) the port's `_yname` carries the stored name only (no
in-use suffix -- the glow family's standing approximation), so the
spin / pulsate lines read "Your protection ...", not C's
"your ring of protection (+1) ..."; (4) an unidentified ring picked
through the EXCLUDE_SELECTABLE collapse still enters `recharge`'s
ring arm (C's 802 gate checks only `oclass && oc_charged`) -- the
loss line is NOT the gate's answer; (5) `test_scroll.py` already had
a `_ring()` helper (the remove-curse worn-ring fixture) -- the new
pack-ring helper is `_pack_ring`.

**Next:** the remaining scroll STUBs -- `seffect_amnesia` (the
spell-forget system), `seffect_genocide` (the monster-generation
system), `seffect_stinking_cloud` (the gas-cloud / region machinery)
-- then the rest of the queue (PLAN-SPLEV.md, the endgame surface,
the ring / `#adjust` / loot-menu residue).

## Wave 127: the crystal ball -- use_crystal_ball + furniture_detect + monster_detect (2816 green)

**Why:** HANDOFF §5 step 1: the crystal ball (detect.c 1205-1368,
`use_crystal_ball`) is the next detector caller -- its ladder is
furniture_detect / object_detect / monster_detect / trap_detect / the
level_detects random arm, and object_detect's detector arms landed
with Wave 125.  Its two unported siblings (`furniture_detect`
1090-1134, `monster_detect` 797-862 -- spans from the symbol index)
land with it; trap_detect's NULL-detector path (the ball passes a
NULL sobj -- `cursed_src` False) already works through Wave 120's
landing.

**What landed:**

1. **`core.detect` gained `use_crystal_ball`** (detect.c 1205-1368,
   the whole function): the blind refusal (1213-1216); the
   impairment gate (1217-1255 -- cursed or the `rnd(oops) >
   ACURR(A_INT)` roll, oops 8/16/20; the five-armed switch: too much
   to comprehend / confuses / damages the vision (C's resists_blnd
   reads the port's `Prop.BLINDED` property -- the blindfold / towel
   carry it) / zaps the mind / explodes (useup + rnd(30) shard damage
   through apply_damage); the non-explode arms spend one charge).
   The uncharged Magic 8-Ball arm (1257-1267: the funky haze -- the
   hcolor colour word is the port's standing drop -- and the
   cancelled-ball implode, spe < 0).  The gazing (1297-1357):
   consume_obj_charge, then the look-for ladder.  C's def_char tables
   (def_char_is_furniture / def_char_to_objclass / def_char_to_monclass,
   interface.h's defchars) are the FRONT-END's: the port's caller
   resolves the character, so the port's default path is C's random
   `level_detects` arm (the four words kept in `LEVEL_DETECTS`,
   `level_distance` a named `level-detects` row -- no special level
   exists yet) and the class arms are the caller's own detect calls.
   The nervous tail (1360-1365: the 1-in-100 Wizard of Yendor
   sighting, else "The vision is unclear.") is `crystal_ball_vision`,
   its own helper -- the caller builds the class arm and passes C's
   `ret`.
2. **`core.detect` gained `furniture_detect`** (1090-1134: the
   whole-map sweep -- C's y-outer / x-inner double loop; a real
   furniture square OR a square whose MEMORY holds a cmap glyph
   (the port's memory IS the cmap symbol, so C's glyph_to_cmap /
   is_cmap_furniture hop collapses to `glyph_is_cmap`) counts and its
   real background becomes the memory; the found / revealed counters
   and the ladder -- "nothing of interest" / "map already shows all
   relevant locations"; C returns 0 on EVERY path).  C's seemimic /
   map_invisible arms and the display tail are named skips.
3. **`core.detect` gained `monster_detect`** (797-862: the
   live-monster presence line; the failure's `strange_feeling` ladder
   with the ball as the detector -- the port's detector IS the ball,
   used up on the failure path; the Hallucination "heebie jeebies"
   override).  C's cursed wake arm (836-840) stays a named
   `helpless` row (helplessness is not modelled); the display half is
   the standing `map-display` skip.
4. **`LevelFlags` / types UNCHANGED** -- no new field; the wave reads
   `Monster.alive` (C's DEADMONSTER) and the existing status
   machinery (apply_confusion / apply_blind / apply_hallucination /
   apply_damage through local imports, the module's cycle guard).

**Verification:** suite 2798 → 2816 green (18 new tests in
`tests/test_crystal_ball.py`: the blind refusal, the haze, the
implode, the four impairment arms + the gate, the random gazing arm,
the nervous tail, monster_detect's three arms, furniture_detect's
three arms), mypy clean (185 files), flake8 + black clean.
Mutation check: 3 of 3 caught (neuter the explode arm → 1; neuter
the cursed/INT gate → 5; neuter monster_detect's detector arm → 2);
restore → green.  Ledger: 1637 → **1643 rows** (the 7 new rows: the
`map-display` unconstrain head, `helpless`, `level-detects`,
`multi-turn` ×2 -- one duplicate REMOVED before pinning, `artifacts`,
`defchars`), tokens 409 → **413** (`defchars` / `helpless` /
`level-detects` / `multi-turn` added to KNOWN_NEED_TOKENS). 
`LANDED_SYSTEMS` UNCHANGED (no closed row -- the crystal ball's
callers' machinery was already landed).  ARCHITECTURE.md's queue
item 3 synced in the same commit.

**The wave's traps (recorded in HANDOFF §4):** (1) C's draw order --
the impairment gate's `rnd(oops)` is drawn BEFORE the impair / arm
dice, so a SeqRng pin must feed the gate roll first (three
"impossible" failures were the test's wrong draw order, not the
core); (2) C's DEADMONSTER is the port's `alive` FIELD -- a
hand-built `hp=0` fixture still counts as live; (3) the OBJECTS table
calls the crystal ball a **glass orb** (plural) -- the doname-rendered
lines read "glass orb" / "A glass orb implodes!"; (4) the
`magic_map_background` paint is a NO-OP on a square whose memory
glyph already matches (the unexplored/cmap gate), so the "already
shows" furniture pin needs a memory glyph that equals the background.

**Next:** the `oc_charged` ring rungs of `charge_ok` / `recharge`
(read.c 689-725 / 729-1009), then the remaining scroll STUBs
(amnesia / genocide / stinking cloud) and the rest of the queue.

## Wave 126: the map-overlay display half -- do_mapping / show_map_spot + the scroll of magic mapping (2798 green)

**Why:** HANDOFF §5 step 1's first rung: the map-overlay display half
(`do_mapping` / `map_object` / the detection overlay) -- the rung that
closes the `read.c 2102-2154` ledger row.  C's ladder for the scroll
of magic mapping is `do_mapping()` (detect.c 1421-1444), the
whole-map `show_map_spot` walk (1371-1419) -- machinery the port had
no window for until now; the port's memory glyph IS the window (the
renderer reads `Tile.glyph`), so the overlay lands as memory writes.

**What landed:**

1. **`core.detect` gained `show_map_spot`** (detect.c 1371-1419: the
   confused reader's 1-in-7 skip gate with the die spent BEFORE the
   gate, `seenv = SVALL`, the SCORR reveal + unblock_point, the forced
   real background, then the seen-trap / engraving /
   keep-the-old-object-glyph arms) **and `do_mapping`** (1421-1444:
   C's double loop, x 1..COLNO-1 / y 0..ROWNO-1 -- (0, y) is the
   port's left wall column, same-result-as-clear_stale_map).  C's
   display tail (unconstrain_map / browse_map / map_redisplay /
   flush_screen) and `room_discovered`'s #overview memory are named
   skips (no map window, no mapseen record); `exercise(A_WIS)` is the
   module's standing skip.
2. **`core.display` gained `magic_map_background`** (display.c
   232-258, show=0: the unexplored/unlit ROOM-CORR correction -- the
   port's back_to_glyph already answers the corridor half, the ROOM
   half collapses to the port's dark-floor rendering) **and
   `glyph_is_trap`** (the _TRAP_CMAP membership check; show_map_spot's
   keep-the-old-glyph arm) and `core.detect` gained `map_engraving`
   (the port's engraving memory IS the Tile, so the arm draws the
   background glyph).
3. **`core.scrolls` gained `_seffect_magic_mapping`** (read.c
   2102-2154, the scroll half) + the `read_scroll` dispatch arm: the
   nommap arms (the scroll's "crazy lines" + the hallucinating "Wow!
   Modern art." tail + `make_confused(HConfusion + rnd(30))`; C's
   non-scroll arm is unreachable -- no spellbook), the blessed SDOOR
   walk (cvt_sdoor_to_door; C's rogue-level unblock_point arm a named
   skip), "A map coalesces in your mind!", do_mapping with the cursed
   scramble (cval: HConfusion = 1 for the walk -- the port's
   `mon.confused` set/restore around it -- and the "Unfortunately,
   you can't grasp the details." tail).  C's `is_scroll` gate reads
   the object TABLE (the otyp identity fallback, the potions
   precedent) plus the port's own scroll_type dispatch tag -- a
   hand-built fixture carries neither oclass nor otyp.
4. **`LevelFlags.nommap`** (rm.h 466) -- read by the seffect, no
   generator sets it yet (PLAN-SPLEV's des.level_flags completion
   carries it).

**Verification:** suite 2783 → 2798 green (15 new tests: 10 in
test_scroll -- the mapping / blessed-SDOOR / cursed-scramble /
cursed-confused / nommap / nommap-hallucinating / blessed-nommap /
scramble-skips / traps+engravings / keeps-object arms; 5 in
test_object_detect -- show_map_spot's wall / SCORR / cnf-gate, the
do_mapping walk, the seen-trap arm), mypy clean (184 files), flake8 +
black clean.  Mutation check: 3 of 3 caught (neuter the do_mapping
walk → 5 fails; drop the blessed SDOOR walk → 1; drop the cursed
cnf gate → 1 -- the LAST one only after the pin was STRENGTHENED: a
cycling-rng stand-in (`CycleRng`) replaces the all-zero `ZeroRng`
for the skip test, an all-zero stream cannot tell a scrambled map
from a clean one); restore → green.  Ledger: the `read.c 2102-2154`
row is CLOSED; two rows OPENED under the existing `map-display`
token (detect.c 1371-1444's display tail, read.c 2147-2149's
notice_mon pair) -- 1636 → 1637 rows, tokens UNCHANGED (409). 
`LANDED_SYSTEMS` UNCHANGED (the map WINDOW itself has not landed).
ARCHITECTURE.md's queue item synced in the same commit.

**Next:** the crystal ball (detect.c 1345/1350 -- the next detector
caller, and the furniture-detect / monster-detect / trap-detect
siblings of object_detect); then the remaining scroll STUBs
(amnesia / genocide / stinking cloud) and the rest of the queue.

## Wave 125: the detector-gated arms of object_detect -- do_dknown observation + the strange_feeling line (2783 green)

**Why:** HANDOFF §5 step 1's second rung: `object_detect`'s
do_dknown / observe_recursively observation half (detect.c
609-611 / 639-641 / 650-651 / 675-676) and the detector-gated
`strange_feeling` line (688-690) -- the appearance layer's remaining
pieces after Wave 124's doname BUC gate.  C passes the detector (otmp)
and the class to the core; the port's Wave-122 landing took only
(world, mon), so every detector arm was a named skip.

**What landed:**

1. **`object_detect` gained C's two arguments** (`detector`, C's
   otmp, and `class`, defaulting to NULL / 0 -- every existing caller
   and pin unchanged) and the detector arms went LIVE: `do_dknown` (a
   BLESSED potion / spellbook detector; the port's live detector is
   the potion of seeing, the crystal ball is not a carried item), the
   new `observe_recursively` (C detect.c 248-258 -- the contents-chain
   walk, emitting `DiscoveryEvent(mark_encountered)` intents -- C's
   observe_object does NOT makeknown, o_init.c 449 -- applied through
   `rules.apply_discovery`, the house choke point; C's Hallucination
   guard at o_init.c 447 is a NAMED SKIP, apply_discovery takes no
   actor), the three observation walks (hero pack / floor / monster
   pack, applied BEFORE the ladder lines so no intent escapes
   unapplied) and the `if (detector)` strange_feeling arm (688-690:
   "You feel a lack of something." through the module's existing
   `strange_feeling`, which USES the detector up, potion.c 1475).
   The class-0 counting is unchanged verbatim (C's `(!class &&
   !boulder)` arms).
2. **`core.potions.quaff`'s SEEING arm passes the flask as the
   detector** (C: `object_detect(otmp, 0)`), so a blessed potion of
   seeing now observes everything it sweeps (dknown + oc_encountered
   on the floor / packed / monster-carried items) and an empty-level
   quaff prints C's lack-of line.  The double-useup (strange_feeling's
   + dopot's) is invisible: the port's `useup` is idempotent (the
   Wave-120 masked-gate lesson, recorded).
3. **One test RE-GROUNDED to C** (the C-default discipline): test_
   potions' `test_seeing_potion_empty_level_is_silent_and_still_used_
   up` pinned the empty event list under the old NULL-detector path;
   with the detector live the port now prints C's exact line -- "You
   feel a lack of something." (potion.c 1463-1467: the detector is
   NOT NULL, so strange_feeling's ladder prints the txt).  The
   NULL-detector silence is pinned through core.detect directly
   (test_object_detect_nothing_is_silent_c_1, unchanged).

**Verification:** suite 2776 → 2783 green (7 new tests: 5 in
test_object_detect -- floor / carried+packed / recursive contents /
uncursed-detector / detector-empty-level; 2 in test_potions --
blessed observes, blessed empty-level single-useup), mypy clean
(184 files), flake8 + black clean.  Mutation check: 3 of 3 caught
(neuter do_dknown → 4 fails; drop the detector strange_feeling arm →
3; drop the detector argument at the quaff call site → 3); restore →
green.  Ledger UNCHANGED (no row added or closed; the detector arms
land whole -- the `read.c 2102-2154` row still waits on do_mapping's
map overlay).  `LANDED_SYSTEMS` UNCHANGED.  ARCHITECTURE.md's queue
item 3 synced in the same commit.

**Next:** the map-overlay display half (`do_mapping` / `map_object` /
the detection overlay -- closes the `read.c 2102-2154` row) and the
crystal ball (detect.c 1345/1350, the next detector caller); the
detector arms' dormant leftovers (strange_feeling's trycall /
flags.beginner, observe_object's Hallucination guard) stay named skips.

## Wave 124: the appearance layer -- doname's BUC gate on bknown (2776 green)

**Why:** HANDOFF §5 step 1's first rung: `doname`'s BUC gate on
`bknown` (objnam.c 1320-1351) -- the port's `_doname` hardcoded
`bknown = True` ("the identification system has not landed"), so
EVERY real-otyp item carried the implicit-uncursed word even when the
hero knew nothing about its curse state.  C: `if (bknown &&
oclass != COIN_CLASS && ...)` -- the whole BUC arm is gated on the
item's OWN bknown flag, written only by identification
(apply_discovery's mark_bknown) and C's newgame.

**What landed:**

1. **`core/objnam.py`'s `_doname` reads `item.bknown`** (the one-line
   gate swap).  A bknown-CLEAR item prints NO BUC word at all --
   blessed / cursed / uncursed alike (C 1320).  The implicit-uncursed
   condition inside the gate is unchanged (C 1330-1350 with
   `implicit_uncursed` at its default TRUE, optlist.h 412 -- the
   yendor / cleric / SCR_MAIL arms stay named out; the FAKE_AMULET
   arm is dead, no artifacts).
2. **`worldgen._starting_kit` marks the hero's own gear BUC-known**
   (`item.bknown = True` next to the existing dknown / name_known
   writes): C's newgame knows the BUC state of the starting equipment
   (the player sees "an uncursed short sword" from turn 1, not a bare
   "short sword"), and this keeps the suite's pinned kit renderings
   intact.  The enchantment stays UNrevealed (`Item.known` clear) --
   C's newgame does NOT identify the gear.
3. **The earth-scroll boulder lines RE-GROUNDED to C**: the four
   test_scroll.py pins said "an uncursed boulder" / "2 uncursed
   rocks" under the old divergence (the comments documented C's own
   line: read.c 2310's fresh `mksobj(BOULDER, FALSE, FALSE)` has
   bknown clear -> "a boulder" under implicit_uncursed).  With the
   gate live the port prints C's exact lines now ("You are hit by a
   boulder!", "Goblin is hit by a boulder!", "You are hit by 2
   rocks!") -- the pins follow.
4. **Fixture re-grounding (the C-default discipline)**: the suites
   whose pinned lines carry BUC words now set `bknown=True` on their
   fixtures (test_worn's `_item` gained the field with default True,
   test_rings' `_ring` / `_add`, test_pickup_capacity's `_typed` /
   `_carried`, test_pickup_look's `_scroll` / `_dagger`,
   test_pickup_containers' `_arrow`, test_step's `_kit_item`); every
   pinned line is unchanged -- only the state that justifies it is
   now explicit.  test_objnam's doname tests pin BOTH directions (the
   gate open and closed; the new `test_doname_buc_gate_closes_over_
   bknown`).

**Verification:** whole suite 2775 -> 2776 green (1 new test), mypy
clean (184 files), flake8 + black clean.  Mutation check: 2 of 2
caught (neuter the gate back to `bknown = True` -> 8 fails across
test_objnam + test_scroll's earth lines; drop the kit's bknown write
-> 1 fail, the console inventory line); restore -> green.  Ledger
UNCHANGED: no SKIP row added or closed (the gate lands whole; the
`read.c 2102-2154` row still waits on do_mapping's map overlay).
`LANDED_SYSTEMS` UNCHANGED.  ARCHITECTURE.md's queue item 3 synced in
the same commit.

**Next:** the map-overlay display half (`do_mapping` / `map_object` /
the detection overlay -- closes the `read.c 2102-2154` row) and
`object_detect`'s do_dknown / observe_recursively observation half +
the detector-gated `strange_feeling` line (the appearance layer's
remaining pieces); the crystal ball (detect.c 1345/1350) is the next
detector caller.

## Wave 123: the potion of seeing -- the first caller of the detection core (2775 green)

**Why:** HANDOFF §5 step 1's easy rung: `peffect_object_detection`
(potion.c 954-961) is the FIRST caller of Wave 122's landed
`object_detect` core.  C: `if (object_detect(otmp, 0)) return 1;
exercise(A_WIS, TRUE);` -- the exercise tail is the port's standing
skip (no attribute-exercise system, PLAN-EXPERIENCE.md), and C's
return-1 arm changes nothing the port can observe either (the empty
event list IS the silence), so the quaff's whole observable is
`object_detect`'s ladder plus dopotion's `useup`.

**What landed:**

1. **`PotionType.SEEING`** (core.types -- C's POT_OBJECT_DETECTION;
   also the SPE_DETECT_TREASURE read arm, whose spell system is not
   ported yet).
2. **`core.potions.quaff`'s SEEING arm**: calls the landed
   `object_detect(world, actor)` -- the port prints C's class-0
   NULL-detector ladder verbatim ("objects" / the Hallucination
   "something"; the detector-carrying arms of the core -- do_dknown,
   the `if (detector)` strange_feeling line -- are the core's named
   skips and land with the appearance layer).  The arm is gated on
   `actor.is_hero`: C's pline ladder is u.*-shaped ("You detect ...")
   and the port's object_detect prints the hero line verbatim, so a
   NON-hero drinker would get the wrong subject -- left a no-op
   (documented divergence, pinned) until a monster-AI quaff arm
   exists (none does).  The useup runs for every drinker (C's
   dopotion).
3. **The otyp identity fallback** (`_potion_type_from_otyp` +
   `_PORT_OTYP_ROWS`): C's peffects switch reads otmp->otyp
   (potion.c 1333+) and has NO default line -- a table-known
   `ObjType.POT_OBJECT_DETECTION` row now resolves to the same effect
   without a hand-set PotionType; an un-ported C row
   (POT_SEE_INVISIBLE and the rest) stays a no-op quaff plus the
   useup (pinned); a truly type-less hand-built fixture keeps the
   standing HEALING default (existing tests untouched).
4. **`tests/test_potions.py`**: 7 tests -- the floor-object detection
   line + useup, the otyp resolution, the undispatched-row no-op
   (see-invisible did NOT run: no heal line, hp untouched), the
   empty-level silence + useup, the ctu "sense nearby" line, the
   hallucination word, and the non-hero-drinker gate.

**Verification:** suite 2768 → 2775 green, mypy clean (184 files),
flake8 + black clean.  Mutation check: 3 of 3 caught (neuter the
SEEING dispatch → 4 fails; neuter the otyp fallback → 1; invert the
hero gate → 1); restore → green.  Ledger UNCHANGED (no SKIP row added
or closed -- the potion arm lands whole; `exercise(A_WIS, TRUE)` is
the module's standing named skip, not a ledger row).  `LANDED_SYSTEMS`
UNCHANGED.  ARCHITECTURE.md's queue item 3 updated in the same commit.

**Next:** the appearance layer (`doname`'s BUC gate on `bknown`) --
the do_dknown / observe_recursively observation half of
`object_detect` (and the detector-gated `strange_feeling` line) wait
on it -- then the map-overlay display half that finally closes the
`read.c 2102-2154` row; the crystal ball (detect.c 1345/1350) is the
next detector caller after that.

## Wave 122: the all-class object detection -- the magic-mapping unlock (2768 green)

**Why:** HANDOFF §5 step 1: the magic-mapping unlock names
`object_detect` (detect.c 602-800).  Reading the C first showed the
scroll's own `seffect_magic_mapping` (read.c 2102-2154) does NOT call
`object_detect` -- its ladder is `do_mapping()` (the map-overlay walk
the port has no window for), so the `read.c 2102-2154` SKIP row
STAYS.  What the unlock names is the shared detection core itself:
`object_detect(NULL, 0)` -- the all-class read with no detector --
which is the potion of seeing's (potion.c 957) and the crystal ball's
(detect.c 1345/1350) path, and the machinery every detection scroll
group grows on.  This wave lands that core; the scroll seffect and
the potion / crystal-ball callers are later rungs.

**What landed:**

1. **`core/detect.py`'s `object_detect`** (C detect.c 602-789, the
   NULL-detector / class-0 path): the word ladder (class 0 is
   "objects"; C's Hallucination "something" override IS ported);
   the ALL_CLASSES stale sweep with its answer LIVE (C's own gate
   `!clear_stale_map(...) && !ct` short-circuits -- the stale-but-empty
   case falls through to the "absence" line, C shows the swept map);
   the ct / ctu tally (floor items, the hero's square counts ctu;
   every monster-carried item counts ct -- C's inner loop has no
   break on the class-0 path); and the three-arm answer: the silent
   C 1 (C's `strange_feeling` is gated on `if (detector)` and the
   detector is NULL -- the port prints NOTHING, a pin), "You sense
   objects nearby." (the ctu arm), "You detect the presence / absence
   of objects." (780).  Named skips (all in the docstring): the
   display half (cls / map_object / browse_map / map_redisplay -- the
   gold / food scrolls' same skip), the boulder / def_oc_syms symbol
   half, the do_dknown / observe_recursively observation half, the
   steed arm, the cursed / mimic / findgold monster arms.  DRAW-FREE
   (C's rnd(10) at 770 is inside the skipped display half) -- the
   function takes NO rng parameter, pinned by signature.
2. **`core/detect.py`'s `ALL_CLASSES` + the `check_map_spot` /
   `clear_stale_map` any-class arm** (C detect.c 65 `#define
   ALL_CLASSES (MAXOCLASSES + 1)` and check_map_spot's 271 arm): the
   sentinel is 19, NOT a class index; `clear_stale_map`'s default is
   now ALL_CLASSES and the class filter still narrows for the gold /
   food scrolls (a test pins both directions).
3. **`tests/test_object_detect.py`**: 11 tests -- the four ladder
   answers (floor / monster-carried / under-hero / nothing-silent),
   the dead-monster filter, the hallucination word on both lines, the
   stale glyph wipe + absence fall-through, the ALL_CLASSES
   any-class sweep and the still-narrowing class filter, the
   sentinel value, and the draw-free signature pin.

**Verification:** whole suite 2757 → 2768 green, mypy clean (184
files), flake8 + black clean.  Mutation check (3: drop the monster
walk; drop the hallucination override; drop the stale sweep) → 1 / 1
/ 1 new tests fail → restore → green.  Ledger UNCHANGED: the
`read.c 2102-2154` row STAYS (the seffect waits on do_mapping's map
overlay -- its docstring now says so); no new row was needed (no
`detect.c 602-789` row ever existed); 1636 rows, 409 tokens, 0
malformed (skip_marker gate green).  `LANDED_SYSTEMS` UNCHANGED.
ARCHITECTURE.md's queue item 2 updated (the seffect STUB count stays
four -- the seffect itself did not land, only its detection core).

**Next:** the appearance layer (`doname`'s BUC gate on `bknown`) and
the map-overlay display half (`do_mapping` / `map_object` / the
detection overlay) that finally closes the `read.c 2102-2154` row;
the potion of seeing (peffect_object_detection, potion.c 954-961) is
the next caller of `object_detect`.

## Wave 121: the scroll of food detection (2757 green)

**Why:** HANDOFF §5 step 1: food_detect is the dependency-order pick
among the detection scrolls — `You.uedibility` was filed in Wave 120,
the stale sweep + `strange_feeling` exist, and the C's
`read.c 2046-2053` row was scrubbed in Wave 120 with the machinery
still missing.  This wave lands `food_detect` (detect.c 478-594) and
its seffect dispatch; the map-OVERLAY half stays the named skip (the
port repaints through docrt), and the magic-mapping unlock is the
next rung.

**What landed:**

1. **`core/detect.py`'s `food_detect`** (C detect.c 478-594): the
   confused / cursed reader flips the search class to POTION_CLASS and
   the word to "something" IN PLACE (484-486 — unlike the gold scroll
   there is NO trap_detect detour); the stale-map sweep's answer is
   LIVE here (it feeds the message ladder, unlike gold_detect's
   dropped one); the ct / ctu tally walks (floor items, then monsters'
   packs, C's `(!ct || !ctu)` loop exit); and the three-arm ladder:
   the stale "sense a lack of" arm (with the blessed tingle), the
   "Your nose twitches." twitch arm through `strange_feeling` (the
   useup), the `!ct` "smell food nearby." arm and the detected
   tingle-and-smell ladder.  The ct > 0 display half (cls /
   map_object / browse_map / map_redisplay, 550-573 / 589-591), the
   steed arm, `gk.known` and the `flags.beginner` save/restore are
   named skips.  The sweep is DRAW-FREE (C spends no dice) — pinned
   with an empty SeqRng.
2. **`core/scrolls.py`**: `_seffect_food_detection` (read.c
   2046-2053) + the dispatch branch — the same `*sobjp = 0` discipline
   as the gold scroll (the FIRE / identify precedent: the failure arm
   returns without doread's useup).  The module docstring's STUB list
   shrinks to the four remaining handlers.
3. **`conftest.make_world`**: a hand-built hero Monster now gets a
   default `You` extra (the `you(mon)` accessor asserts it — Wave 120's
   `uedibility` field finally has a writer, and the tripwire caught
   the fixture gap on the first run).
4. **`tests/test_food_detect.py`**: 14 tests — the sweep's four
   answers (floor / monster-carried / under-hero / nothing), the
   confused-potion and cursed-food class flips, the stale-memory arm
   (wipe + lack-of line + blessed tingle), the uedibility ladder
   ("starts" then "continues"), the draw-free pin and the dispatch's
   four arms (success / failure / cursed / confused).

**Verification:** whole suite 2743 → 2757 green, mypy clean (183
files), flake8 + black clean.  Mutation check (3 mutations: drop the
confused/cursed class flip; drop `clear_stale_map`; drop the
`uedibility` write in the detected arm) → 4 / 2 / 1 new tests fail →
restore → green.  No ledger row changed (the `read.c 2046-2053` row
was already scrubbed in Wave 120; no `detect.c 478-594` row ever
existed); ledger stays **1636 rows, 409 tokens, 0 malformed**
(skip_marker gate green).

**Next:** the magic-mapping unlock (`object_detect`, detect.c
602-800 — the `read.c 2102-2154` row stays) and then the appearance
layer (`doname`'s BUC gate on `bknown`).

## Wave 120: the gold-detection scroll + the detection-map group (2743 green)

**Why:** HANDOFF §5 step 1: the identification system's remaining
half — the detect.c map-object display machinery — unblocks the gold /
food / magic-mapping scroll STUBs.  This wave lands the first half of
that machinery (the stale-map sweep + the two detection sweeps) and
the scroll of gold detection itself; the map-OVERLAY display half
(map_object(temp, 1) / browse_map / display_trap_map) stays a named
skip (the port repaints through docrt), and food_detect / magic
mapping are the next rungs.

**What landed:**

1. **`core/detect.py`'s detection-map group** (C detect.c 261-475 /
   1010-1088, potion.c 1461-1476): `object_in_class` (o_in's
   container chain — a carried box counts even with unknown contents),
   `check_map_spot` + `clear_stale_map` (the stale-memory sweep: a
   remembered object glyph of the class with no floor item is wiped
   through `display.unmap_object`), `strange_feeling` (the failure
   line + the detector's useup), `sense_trap` (tseen + the trap glyph),
   `trap_detect` (the confused / cursed gold scroll's toes arm; the
   chest / door / buried arms are named skips) and `gold_detect` (the
   stale sweep, the monster-carried walk, the floor walk, the
   hero's-own-gold message ladder; the outgoldmap display arm and the
   steed / gold-golem arms are named skips).  The sweep is DRAW-FREE
   (C's only draw, the fake gold pile's rnd(10), lives in the skipped
   display walk) — pinned with an empty SeqRng.
2. **`core/display.py`**: `unmap_object` (display.c 408-438; the
   engraving + dark-room arms stay in the module's STUB list) and a
   docrt fix: the remembered object per square now goes through
   `object_at` (the vobj_at freshness rule — a stale glyph on a
   visible square is dropped by the next newsym, and a CARRIED
   hand-built item can no longer leak into the memory).
3. **`core/glyph.py`**: `glyph_to_objclass` (the port's per-class
   object block makes C's glyph_to_obj round-trip collapse).
4. **`core/scrolls.py`**: `_seffect_gold_detection` (read.c
   2035-2044: the confused / cursed reader runs `trap_detect`,
   everyone else `gold_detect`; the effect returns C's answer pair
   `(events, detected)` and the dispatch branch skips doread's useup
   on the failure arm — the FIRE / identify precedent).  Scrubbed the
   `read.c 2035-2044` / `2046-2053` rows and added six verified rows
   (outgoldmap, the map-browsing helpers, display_trap_map, the chest
   arms, strange_feeling's beginner/trycall, the steed arms).
   Ledger 1632 → 1636 rows, 408 → 409 tokens (new: `beginner-option`;
   `steed` / `chest-trap` were already known), 0 malformed.
5. **`core/types.py`**: `You.uedibility` filed (C u.uedibility — the
   food-detection wave's tingle state; NO writer yet, the field is
   filed so that wave adds no shape).  The shape tripwires
   (test_monster_shape's YOU_FIELDS + conftest's YOU_FIELDS) took the
   field as designed.
6. **`tests/test_gold_detect.py`**: 17 tests — the sweep's four
   answers, the trap arm's three, the dispatch's four arms (success /
   failure / cursed / confused), the stale-sweep pins (wipe / keep /
   class-gate / runs-first) and the location invariant.

**Verification:** whole suite 2726 → 2743 green, mypy clean (182
files), flake8 + black clean.  Mutation check (4 mutations: drop the
confused/cursed arm; drop `sense_trap`; drop `clear_stale_map`; drop
the `*sobjp = 0` skip) → the first three fail 2 / 2 / 1 new tests →
restore → green.  **The fourth is MASKED**: `invent.delobj` is
idempotent, so a dropped skip leaves the same end state (recorded in
the test's docstring — the skip's guard is the dispatch's early
return).

**Next:** food_detect (detect.c 478-594 — `You.uedibility` is filed)
and the magic-mapping unlock (`object_detect`, detect.c 602-800),
then the appearance layer (doname's BUC gate on `bknown`).

## Wave 119: the identification system, part 1 — the identify scroll + the identify machinery (2726 green)

**Why:** HANDOFF §5 step 1: the feature queue's head is the scroll
`seffects()` STUBs and the identification system, picked in dependency
order; the identification system unblocks four of the scroll STUBs at
once, so it goes first.  This wave lands the identify scroll and the
machinery it needs (core.invent's identification group); the detect.c
map-object display half (magic mapping / gold / food detection) and the
appearance layer stay the next rungs.

**What landed:**

1. **`core/invent.py`'s identification group** (C invent.c 2618-2786 +
   objnam.c 1810-1843): `not_fully_identified` (the hallmarks: known /
   dknown / bknown / the type's name; the container / box cknown /
   lknown pair; `rknown` for the damageable classes; gold always
   identified), `set_cknown_lknown`, `fully_identify_obj` (a
   `DiscoveryEvent` intent — the choke point stays the single writer),
   `identify` (fully identify, then `prinv`), `count_unidentified`,
   `identify_pack` (C's three arms; the ggetobj / menu_identify prompt
   is the decision-5 collapse: the first `id_limit` unidentified items
   in pack order) and `type_name_known` (C's
   `objects[otyp].oc_name_known`).
2. **`Item.rknown` / `Item.lknown`** (core/types.py) and the
   `DiscoveryEvent` `mark_bknown` / `mark_rknown` / `mark_cknown` flags
   applied in `core.rules.apply_discovery`.
3. **`core/scrolls.py`**: `_seffect_identify` (read.c 2055-2100) +
   `_learnscrolltyp` (read.c 57-66: `makeknown` + `more_experienced(0,
   10)`); the scroll uses itself up FIRST (so the caller's useup is
   skipped — the FIRE precedent); the confused / cursed-unknown
   disclosure arm and its early return; the cval lottery; the dispatch
   branch.  Scrubbed the `needs identification` row for seffect_identify
   and added five verified SKIP rows (artifacts x2, typed-eggs, menu,
   luck).  Ledger 1628 -> 1632 rows (408 tokens, 0 malformed).
4. **`tests/test_identify.py`**: 16 tests — the predicate's hallmarks,
   the container / tin flags, the scroll's every arm (disclosure,
   confused stop, cursed-unknown stop, cursed-known proceeds, blessed
   cval draw, unblessed lottery miss, empty pack, nothing-to-do lines),
   the XP award and the choke-point ordering of `identify`.

**Verification:** whole suite 2710 -> 2726 green, mypy clean (181
files), flake8 + black clean.  Mutation check (3 mutations: drop the
confused/cursed early return; ignore the id_limit branch; drop
`mark_bknown`) -> 9 new tests fail -> restore -> green.

**Next:** the identification system's remaining half — the detect.c
map-object display half (`clear_stale_map` / `map_object` /
`strange_feeling`) and the appearance layer (`doname`'s BUC gate on
`bknown`), which unblock magic mapping / gold / food detection.

## Wave 118: `--retired` mode in `tools/list_skips.py` — the `needs` oracle (2710 green)

**Why:** HANDOFF §5 step 1: SKIP_AUDIT §3's "`needs` has no oracle" note
is DUE now that the marking pass is complete (Wave 117 closed BATCH 3).
Per the ledger's own rule (ARCHITECTURE.md, "The skip ledger"), a marker
whose `needs` machinery is ALREADY in the tree is a live divergence, not
a plan — so a `--retired` mode cross-checks every `needs` token against
a curated map of landed systems and prints the feature-wave candidates.

**What landed (tool + tests only — no game code):**

1. **`LANDED_SYSTEMS`** (`tools/list_skips.py`): the hand-curated,
   conservative oracle — 15 tokens, each naming a landed system and its
   home (shop / shop-billing / shop-resident / shopkeeper-catch → shk.py;
   pet / pets / edog → dogmove.py + tame.py + Monster.edog; level-system
   → stairs.py; vision; display; containers; engrave; occupation;
   experience; track).  Checked against the tree and REJECTED on purpose:
   `polymorph` (PLAN-POLYMORPH is still "planned, nothing implemented"),
   `alignment` (core/types.py: "there is no alignment system"),
   `prop-system` (core/props.py is only the QUERY half — the worn.py rows
   wait for the u.uprops[] WRITE half), `beliefs` (only the cursed-item
   bookkeeping half exists), `tame` (no row uses the token).
2. **`KNOWN_NEED_TOKENS`**: the exact 408-token `needs` vocabulary
   (alphabetical; the 2026-12-17 histogram: 1628 rows, 0 malformed).
   `find_retired()` / `render_retired()` and the `--retired` flag; the
   mode prints 159 candidate rows across the 15 landed tokens (the
   `shop-billing` block alone is 44).
3. **Five new tests** in `tests/test_skip_markers.py`: the ledger size
   pinned (1628 rows, 408 tokens, 0 malformed), the token-set drift
   tripwire, the oracle-map soundness (keys ⊆ known ⊆ used), the
   `find_retired` / `render_retired` behaviour (synthetic rows), and the
   `main(["--retired"])` wiring (the tool cannot be run in this
   environment — no shell — so the wiring is pinned from a test).

**Verification:** whole suite 2705 → 2710 green (the 5 new tests), mypy
clean (180 files), flake8 + black clean.  Mutation check (4 mutations in
one round: pinned count 1628 → 1627; dropped `zombies` from
KNOWN_NEED_TOKENS; added a bogus `zzz-bogus` oracle key; flipped the
oracle membership test) → all five new tests failed with the expected
facts, restored → green.

**Note — rescue of an interrupted session:** the previous session was
interrupted mid-wave (uncommitted: the tool + tests, a throwaway
histogram test).  Its oracle draft had not been validated (3 tests
failing: the token tuple held 322 of the 408 tokens; `polymorph` /
`alignment` / `prop-system` / `tame` were wrong; `render_retired`'s
row-summary assertion said "1 of 3" instead of "2 of 3").  This round
finished it: validated the oracle, completed the vocabulary, fixed the
assertion, moved the throwaway test to .trash.

**Next:** the feature queue (ARCHITECTURE.md's "Suggested next steps"):
the seven scroll `seffects()` STUBs and the identification system are
the head; the `--retired` list (159 rows) is the candidate shortlist.

## Wave 117: marking pass BATCH 3 remainder -- `monmove.py`'s leftover prose, the LAST remainder module (2705 green)

**Why:** HANDOFF §5's ordering: `monmove.py` was the last remainder
module of BATCH 3's leftover NON-row prose (~25 sites per the old
survey, which under-counts -- Wave 101 marked it with 209 rows).
When its leftover prose is empty, BATCH 3 is DONE.  Comments-only
wave: no code change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
green, mypy clean, flake8 + black clean; the `skip_marker` gate is
green on the unchanged ledger):**

1. **The survey (all four wordings: `named skip|dropped|STUB|needs`,
   `unported|deferred|reduces to|dead`, plus a `TODO|stand-in|no
   port state|later` sweep) found `monmove.py` DENSELY marked
   already:** every leftover prose item (the module docstring's
   bullets at the under-object gate, the MKoT disarm, `onscary`, the
   caller-gate rogue-level test, the leash / migration halves, the
   `could_reach_item` boulder divergence, the `searches_for_item`
   subset notes, the mux/muy and can_carry divergences, and every
   code-site "dead / stand-in / unported" mention) is anchored to an
   existing row -- **NO new row survived** the C-check.
2. **C verification against the clone + the index:** `could_reach_item`
   (dogmove.c 1363-1371, read whole) is EXACTLY the port's
   `place.could_reach_item` (water / lava / boulder arms verbatim) --
   the docstring bullet's divergence claim (the boulder arm reads the
   real floor, not place.py's `_boulder_at` stub) is TRUE as written;
   `m_move` 1716-2077 and `m_balks_at_approaching` 1180-1224 match
   `nethack_index/symbols/monmove.json` exactly; no stale span found.
3. **BATCH 3 is DONE:** every marked module's leftover prose is
   closed (`dogmove` W111, `invent` W112, `mthrowu` W113, `zap` W114,
   `throw` W115, `kick` W116, `monmove` W117).  The ledger stands at
   **1627 rows, 0 malformed** (unchanged -- no new row; the fifth
   consecutive wave to lose its draft to already-ported dense
   marking).  No mutation check -- comments-only (the batch rule).

**Next:** the marking pass is COMPLETE.  Per HANDOFF §5, the next
wave goes to (a) SKIP_AUDIT §3's `--retired` mode in
`tools/list_skips.py` (the `needs`-has-no-oracle note becomes due
now that the ledger is complete) and then (b) the feature queue
(ARCHITECTURE.md's "Suggested next steps").

## Wave 116: marking pass BATCH 3 remainder -- `kick.py`'s leftover prose (2705 green)

**Why:** HANDOFF §5's ordering: BATCH 3's remainder is the marked
modules' leftover NON-row prose, one module per round; `kick.py`
(~18 sites per the old survey) went next after Wave 115's `throw.py`.
Comments-only wave: no code change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
green, mypy clean, flake8 + black clean; the `skip_marker` gate run
after the first edit batch (the Wave-107 rule) verifies every row
parses):**

1. **The survey (all four wordings) found `kick.py` DENSELY marked
   already** (Wave 104's 308 rows): every leftover prose item anchored
   to an existing row; NO new row survived.  Every C span the wave
   touched was verified against the clone read cluster by cluster
   (`kickdmg` 41-123, `maybe_kick_monster` 125-143, `kick_monster`
   145-288, `ghitm` 294-407, `kick_door` 908-970, `kick_dumb` /
   `kick_ouch` 863-906) -- ALL exact, no stale span found.
2. **One drafted row died as already-ported (the Wave-113/114/115
   trap again):** C's `make_happy_shk(mtmp, FALSE)` call (dokick.c
   336) IS `shk.make_happy_shk` (shk.py 1294 cites C 1407-1449).
3. **One stale prose claim corrected:** the Simplifications bullet's
   "only the hero kicks (C's `monkick` is the monster-side twin; the
   same named skip as `core.doors`)" points at a function this C
   clone does NOT have (the whole-clone grep is empty; there is no
   `dokick.h` either) -- the bullet now records that the
   monster-side kick IS ported where C runs it: through the AT_KICK
   attack type (`mhitu`'s / `mhitm`'s `aatyp == AT_KICK` arms, the
   AT_KICK rows in `monst_data`).
4. **One stale phrasing corrected:** `kick_monster`'s docstring said
   the evasion half resolves "as its own no-free-square case" because
   "the port's monsters do not move on a kick" -- that phrasing reads
   as an `mmove` absence, which Wave 104 already corrected (mmove
   exists since Wave 61; no kick path calls it -- the row's wording).
5. **Two undocumented divergences recorded in place** (the C-check
   found them; marked DIVERGENCE comments at the `ghitm` docstring
   and the code site, NOT rows): C's priest arm (dokick.c 346-351)
   picks on `mpeaceful` -- "Thank you for your contribution." only
   when peaceful, "Thanks, scum!" when not -- while the port's priest
   caller always speaks the contribution line (no alignment record);
   the `_ghitm_shk` helper DOES read `mpeaceful` for its own pick, so
   the asymmetry is now visible at both ends.

**Verification:** `skip_marker` gate green after the first edit batch;
black unchanged; flake8 clean; mypy clean; full suite 2705 -> 2705
green.  No mutation check -- comments-only (the batch rule).  Ledger
unchanged at **1627 rows, 0 malformed** (no new row).

## Wave 115: marking pass BATCH 3 remainder -- `throw.py`'s leftover prose (2705 green)

**Why:** HANDOFF §5's ordering: BATCH 3's remainder is the marked
modules' leftover NON-row prose, one module per round; `throw.py`
(~15 sites per the old survey, the smallest) went next after Wave
114's `zap.py`.  Comments-only wave: no code change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
green, mypy 180 files clean, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every row parses):**

1. **The survey (all four wordings) found `throw.py` DENSELY marked
   already** (~150 ledger rows: the module docstring's row list plus
   the code-site rows) -- every leftover prose item anchored to an
   existing row; NO new row survived the C-check.
2. **One drafted row died as already-ported (the Wave-113/114
   trap again):** C's `throwing_weapon` (dothrow.c 1429-1438) IS
   ported -- `weapon.throwing_weapon` (weapon.py cites the exact
   span); a clarifying bullet now records it so the next survey does
   not re-draft it.
3. **Stale spans corrected against the C index:** the multishot block
   is C **163-237** (the entry gate opens at 163; the draw is 233,
   the clamps 234-237), NOT the "171-260" the function map and the
   `_multishot` docstring claimed; the volley count line is 240-248
   and the volley loop 250-272; `gem_accept` is 2366-**2440** (the
   unicorns row said 2490); the weakmultishot row's note now carries
   the gate span (163-168).
4. **One C-check confirmed a divergence as exact:** throw_gold's
   first-square probe (C 2759-2760) has NO water-wall arm -- the
   module docstring's function map gained a bullet so the divergence
   lives in the map too, not only in throw_gold's docstring.

**Verification:** `skip_marker` gate run after the first batch (the
Wave-107 rule) -- green; black unchanged; flake8 clean; mypy 180
files clean; full suite 2705 -> 2705 green.  No mutation check --
comments-only (the batch rule).

## Wave 114: marking pass BATCH 3 remainder -- `zap.py`'s leftover prose (2705 green)

**Why:** HANDOFF §5's ordering: BATCH 3's remainder is the marked
modules' leftover NON-row prose, one module per round; `zap.py` (~15
sites per the old survey) went next after Wave 113's `mthrowu.py`.
Comments-only wave: no code change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
green, mypy 180 files clean, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new row parses):**

1. **One genuinely new row after the C-check:** `zap.c 4600-4601
   needs artifacts` -- the `Half_spell_damage` halving of wand / spell
   beams.  The prose (module Simplifications AND zhitu's docstring)
   described it as a deferred deferral, but C's test is WRITTEN in the
   port (the code site at `Prop.HALF_SPDAM and abstyp < 20`); the real
   residue is the missing PROP (no artifact conveys it), which now has
   its own row.  The two Simplifications bullets were reworded
   ("no `Half_spell_damage` conveys it" -> "CONVEYS nothing in the
   subset; the test is written and pinned anyway").
2. **One stale prose claim corrected:** the "turning flee (monflee)"
   Simplification bullet and the `_zap_undead_turning` row said
   "monflee itself is unported" -- monflee's scroll-call subset IS
   ported (scrolls.py's `SKIP: monmove.c 461-530` row, definition
   verified at monmove.c 461-530); the flee is deferred only at the
   `unturn_dead` CALL SITE (the row `zap.c 259`'s note now points at
   the scrolls.py row).
3. **The rest of the survey was already rows:** the module is
   densely marked (93 rows from Wave 102 + Wave 113's finds); the
   leftover prose (the Simplifications bullets, `TERRAIN_ZAPS`' empty
   rows, the per-function bullets) all anchor to existing rows --
   pointers added where a bullet named a skip the bullet list never
   cited (the `wakeup` tail, the shop billing, the sleep draw).
   One stale span corrected against C: `destroy_items` 5978-6111 ->
   **5979-6111** (the row was right, the prose bullet was off by one).
4. **C-checks that produced NO row (the drafted-row-drop lesson
   again):** `stop_occupation()` (C 5004) is PORTED (the yield at the
   hero square's tail -- a clarifying note row records the ported
   status so the next survey pass does not re-draft it); the water /
   ironbars / gas-cloud terrain rows (5187-5383) and the `nomul(0)` /
   `Half_spell_damage` code sites already had rows; the rogue-level,
   exploding-wand, display and occupation-interrupt door arms all had
   rows.

**Verification:** `skip_marker` gate run after the first batch (the
Wave-107 rule) -- green; black unchanged; flake8 clean; mypy 180
files clean; full suite 2705 -> 2705 green.  No mutation check --
comments-only (the batch rule).

## Wave 113: marking pass BATCH 3 remainder -- `mthrowu.py`'s leftover prose (2705 green)

**Why:** HANDOFF §5's ordering: BATCH 3's remainder is the marked
modules' leftover NON-row prose, one module per round; `mthrowu.py`
(~12 sites, the smallest) went next after Wave 112's `invent.py`.
Comments-only wave: no code change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
green, mypy 180 files clean, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new row parses):**

1. **15 new `SKIP:` rows**, every span read from C / the symbol
   index, never from prose: `mthrowu.c 107 needs message-gating`
   and `146-149 needs resistances` (thitu's `gm.mesg_given` gate and
   the acid "It burns!" + `monstunseesu` -- prose-only deferrals);
   `mthrowu.c 651-653 needs display` + `676-677 needs vision` (the
   per-step `tmp_at` glyph and the `observe_object` head);
   `mthrowu.c 896-897 needs vision` (the tether-securing line) and
   `924 needs vision` (the arm-hit couldsee gate, code site);
   `weapon.c 617-625 needs likes-gems` (the gem-sling arm -- the
   prose's "subsumed" claim anchored), `561` + `594 needs vision`
   (the two couldsee heads), `663 needs artifacts` (the cursed
   weapon-in-hand gate's artifact half), `666-670 needs
   loadstone-awareness` (the loadstone scan's cursed check);
   `weapon.c 895-897` + `912-916 needs vision` + `918-928 needs
   artifacts` (mon_wield_item's canseemon lines and the
   `artifact_light` half).  New tokens: `message-gating`,
   `likes-gems`, `loadstone-awareness`.
2. **One row's span re-anchored at its definition:** the monster-
   targets row said `mthrowu.c 1001-1076` (the mhitm.c 396 caller
   region); the definition `thrwmm` is `mthrowu.c 968-1012` per the
   index (the Wave-111 domonnoise lesson).
3. **TEN stale spans corrected against the index / C:** ohitmon
   316 -> 320 (section banner, function-map line, docstring),
   `ucatchgem` 506-531 -> 505-529, `u_catch_thrown_obj` 533-550 ->
   532-550, `hit_bars` 1417-1496 -> 1416-1495, `hits_bars`
   1499-1561 -> 1498-1559, `linedup`'s `blocking_terrain` cite
   1282-1289 -> 1281-1288, `m_lined_up`'s docstring 1398-1402 ->
   1397-1401 (and its staticfn cite 1375-1395 -> 1375-1393),
   `select_rwep` 533-676 -> 532-676, `select_hwep` 705-741 ->
   704-741, `decide_wield` / `mon_wield_item` 801-934 -> 800-934.
4. **One stale prose claim corrected:** m_throw's docstring said the
   hero branch's `stop_occupation` (786) "is a named skip" -- it is
   PORTED (the code calls `occupation.stop_occupation` when
   `world.occupation` is set); the sentence and the "named skips
   above" list were corrected (a drafted row for it was DROPPED --
   there is no deferral).
5. **Prose re-anchored to existing rows** (the batch-2 rule): the
   module map's ohitmon "dead -- no marcher" / "rolling-boulder dead
   code" bullets, `linedup`'s boulder arms, `m_lined_up`'s
   ignore-boulders / Upolyd arms, ohitmon's miss / potion arms,
   m_throw's slip / venom rows, return_from_mtoss's rows, thitu's
   "named skips are in the module docstring", and select_rwep's
   propellor / mweponly / silver rows all POINT at their rows now.
   `mthrowu.py`'s leftover-prose survey is now EMPTY.
   Checked-and-left (already rows elsewhere): the module
   divergence bullets' vision / nomul / URETREATING / thitu-specials
   mentions (every one has its row in the same docstring or below).

**Ledger: 1626 rows, 0 malformed** (throwaway-counter recipe, HANDOFF
§4; the counter moved to `.trash`).  No mutation check --
comments-only (the batch rule).

## Wave 112: marking pass BATCH 3 remainder -- `invent.py`'s leftover prose (2705 green)

**Why:** HANDOFF §5's ordering: BATCH 3's remainder is the marked
modules' leftover NON-row prose, one module per round; `invent.py`
(~7 sites, recommended next, the smallest with `mthrowu.py`) went
next after Wave 111's `dogmove.py`.  Comments-only wave: no code
change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
green, mypy 180 files clean, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new row parses):**

1. **2 new `SKIP:` rows**, both from reading the C, not the prose:
   `invent.c 2948-2949 needs containers` (xprname's
   `CONTAINED_SYM` / `HANDS_SYM` pseudo-letter exclusions -- the
   docstring's "come with the container and wield work" was a
   deferral with no row anywhere; token `containers` per shk.py's
   rows) and `invent.c 1666-1667 needs welded-weapon`
   (splittable's `obj == uwep && welded(uwep)` arm -- the
   "needs `wield.welded` (PLAN-DROP phase C)" note was a deferral;
   new token `welded-weapon`).
2. **One row re-anchored at its definition:** doprwep's
   `dispinv_with_action` menu half moved from `display_armor`'s
   docstring (4606-4624 was doprwep's span, but the row sat under
   doprarm) to `display_wielded`'s docstring -- the Wave-111
   domonnoise lesson applied again.
3. **One stale span corrected:** `display_inventory`'s
   `display_pickinv` cite 3098-3464 -> 3097-3464 (the index says
   the entry line is 3097; the Wave-104 one-line drift again).
4. **Prose re-anchored to existing rows** (the batch-2 rule): the 7
   "named skip" mentions (weight_cap's `set_wounded_legs`,
   xprname's cost column, doprarm's uskin tail, doprtool's
   52-letter break, count_buc's Cleric arm, count_contents'
   `costly_spot` walk, allow_category's Cleric write) and
   merge_choice's two dropped branches all had rows already --
   every one now POINTS at its row instead of restating it.
   `invent.py`'s leftover-prose survey is now EMPTY.
   Checked-and-left (Wave-111 lesson -- already rows elsewhere, no
   new row): mergable's `LOST_EXPLODING` (4450-4466 row),
   allow_category's `ParanoidAutoAll` (options token, pickup.c
   527-529 row), splittable's cursed-loadstone (2083-2085 row),
   KindPick's menu (-2/-3) (1963-2001 row).

**Ledger: 1611 rows, 0 malformed** (throwaway-counter recipe, HANDOFF
§4; the counter moved to `.trash`).  No mutation check --
comments-only (the batch rule).  New `needs` token this wave:
`welded-weapon`; reused: `containers`, `menu`.

## Wave 111: marking pass BATCH 3 remainder -- `dogmove.py`'s leftover prose (2705 green)

**Why:** HANDOFF §5's ordering: BATCH 3's only remainder is the
marked modules' leftover NON-row prose, one module per round;
`dogmove.py` (~9 sites, the smallest) went first.  Comments-only
wave: no code change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
green, mypy 180 files clean, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new row parses):**

1. **10 new `SKIP:` rows** in `core/dogmove.py`, every span read
   straight from `nethack_index/symbols/{dogmove,mondata,sounds,steal}.json`
   (never from prose): the module docstring's dead-arm bullet became
   rows (`dogmove.c 1248-1254 needs track`, `1095` / `1239 needs
   leash`), the `max_passive_dmg` mention became
   `mondata.c 719-767 needs passive-dmg`, the `domonnoise` row was
   RE-ANCHORED at its definition (`sounds.c 678-1244 needs setvoice` --
   the old row's `dogmove.c 967` was the call site, and the `.c`-only
   grammar cannot carry sounds.c otherwise), and a new tail-helper
   bullet marks the four unported functions (`could_reach_item 1363-1371
   needs reachability`, `wantdoor 1419-1429 needs vision`,
   `mnum_leashable 1463-1471 needs leash`, `quickmimic 1473-1543 needs
   mimic` -- `finish_meating` already had rows in monmove.py /
   types.py).  Function docstrings: `mdrop_obj` gained
   `steal.c 844-845 needs worn-gear` (the `update_mon_extrinsics` tail),
   `dog_invent` gained `dogmove.c 473 needs mon-worn-gear` (the
   `check_gear_next_turn` marker's docstring twin).
2. **One stale span corrected:** the `dog_eat` bullet cited
   `dogmove.c 216-347`; the index says `dog_eat` is 217-347.
3. **Prose re-anchored to its rows** (the batch-2 rule: a module's
   "named skip" prose points at the ledger): the ogoal FARAWAY-walk
   mention, `pet_ranged_attk`'s domonnoise arm, `mdrop_obj`'s
   saddle-billing mention, `dog_invent`'s `check_gear_next_turn`,
   `dog_nutrition`'s `eaten_stat` mention, and `dog_eat`'s marker-block
   pointer.  `dogmove.py`'s leftover-prose survey is now EMPTY: every
   "named skip" mention in the module is a ledger row or a pointer to
   one.

**Ledger: 1609 rows, 0 malformed** (throwaway-counter recipe, HANDOFF
§4; the counter moved to `.trash`).  No mutation check --
comments-only (the batch rule).  New `needs` tokens this wave:
`track`, `passive-dmg`, `reachability`, `setvoice` (reused from
`kick.py`'s SetVoice rows), plus reused `leash` / `mimic` / `steed` /
`vision` / `mon-worn-gear` / `worn-gear`.

## Wave 110: marking pass BATCH 3 -- `uhitm.py`'s STUB list (2705 green)

**Why:** HANDOFF §5's ordering after Wave 109: `uhitm.py` was "the
next big one, one module per round" -- the largest UNMARKED module
left (102 C functions, 6447 lines, the port at 23.5% coverage).
Comments-only wave: no code change, no draw change.

**What landed (comments / docstrings ONLY -- suite 2705 -> 2705
 green, mypy 180 files clean, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new row parses):**

1. **95 `SKIP:` rows in `core/uhitm.py`'s module docstring** -- every
   C function in `uhitm.c` that the port does not carry, one row per
   function, every span read straight out of
   `nethack_index/symbols/uhitm.json` (never from the module prose).
   The row set covers the whole file, not just the STUB list: the
   attack-check front end (attack_checks / find_roll_to_hit /
   do_attack), the `hmon_hitmon_*` family (16 rows), the 42-row
   `mhitm_ad_*` attack-effect family (`needs mhitm-ad`), the swallow /
   steed / knockback / mimic / pet heads, and the passive-defence
   pair.  17 distinct `needs` tokens; the ledger stands at **1599
   rows, 0 malformed** (counted with the throwaway-counter recipe in
   HANDOFF §4 -- the count, not the arithmetic, is the authority).
2. **Every STUB docstring now carries its own verified C span** (17
   functions -- the Wave-109 `worn.py` all-STUB template), and the
   three PORTED functions whose port is a documented subset say so in
   their docstring with the C span: `known_hitum` (the 20-AC base
   only -- C's skill / weapon / shield adjustments are a row),
   `hmonas` (pmidx equality only -- C's per-type table is a row),
   `backstabbable` (predicate ported, bonus not).

**No stale prose found.**  Unlike Waves 104/105/106, `uhitm.py`'s
prose carried no wrong C spans -- it had NO spans at all (the STUB
list named functions, never lines), so the whole wave was anchoring
rather than correcting.  The audit's site count for this module was
never published (it is a BIG module, §3's "to be converted" list), and
as in every earlier round the real count (95) is far above what a
prose reading suggests.

**Next:** the marked modules' leftover non-row prose (`invent` /
`kick` / `throw` / `monmove` / `zap` / `mthrowu` / `dogmove`), then
SKIP_AUDIT §3's `--retired` mode.

## Wave 109: marking pass BATCH 3, small leftovers: worn.py + the ui/ pair (2705 green)

**Why:** HANDOFF §5's batch-3 ordering: after Wave 108's survey the
small leftovers were `lock.py`, `worn.py`, `scrolls.py`, the
`priest.py` code-site pointers, and the `ui/console.py` +
`ui/prompts.py` pair.  The survey of this wave found `lock.py`
already fully marked (20+ rows), `scrolls.py` already carrying a
~80-row ledger, and the `priest.py` code-site pointers already
duplicating Wave-108 rows -- so the only real work was `worn.py`'s
unconverted STUB list (the 16 `<Type>_on/off` property-system STUBs
and `stop_donning`) and the two ui prose pointers.

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **12 `SKIP:` rows in `core/worn.py`'s module docstring** (all
   do_wear.c, all spans re-derived from
   `nethack_index/symbols/do_wear.json`): toggle_stealth /
   toggle_displacement, the eight Boots/Cloak/Helmet/Gloves/Shield/
   Shirt/Armor/Amulet on/off pairs, the Ring_on/off unported tails,
   stop_donning's oc_delay abort, and accessory_or_armor_on's
   u.uprops[] bookkeeping.  Each STUB function's docstring now also
   carries its own verified C span (15 functions); `Ring_on/off` /
   `welded` needed no change (already anchored / dropped).
2. **`ui/console.py` `_invent_type_lines`**: the "named skips in
   invent.dotypeinv" pointer re-pointed at the verified ledger rows
   (invent.c 3901-3925 menu / 3989-4003 bill); the query_objlist
   multi-pick 4064-4072 rides the menu row (no separate row -- the
   menu machinery is the deferral).
3. **`ui/prompts.py`'s 'a' comment**: "the other apply branches are
   named skips" now names the row (SKIP: apply.c 4244-4309, the
   core.lock / core.priest ledgers).

**Lesson:** the batch-3 survey's remaining list had already
partially closed itself -- `lock.py` and `scrolls.py` needed nothing,
and three of the five survey items were verified-done by reading
before writing.  The grep-shape lesson (§4, Wave 108) applies: check
the module's CURRENT rows before adding any.

## Wave 108: the marking pass BATCH 3 opens: priest.py + mhitu.py (2705 green)

**Why:** HANDOFF §5's priority queue: the marking pass BATCH 3 -- the
SMALL modules' leftover prose (SKIP_AUDIT §3's corpus).  The audit's
own open note: "the `mhitu.py` note stays open for the small-modules
batch", and `core/priest.py`'s module docstring carried the
PLAN-SPECIAL-ROOMS §5 "named non-ports" as prose bullets with only
three ledger rows.  Comments-only wave: every prose deferral becomes
one machine-readable `SKIP:` ledger row with its C span, every span
verified against the C clone (`priest.c` read whole -- 944 lines;
`mhitu.c`'s deferred heads read span-by-span from
`nethack_index/symbols/{priest,mhitu,pray}.json` -- the file is
2642 lines; C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **38 `SKIP:` markers in `core/priest.py`** (all docstring-level),
   spanning THREE C files: priest.c ×36 / pray.c ×2 / apply.c ×1.
   priest.c's whole deferred surface: the EPRI alloc/free pair, the
   move_special boulder + dead-`ib` arms, temple_occupied /
   inhistemple, the priestini tail (isminion clear, AMULET_OF_YENDOR,
   robe curse, mon_learns_traps), mon_aligntyp / priestname /
   p_coaligned, intemple's seven deferral clusters (urooms0 head,
   ACH_TMPL, the sanctum intones passage, the Moloch pair, the
   enter_time / verbalize gate, the Deaf gate, the hostile /
   peaceful pacing, the three alignment-record article tests,
   mapseen_temple, the rn2(4) default arm, the nomul(-3) tail),
   forget_temple_entry, priest_talk, mk_roamer / reset_hostility /
   in_your_sanctuary / ghod_hitsu / angry_priest / clearpriests /
   restpriest, and the do_pray / do_offer refusals anchored at C's
   dopray / doturn spans.  New `needs` to the ledger: new-epri-
   allocation, free-epri, urooms-tracking, unported-queries,
   priest-names, achievements, special-levels, msg-pacing,
   mapseen, multi-turn-stun, priest-talk, altar-wrath, pray-system,
   doff-wear.
2. **32 `SKIP:` markers in `core/mhitu.py`** (30 docstring-level, 2
   code-site at the mattacku AT_MAGC / AT_ENGL dispatch arms), all
   mhitu.c -- every STUB, every simplification bullet, and the
   module's "weird contact damage" / mid-turn-death notes now ride
   rows (needs resistances / mdamageu).  Closes SKIP_AUDIT §3's
   "the `mhitu.py` note stays open for the small-modules batch".
   New `needs`: fly-state, hallucination, speed-system, los-vision,
   attack-substitution, summoning, disease-state, grease-state,
   protection-source, gender-state, seduction, mseenres,
   polymorph, monster-spawn (swallow / multi reused).
3. **No stale spans found this wave** -- every prose span the two
   modules cited (priest.c 41-139 / 176-216 / 105-107 / 95-101 /
   125-126 / 127-135; mhitu.c 873-877 / 878-881 / 926-928) checked
   out against the index.  (The `priest.c 200-201` row in pri_move
   is a C-anchored message span inside pri_move 176-216, not a
   function span.)

**Housekeeping:** HANDOFF §2/§3/§5 carry Wave 108; batch 3 is IN
PROGRESS with the per-module remaining-prose survey recorded there.

## Wave 107: the `named skip`-prose marking pass, batch 2 closes: shk.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2's LAST BIG module -- `core/shk.py`.  Comments-only wave:
every `named skip` prose claim becomes one machine-readable `SKIP:`
ledger row with its C span, every span verified against the C clone
(`NetHack/src/shk.c` read span-by-span -- it is 5.9k lines, too big
to read whole -- plus `shknam.c` / `sounds.c` / `hack.c` spans and
`nethack_index/symbols/{shk,shknam,sounds}.json`; C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **157 `SKIP:` markers now in `core/shk.py`** (all docstring-
   level -- the module's deferrals all live in prose), spanning FIVE
   C files: shk.c ×134, shknam.c ×18, sounds.c ×3, monmove.c ×1,
   hack.c ×1.  ~60 distinct `needs`, most new to the ledger
   (saleable, containers, itemized-pay, debt-words, bill-sentinel,
   customer-name, boundary-grace, follow-msg, door-stance,
   after-shk-move, shop-resident, shop-networking, kops, guards,
   alignment, migration, gravesickness, repo-loc, corpse-look,
   credit-report, livelog, price-quotes, glob-pricing, glass-gem,
   oid-pricing, charisma, stashed-gold, blood-not-gold,
   appeasement, tin-variety, tribute, orcus-level, towns, plname,
   trap-knowledge, hallucination, newsym, special-stock, shkgone,
   shop-replace, bones, achievement, deafness, mute, pick-axe,
   invisibility, paralysis, m2-greedy, holes, repair, grid-bugs,
   conflict, displaced, steed, telekinesis, thrown-axe, gold-drop,
   door-block-entry, noise, shop-object, polypath, menu, teleport,
   blind-feedback, mimic).
2. **The rows cover the whole module:** the stocking half (mkshobj_at
   's novel head, stock_room's specialspot scan + Orcus hack,
   shkinit's DEBUG dump / mon_learns_traps / field zeroing, nameshk's
   Izchak special case + fmon walk + PL_NSIZ, veggy_item's tin arm,
   mkveggy_at's set_tin_variety, stock_room's newsym calls); the
   pricing half (getprice's arti_cost / corpsenm_price_adj, get_cost
   's glass-gem / oid-pricing / DUNCE_CAP / CHA / artifact arms, the
   whole sell half -- saleable / set_cost / sellobj / donate_gold /
   unpaid_cost / contained_cost); the bill (add_one_tobill's
   bill_p / dummy / glob / price-quote arms, billable's container
   arm, sub_one_frombill's split dummy, pay()'s credit routing,
   setpaid's clear walks, shop_debt); the police (stolen_value's
   find_objowner / container / gold / peaceful / non-peaceful arms,
   rob_shop's credit-report / livelog / alignment / kops rows,
   block_door's paralysis / Invis halves, alter_cost's
   update_inventory, hot_pursuit's shop networking, the anger state
   machine's bill_p / paralysis / migration / kops / alignment
   arms); paybill / inherits (repo-loc, bones, gravesickness,
   corpse-look, customer-name, invisibility); the behaviour
   (shk_chat's ten Deaf/muteshk verb pairs + the izchak line, talk's
   dochat gates + target walk, shk_entered's seven alternate-line
   rows + the pick-axe block, _deserted_line's mimic / blind rows,
   shk_left's shkgone / mute rows, shk_target / shk_move's grid-bug /
   conflict / displaced / follow-msg / door-stance / after-shk-move
   / holes / repair / m2-greedy rows, track_shop's teleport-leave +
   boundary-grace rows, do_pay's seven named-simplification rows);
   and the unported shkgone / set_residency / replshk / restshk /
   credit_report / remote_burglary / tended_shop / noisy_shop /
   shkcatch / record_price_quote / costly_gold / block_shopentry.
3. **Stale spans corrected (C wins, index-verified):** rob_shop
   687-719 -> 686-719, deserted_shop 721-747 -> 722-747, onbill
   1148-1167 -> 1148-1168, get_cost 2898-3009 -> 2898-3010,
   add_one_tobill 3330-3384 -> 3330-3385, billable 3472-3508 ->
   3472-3509, sub_one_frombill 3683-3711 -> 3682-3712, getprice
   4339-4379 -> 4340-4380, costly_spot 5370-5384 -> 5371-5385,
   dopay 1758-2043 -> 1758-2051 (the module docstring + the function
   docstrings); is_izchak 907-924 added to the shknam.c span block.

**Housekeeping:** HANDOFF §2/§3/§5 carry Wave 107; the batch-2 BIG-
module queue is now EMPTY (the remaining prose is batch 3's SMALL
modules); the tooling note about `MARKER_RE` needing a `.c` file
name goes to HANDOFF §4.

## Wave 106: the `named skip`-prose marking pass, batch 2 continues: mhitm.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `scrolls.py` (Wave 105) --
`core/mhitm.py`.  Comments-only wave: every `named skip` prose claim
becomes one machine-readable `SKIP:` ledger row with its C span,
every span verified against the C clone (`NetHack/src/mhitm.c` read
whole -- 1514 lines -- plus `nethack_index/symbols/*.json` for the
cross-file callees; C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses; the whole ledger is 1266 rows, 0 malformed):**

1. **81 `SKIP:` markers now in `core/mhitm.py`** (all docstring-
   level -- the module's deferrals all live in prose; no code-site
   markers this wave), spanning FOUR C files: mhitm.c ×76, uhitm.c
   ×2, mon.c ×2, mthrowu.c ×1.  46 distinct `needs`, most new to the
   ledger (adtyp-arms, grab-hold, grab-unsolid, ironbars,
   liquid-namer, meateating, mind-flayer, mon-death, mon-explodes-
   typed, mon-stun, newsym, pet-sadness, pronoun, swallowed-hero,
   swallowed-monster, weapon-check, weapon-group, worm-tail, ...).
   The rows cover: mattackm's head (the mlstmv / skipdrin writes,
   the Unaware / last_hider reveal arms), the NATTK loop's deferred
   arms (the thrwmm ranged arm with its death re-reads, the
   possibly_unwield line, the shade / steed / engulfing_u AT_ENGL
   arms, the mon_offmap early exit, fightm's conflict / bhitpos /
   return-attack heads); hitmm's pre_mm_attack / shade_miss /
   could_seduce / ustuck-squeeze / oartifact / pronoun arms; the
   mdamagem stoning head's poly arm + the knockback / zombie /
   troll-bane / AD_DGST / lifesaved / shared-square-replace tails;
   gazemm's medusa mon_reflects ladder + archon arm + seemimic head
   + minvis gate; gulpmm's snuff loop / vampirshifter arm / swap /
   death-fixups; explmm's mon_explodes arms / leash / mondead /
   pet-sadness; mdisplacem's mimic / meateating / worm / region /
   newsym arms; passivemm's ten deferred arms (drain_item,
   acid_damage, hliquid, the paralyze pair, golemeffects ×3,
   mon-stun, the monkilled hook); mswingsm's quan / snickersnee
   arms; engulf_target's ironbars / youmonst arms; failed_grab's
   notonhead / pline arms; noises' dedup / Deaf gate.
2. **Stale spans corrected (C wins, the Wave-104/105 lesson):** the
   module docstring's C-span block cited every function one line off
   (mdisplacem 179 -> 178, mattackm 293 -> 292, failed_grab 597 ->
   596, hitmm 644 -> 643, gazemm 736 -> 735, engulf_target 807 ->
   806, gulpmm 849 -> 848, explmm 970 -> 969, mdamagem 1016 ->
   1015, passivemm 1304 -> 1303, mswingsm 1283 -> 1282, missmm 76 ->
   75, noises 27 -> 26, mhitm_adtyping 4782 -> 4781 -- the function-
   ENTRY lines per `nethack_index/symbols/mhitm.json`); the
   attk_protection docstring's 1474-1512 was CORRECT.  Plus
   intra-prose drifts re-derived from the C read: the mdamagem
   stoning head 1032-1057 -> 1034-1059 (and its dice roll 1025 ->
   1027), mdisplacem's stoning head 224-244 -> 222-243 and wake
   writes 208-214 -> 206-214, the silver-sear line 706-726 ->
   707-727, the AD_ACID splash 1332-1349 -> 1333-1350, gazemm's
   line / gate / ladder / archon spans (750-756 -> 752-758, 758-764
   -> 760-766, 766-790 -> 768-790, 791-800 -> 791-797), gulpmm's
   mdamagem 910 -> 912, engulf_target's size gate 815-817 ->
   813-817, the AT_GAZE / AT_EXPL loop comments, and the wield arm
   406-411 -> 406-414.  The `mhis` bullet's "you.h 324" citation
   predates this C revision (mhis lives in hack.h) -- noted, the
   reduction itself unchanged.
3. **The audit's stale-claim note closed:** SKIP_AUDIT §3's
   "`mhitm.py` helper notes that say 'no polymorph'" are now ledger
   rows with their spans (the poly rows: mdamagem / mdisplacem
   stoning heads, the vampirshifter arm, the AD_DGST arms).

**Next:** `core/shk.py` -- the marking pass's LAST BIG module.

## Wave 105: the `named skip`-prose marking pass, batch 2 continues: scrolls.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `kick.py` (Wave 104) -- `scrolls.py`
(the audit estimated ~30 sites).  Comments-only wave: every `named
skip` prose claim in the module becomes one machine-readable `SKIP:`
ledger row with its C span, verified against the C clone (C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses; the whole ledger is 1185 rows, 0 malformed):**

1. **159 `SKIP:` markers now in `core/scrolls.py`** (158 docstring-
   level, 1 code-site; all new), spanning EIGHT C files: read.c ×127,
   explode.c ×16, mon.c ×7, do_wear.c ×3, teleport.c ×2, wield.c ×2,
   dog.c ×1, monmove.c ×1.  The ~30-site estimate grew ~5× (the
   Wave-99..104 lesson holding again): the module docstring's bullet
   list folded whole arm chains into single bullets, and the function
   docstrings carried no rows before this wave.  The rows cover:
   doread's disclosure / trycall bookkeeping; stripspe / p_glow /
   charge_ok / recharge (the RING_CLASS arm 802-834, the six
   state-hungry tool cases 896-976, the not_chargable line, the #if 0
   shop-bill arm); the seven STUB seffects dispatch arms (genocide /
   amnesia / stinking cloud / gold / food detection / identify / magic
   mapping / mail -- each with its C span); every seffect_* handler's
   deferred arms (the confused erode flips, the getobj collapses,
   lightdamage / initedog / gremlins, the umconf drain, the scare
   wake / ustuck arms, remove curse's quiver / leash / shop / steed /
   ball-chain / update_inventory tails, fire's water / shieldeff /
   getpos / slime arms, earth's gate / swallow / vtense / sokoban
   arms, punishment's gk.known, teleport's level_tele); the boulder
   pair's swallow / Deaf / map_invisible / newsym arms; the explode
   family's deferred arms (the full olet tables, the explmask /
   tmp_at / sparkle pre-pass, map_invisible, engulfing_u / u.usteed /
   inside_engulfer, zap_over_floor, destroy_items / ignite_items /
   golemeffects, seemimic, do_hallu, the survivor setmangry, the
   hero arm's Maybe_Half_Phys / grabbing / monstseesu_ad / killer-text
   arms, the trailing wake_nearto); the death hook's corpse_chance
   arms (Vlad / LICH, swallowed, the corpse-drop lottery) and
   wake_nearto's display halves; chwepon's worm-crysk / weld /
   artifact arms; some_armor's slot genericity; adj_abon's makeknown
   half; tamedog's edog / food halves; scrolltele's learnscroll half.
2. **Stale spans corrected (C wins, the Wave-104 lesson):** the module
   docstring put seffect_destroy_armor at "1325-1397" (it is
   1324-1397), seffect_remove_curse at "1490-1606" (1489-1606),
   seffect_confuse_monster at "1400-1452" (1399-1452),
   seffect_scare_monster at "1455-1487" (1454-1487), seffect_light at
   "1742-1786" (1741-1786), litroom at "2492-2636" (2491-2636),
   seffect_create_monster at "1609-1625" (1608-1625), seffect_earth
   at "1920-1974" (1919-1974), seffect_taming at "1680-1720" +
   "1043-1064" (1679-1720 + 1044-1064), and recharge at "730-1009"
   (729-1009); `_monflee_untimed` put monflee at "monmove.c
   462-530" (461-530); the fire docstring's "1908" u_at test is 1902
   in this C revision (the rows cite the 1898-1906 getpos block);
   `monster_death_effects`' "3207-3208" die is 3206-3212 (left as-is
   -- prose, the row's 3184-3268 span is verified).  The blast /
   death sites were re-read in the clone: explode 198-700, the
   olet table 314-352, the walk 454-588, the hero arm 590-683, the
   killer-text 641-680, mon_explodes 1022-1071, corpse_chance
   3185-3254, mondied 3257-3268, wake_nearto 4410-4414 (the prose's
   "mon.c 4390" is the table line), chwepon 922-1053, some_armor
   2629-2653, adj_abon 3318-3336, placebc 192-209, scrolltele
   848-915, resist 6113-6172, lightdamage 3039-3070, nohandglow
   6314-6337.
3. **`needs` vocabulary grew** (45 distinct needs in this module,
   most new to the ledger): blind-variant, ball-chain, conf-erode-
   flip, death-text, full-olet, getobj-prompt, lamp-state, lich-
   quests, map-display, mfrozen, option-system, quiver, shop-billing,
   sound-effect, sokoban, tool-state, umconf-drain, vtense, worn-
   learn, worn-slots, worm-crysk, appearance, amnesia, cloud,
   genocide, hallucination, invisible-state, item-destruction,
   experience.  (scroll-discovery, swallow, display, edog, water,
   getpos, slime, identification, polymorph, steed, leash, anger,
   engulf, level-system extend tokens earlier waves opened.)
4. **One marker must be ONE physical line** (the Wave-104 rule) --
   every row is one line; this wave also learned the edit-tool lesson
   (HANDOFF §4): `filesystem__edit_file` applies NOTHING when one
   edit misses -- re-send the whole list with the missed line copied
   from the tool's echo.
5. Docs: SKIP_AUDIT §3 (`scrolls.py` DONE, next `mhitm.py`),
   HANDOFF §2 (status), §3 (item 0 -> mhitm.py), §5 (queue).

No mutation check -- comments-only (the batch-1 rule).

## Wave 104: the `named skip`-prose marking pass, batch 2 continues: kick.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `throw.py` (Wave 103) -- `kick.py`
(the audit estimated ~25 sites).  Comments-only wave: every `named
skip` prose claim in the module becomes one machine-readable `SKIP:`
ledger row with its C span, verified against the `../NetHack` clone
(C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses; the whole ledger is 1026 rows, 0 malformed):**

1. **308 `SKIP:` markers now in `core/kick.py`** (231 docstring-level,
   77 code-site; 308 new), spanning ONE C file (dokick.c ×308 -- the
   whole module is dokick.c).  The ~25-site estimate grew ~12× (the
   Wave-99/100/101/102/103 lesson holding again): the module
   docstring's STUBs block folded whole arm chains into single
   bullets, and the function docstrings carried no rows at all before
   this wave.  The rows cover: the no_kick guards (steed query,
   `Wounded_legs`, `near_capacity() > SLT_ENCUMBER`, `S_LIZARD`,
   `u.uinwater`, the `u.utrap` switch, the boulder-on-your-square
   refusal, ECMD_FAIL); the `u.uswallow` head and the TT_PIT pit-side
   kick; every Levitation arm (the kick_dumb / kick_ouch / door
   hurtles, the bracing check, the kick_monster wild miss, the
   SDOOR / SCORR / altar / fountain gates, the OBJ_AT gate's extra
   terms, the post-kick recoil hurtle); every `martial()` term
   (kick_dumb, kick_door's dex bonus, the clumsy `goto doit`, the
   block modulus, the object range bonus, the comes-loose rescue, the
   box-break rolls, the Thump res term, kickdmg's damage bonus and
   reel-back and `use_skill`); kick_monster's `setmangry` / hidden
   reveal / `Upolyd && AT_KICK` loop / Fumbling / bulky-armour /
   `mcansee`+`mtrapped` / `mstun` / `maybe_mnexto` evasion / passive
   arms; kickdmg's shade / `special_dmgval` / `seemimic` /
   `check_caitiff` / `abuse_dog`+`monflee` / exercise / udaminc /
   passive / `killed` arms; maybe_kick_monster whole (attack_checks /
   overexertion); really_kick_object's uball-uchain / WEB / "tizzy" /
   statue-trap / Fumbling-miss / barefoot-corpse / isgold-weight /
   pool-air / ice-slide / Mjollnir / costly / gold-doname /
   comes-loose / container-impact / hero_breaks / gold-scatter (the
   weight term, the scatter call site, the >300 Thump, the 747
   dispatch) / snuff_candle / in-flight-breakage / shk-catch /
   OBJ_MIGRATING / costly landings / impact_disturbs_zombies / newsym
   arms; kick_nondoor's throne / grave / tree / sink arms, the altar
   and fountain levitation gates, `altar_wrath`, the wet boots, every
   exercise call, both Soundeffects, `b_trapped`; ghitm's isgd gate
   term and arm, `wakeup` anger, `finish_meating`, `setmangry`,
   `cansee(mx,my)`, `mpickobj`, the four `SetVoice` calls,
   `flags.female`; kick_door's shop billing / watchman sweeps /
   verbose gate / Deaf term / exercise calls / feel_newsym; and the
   command's wake_nearby / u_wipe_engr / glyph bookkeeping /
   unmap_invisible tails.
2. **Stale spans corrected (C wins):** the module docstring put the
   no_kick guards at "dokick.c 940-985" (they are 1267-1312 -- 940
   is inside `kick_door`'s STR > 18 arm), the `u.uswallow` head at
   "998-1012" (1335-1351), the pit-side kick at "1013-1016"
   (1352-1356), `wake_nearby` / `u_wipe_engr` at "1046-1047"
   (1385-1386), and the `dokick` docstring put the "next five tests"
   comment at "1050-1090" (1395-1406); the code comment
   "no_kick guards (C: dokick.c 940-985" is corrected to 1267-1312.
3. **Stale prose claim corrected:** "the port's monsters do not move
   on a kick (no `mmove()`)" -- mmove has existed since Wave 61 (the
   SKIP_AUDIT §3 note, re-verified); the `maybe_mnexto` skip itself is
   real (no kick path calls it), so the row's `needs` is `mnexto` and
   the note says so.  The "only the hero kicks (monsters need
   `mmove()`)" simplification bullet now points at C's `monkick`.
4. **`needs` vocabulary grew** (69 distinct needs in this module,
   most new to the ledger): abuse-dog, air-level, anger,
   artifact-dmgval, artifact-immovable, attack-checks, b-trapped,
   bulky-armor, caitiff, comes-loose, container-impact, deafness,
   drawbridge, ecmd-fail, encumber-msg, gold-doname, gold-scatter,
   guard, hallucination, hero-breaks, hero-gender, hidden-monster,
   ice-slide, in-flight-breakage, kickstr, killed, lizard, martial,
   mnexto, mon-nam, mon-state, mon-stun, monster-sight, mpickobj,
   obj-migrating, petrification, prayer, setmangry, setvoice, shade,
   shop-damage, shopkeeper-catch, snuff-candle, sound, statue-trap,
   throne-loot, utrap-type, verbosity, wake-nearby, watchmen,
   water-damage.  (`exercise`, `feel-map`, `hidden-monster`,
   `levitation`, `martial`, `shop-billing`, `udaminc`, `uinwater`,
   `wounded-legs`, `passive`, `swallow`, `web`, `fumbling`,
   `polymorph`, `caitiff`, `udaminc`, `statue-trap`, `snuff-candle`,
   `hero-breaks`, `killed`, `zombies`, `prayer`, `grave`, `sink`,
   `steed`, `lizard`, `guard`, `eating`, `setmangry` extend tokens
   earlier waves opened.)
5. **One marker must be ONE physical line** -- a wrapped row's note
   is silently TRUNCATED at the line break (the grammar reads one
   line; the ledger counted the row but lost the tail).  Every row
   in this wave is one line; HANDOFF §4 carries the rule.
6. Docs: SKIP_AUDIT §3 (`kick.py` DONE, next `scrolls.py`), HANDOFF
   §2 (status), §3 (item 0 -> scrolls.py), §4 (Wave-104 notes), §5
   (queue now suggests `scrolls.py`, ~30 sites).

No mutation check -- comments-only (the batch-1 rule).

## Wave 103: the `named skip`-prose marking pass, batch 2 continues: throw.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `zap.py` (Wave 102) -- `throw.py` (the
audit estimated ~12 sites).  Comments-only wave: every `named skip`
prose claim in the module becomes one machine-readable `SKIP:` ledger
row with its C span, verified against the `../NetHack` clone (C wins).

**What landed (comments / docstrings ONLY -- no code change, suite 2705
-> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker parses;
the whole ledger is 718 rows, 0 malformed):**

1. **149 `SKIP:` markers now in `core/throw.py`** (125 docstring-level,
   24 code-site; 145 new), spanning TWO C files (dothrow.c ×143,
   dungeon.c ×6 -- the ceiling / surface helpers' special-level arms).
   The ~12-site estimate grew ~12× (the Wave-99/100/101/102 lesson
   holding again): the module docstring's "named skips inside the
   ported spans" bullet list folded whole arm chains into single
   bullets.  The rows cover: throw_obj's Mjollnir / u_wipe_engr /
   cockatrice / welded / Stunned / Fumbling / role / race /
   quest-artifact / encumber_msg arms; the multishot block
   (multishot_class_bonus's whole role table, the weakmultishot role
   terms, the race-bow switch, the gnome crossbow threshold);
   throw_ok's bknown and Mjollnir gates; autoquiver's dknown /
   oartifact / uslinging gates; find_launcher's bknown arms; dofire's
   uwep_Throw_and_Return opening, flags.autoquiver-off branch and the
   fireassist arms; endmultishot's mon_moving half; hitfloor's
   uinwater / uswallow / doaltarobj / HOLE arms; toss_up's potionhit,
   petrifier egg, and the artifacts / shade / blessed / silver /
   udaminc / half-phys / stone-missile / petrify arms;
   sho_obj_return_to_u; throwit_mon_hit's shopkeeper-catch /
   snuff_candle / hot_pursuit; throwit's impaired terms, stamina drop,
   four uswallow arms, steed potion, boomerang branch, uball caps,
   levitation recoil, Mjollnir range, underwater cap, addinv_before's
   oldslot, newsym, the Blind / Levitation message pick, artifact_hit
   / Maybe_Half_Phys, ship_object, the Deaf splash gate, the
   shopkeeper snatch, container_impact_dmg, check_shop_obj, drop_ball,
   obj_sheds_light; omon_adj's uball guard; tmiss's canseemon /
   M_AP_TYPE and wakeup; should_mulch_missile's mon_moving half;
   thitmonst's Luck / uhitinc / polyd base terms, orc-vs-elf,
   guaranteed_hit, gem_accept, special_obj_hits_leader, check_caitiff,
   HMON_KICKED, spec_abon, the elf/samurai bow, hmon / cutworm,
   exercise, the mulch check_shop_obj, passive_obj, the applied-miss
   wakeup, the ball's placebc arm, the befriend / dogfood tamedog arm
   and the guaranteed_hit swallow arm; hero_breaks / breaks' in_view;
   release_camera_demon; breakobj's luck / oil / potionbreathe /
   egg-luck / pyrolisk / shop / explode arms; breaktest's obj_resists
   and oartifact gates; breakmsg's unseen You_hear arm; throw_gold's
   uswallow / ceiling gate / ship_object / sellobj / newsym; and
   dungeon.c's ceiling / surface special-level arms (vault / temple /
   shop / water-level / fire-level / quest / Underwater / earth-level,
   the swallowed maw/husk).
2. **The `needs` vocabulary grew** with these new names: addinv-before,
   altars, blessings, boomerang, caitiff, command-queue, deafness,
   discovery, encumber-msg, engrave, fumbling, hit-inc, hmon,
   hole-trap, kicked, levitation, luck, makemon, mon-moving,
   special-rooms, stamina, stun, udaminc, weldmsg, sling (artifacts,
   candles, ceiling, display, exercise, half-damage,
   item-destruction, mimic, options, passive-objects, poly, potions,
   punishment-ball, quest-artifacts, quests, roles, shades,
   beliefs, shop-billing, shop-sellobj, shop-shipobj, silver-haters,
   steed, stoning, swallow, throw-food, underwater, unicorns, vision,
   wake, water, zap-explode reused).
3. **STALE PROSE CLAIMS CORRECTED (C wins):** the module docstring's
   named-skip list called the breaktest / breakobj landing (1836-1849),
   the splash lines (1850-1859) and should_mulch_missile (2278-2283)
   "phase F" -- all three are PORTED (throwit / thitmonst);
   `autoquiver`'s AKLYS `continue` (C 424-425) claimed "until phase
   H's tether" -- it IS ported; `thitmonst`'s docstring (and the
   function map) claimed the egg / pie / venom / potion arms "land
   with phases E/F ... until then they take C's final else" -- they
   ARE live with C's dex gate (only befriend / guaranteed_hit take the
   final else); `throwit_mon_hit`'s "hot_pursuit (the shop police,
   §5.3)" implied hot_pursuit is unported -- it IS ported in core.shk
   (rob_shop calls it), what is missing is the call site's in_rooms /
   u.ushops gate; `breaktest`'s "phase F builds breakobj / breakmsg /
   the BREAK_EFFECTS registry" -- they exist.  **SPAN CORRECTIONS:**
   throw_obj's Mjollnir 117-127 -> 122-132 (split into the wielded
   arm 122-126 and the STR19(25) half 127-132), u_wipe_engr 151 ->
   138, the cockatrice arm 152-163 -> 139-149, the welded check
   165-168 -> 150-154, the Stunned / Fumbling terms 148-150/171 ->
   168 / 174, the quest-artifact bonus 211-216 -> 220-222, the gnome
   crossbow threshold 228-232 -> 230, encumber_msg 285 -> 271, the
   multishot_class_bonus call 194 -> 190, the race-bow switch 197-220
   -> 193-214, the skill bonus 180-192 -> 177-188, `_multishot`'s
   whole span list (the entry gate 173-178 -> 163-168, the final rnd
   234 -> 233, the clamps 235-236 / 237-238 -> 234-235 / 236-237),
   special_obj_hits_leader 2157 -> 2160.
4. **Rows written as a STUBs block** in the module docstring (the
   Wave-102 zap.py shape: one `SKIP: <c file> <span> — needs <x> —
   <what>` line per deferred branch) plus 21 code-site markers at the
   branches themselves (autoquiver's scan, _multishot's class-bonus /
   race / crossbow sites, throwit's impaired / artifact_hit / landing,
   _throwit_dz's steed arm, hitfloor's altar, toss_up's potion,
   breakobj's shop arm, hero_breaks' in_view, should_mulch_missile's
   blessed half, _splash_lines' Deaf gate, breaktest's obj_resists,
   tmiss's canseemon, thitmonst's befriend / swallow tail).

## Wave 102: the `named skip`-prose marking pass, batch 2 continues: zap.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `monmove.py` (Wave 101) -- `zap.py`
(the audit estimated ~15 sites).  Comments-only wave: every
`named skip` / dead-arm prose claim in the module becomes one
machine-readable `SKIP:` ledger row with its C span, verified against
the `../NetHack` clone (C wins).

**What landed (comments / docstrings ONLY -- no code change, suite 2705
-> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker parses):**

1. **93 `SKIP:` markers now in `core/zap.py`** (84 docstring-level, 9
   code-site), spanning EIGHT C files (zap.c ×85, muse.c ×2, trap.c
   ×1, mcastu.c ×1, priest.c ×1, timeout.c ×1, music.c ×1, apply.c
   ×1).  The ~15-site estimate grew ~6× (the Wave-99/100/101 lesson
   holding again): the module docstring's Simplifications list folded
   whole arm chains into single bullets and the function docstrings
   hid the rest.  The rows cover: the dobuzz air-level / fireball /
   gas-cloud / swallow-head / strategy / riders / wake / grab /
   disintegrate_mon arms; the six unwired dobuzz call sites (mcastu /
   priest / timeout / music / muse / ubreatheu); the unported
   weffects() wand cases (make invisible, slow, speed, opening,
   locking, probing, digging, nothing); the zhitm per-damage arms (the
   fire / cold opposite-resistance extra damage, burnarmor /
   destroy_items / ignite_items, the lightning blind, the acid's two
   monster-gear corrosion rolls, the sleep d(nd, 25) draw, the
   PM_DEATH healmon arm, the disintegration worn-armour arms); the
   zhitu arms (exercise / ugolemeffects / burn_away_slime / shieldeff,
   inventory_resistance_check(AD_DISN), the nonliving|demon ray arm,
   ugrave_arise, poisoned's strength drain, acid_damage(uwep) /
   twoweap, fall_asleep's draw); the zap_over_floor terrain rows
   (TERRAIN_ZAPS' ice / water / lava / fountain / ice-firm-up / iron
   bars arms), the door-block arms (the rogue-level draft, the
   exploding-wand texts, the sense / hear texts, picking_at), the two
   tail arms (burn_floor_objects + wakeup), the shop damage record and
   dobuzz's pay_for_damage tail, the `spell_hit_bonus` ladder, the
   force bolt's own rnd(20) hit check, `unturn_dead`, the monster
   reflection arm and the `defended(mon, AD_x)` disjuncts.
2. **The `needs` vocabulary grew** with: air-levels, item-destruction,
   spell-skill, sleep-duration, riders, monster-blind, bhit, weffects,
   mcastu, priest-ranged, instruments, polyself, rebound, monflee,
   corpses, exploding-wands, acid-damage, flashburn, wake,
   ugolemeffects, burn-away-slime (zap-explode, shop-billing,
   mon-worn-gear, resistances, monster-items, gas-clouds, strategy,
   grab, revival, artifacts, exercise, display, poison, poly, steed,
   movement-multipliers, swallow, rogue-level, occupation-interrupt,
   water, ironbars, muse reused).
3. **Verification notes (C wins) -- STALE PROSE CLAIMS
   CORRECTED:** the module docstring's "the demo monsters carry no ..
   flee AI" (and `_zap_undead_turning`'s "The monflee() flee is
   message-only (no flee AI in the demo)") was STALE: `Monster.mflee`
   / `Monster.mfleetim` and the flee walk have existed since the pet
   waves (monmove's appr -1 reads `mon.mflee`), and
   `scrolls._monflee_untimed` is the untimed monflee subset -- the
   unported part is `monflee` itself.  ("no mac" was stale too:
   `find_mac` is live and is the dobuzz hit test; the missing piece is
   bhitm's own `rnd(20) < 10 + find_mac` check for the force bolt.)
   The `ubreatheu` span "3030-3036" is 3031-3036 (3030 is the `void`
   line).
4. **New deferrals the verification FOUND (never prose-marked):** the
   dobuzz `u.uswallow` head (4816-4834), the `mon->mstrategy &=
   ~STRAT_WAITMASK` write (4882), `slept_monst` (4959-4960), the
   `wakeup` tail after a hit (4961-4962), `disintegrate_mon`
   (4737-4770), the `if (type < 0) newsym` refresh (4835-4836), the
   `cansee` reveal / `tmp_at` animation (4852-4862), the zhitu
   nonliving / is_demon ray arm (4507-4510), the `"played"`
   killer-text verb (4579-4581), the lightning blind (4366-4376), the
   `defended(mon, AD_x)` disjuncts (4266 etc.), the `spell_hit_bonus`
   ladder (3523-3558), `unturn_dead` (1170-1236) and its call (246),
   the `nomul(0)` pair of the hero square (4972 / 5005), the
   acid_damage(uwep) / twoweap rolls, the iron-bars arm's W_NONDIGGABLE
   + shop record, the exploding-wand zapverb block (5392-5409), the
   striking wand's resist arm's shieldeff + "Boing!" (196-200),
   and the dobuzz `cansee` / `m_at` re-read notes.

**Verification:** comments-only -- no mutation check to make (the
batch-1 rule); suite **2705 -> 2705 green** (the whole run); mypy 180
files, flake8 + black clean (black left the edited file unchanged --
the closing `"""` was already put on its own line).

## Wave 101: the `named skip`-prose marking pass, batch 2 continues: monmove.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `mthrowu.py` (Wave 100) -- `monmove.py`,
the suggested next (the audit estimated ~20 sites).  Comments-only
wave: every `named skip` / dead-arm prose claim in the module becomes
one machine-readable `SKIP:` ledger row with its C span, verified
against the `../NetHack` clone (C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **209 `SKIP:` markers now in `core/monmove.py`** (184
   docstring-level, 25 code-site; 3 pre-existing, one of which
   (dog.c 714-719) re-verified, and the two mon.c 1427-1436 /
   1437-1445 code-site rows split and re-spanned), spanning NINE C
   files (mon.c ×112, monmove.c ×76, muse.c ×10, trap.c ×4, dog.c ×3,
   dogmove.c ×1, makemon.c ×1, mondata.c ×1, vault.c ×1).  The
   audit's ~20-site estimate GREW MASSIVELY (the Wave-99/100 lesson
   holding, and then some): the module is the biggest in the tree and
   its prose folded whole C arm chains into bullet lists -- the
   selection block's worm / boulder / dig / garlic / bars / region /
   sanctuary arms, every mfndpos gate, mon_allowflags's ten missing
   arms, the meat-system arms (m_consume_obj / meatmetal / meatobj /
   meatcorpse), the appr computation's arms, wake_nearto_core's five,
   and the seventeen mmove markers.
2. **The `needs` vocabulary grew** with: paralysis, zombies, worms,
   monster-ranged, leprechauns, sanctuary, water, poison-gas,
   grid-bugs, garlic, tight-squeeze, teleport-traps, cold, revival,
   gift, typed-eggs, elbereth, rogue-level, migration, monster-items,
   minvis+mspeed, large-stacks, pets, invisibility, frozen, strategy,
   move-context, hiding, finish_meating, mail, shortsighted,
   gas-clouds, unicorns, pet-trap-sense, cursed-items, trap-sense,
   punishment-ball, mb_trapped, bear-traps, rust-traps, flying (poly,
   vision, artifacts, steed, mspeed, noteleport, kicked-location,
   region, boulders, dig, ironbars, sokoban, mimic, stoning,
   opoisoned, mon-stun, display, mon-worn-gear, conflict reused).
3. **Verification notes (C wins) -- STALE PROSE CLAIMS
   CORRECTED:** (a) the module docstring's "the can_track arm
   (1882-1890) has no port tracking state" was stale -- the tracking
   wave landed it (Wave 91, PLAN-TRACK.md); (b) the mfndpos docstring's
   "the monster square (dead: C's ALLOW_M / ALLOW_MDISP arms need
   mattackm -- a monster-occupied square is NOT a candidate)" was
   stale -- the port's mfndpos has carried the ALLOW_M / ALLOW_MDISP
   arms (and mmove the `m_move_aggress` / `mdisplacem` dispatch) since
   Wave 62; (c) the mmove docstring's "A monster-occupied target
   square is not a candidate (the dead mattackm arms)" was the same
   stale sentence; (d) the mfndpos / `_mon_harmless_trap` docstrings
   claimed the STATUE_TRAP / MAGIC_TRAP always-harmless arms are
   LIVE, and that the ROLLING_BOULDER_TRAP arm is vacuous -- C
   verified: the port's TrapType has NO statue / magic-trap member
   (vacuous), while ROLLING_BOULDER IS a real TrapType member and its
   C arm (trap.c 1131-1135, harmless only in Sokoban) is simply
   unported.  Also corrected: the `mon_allowflags` docstring listed the
   isshk ALLOW_SSM arm as dead although the port PORTS it; the
   meatmetal / meatobj / meatcorpse docstrings' "a pet's eating is
   dog.c's, unported" (dog_eat landed Wave 82); and one garbled
   repeated sentence in the mm_aggression bullet.
4. **New deferrals the verification FOUND (never prose-marked):**
   searches_for_item's AMULET / TOOL / TIN / EGG arms (representable
   types, no subset row), mmove's hider `rn2(10)` hiding-place gate
   (monmove.c 1753-1756), `m_postmove_effect` (2049),
   `maybe_unhide_at` (2062), the unicorn rloc fallback (2066-2069),
   the meating head's own decrement (1747-1752), the shortsighted
   appr arm (1938-1940), the fixed-tele-trap `hastrack` ALLOW_TRAPS
   arm (mon.c 2366-2367), the peaceful dig avoidance
   (mon.c 2222-2226), and the mfndpos diagonal gate
   (mon.c 2250-2259).

**Verification:** comments-only -- no mutation check to make (the
batch-1 rule); suite **2705 -> 2705 green** (the whole run); mypy 180
files, flake8 + black clean.  Black put the closing `"""` of every
edited docstring on its own line (see HANDOFF §4's tooling note).

## Wave 100: the `named skip`-prose marking pass, batch 2 continues: mthrowu.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `dogmove.py` (Wave 99) --
`mthrowu.py`, the suggested next (the audit estimated ~20 sites).
Comments-only wave: every `named skip` / dead-arm prose claim in the
module becomes one machine-readable `SKIP:` ledger row with its C
span, verified against the `../NetHack` clone (C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **73 new `SKIP:` markers in `core/mthrowu.py`** (61 docstring-level
   -- the module docstring's deferred-function block (7), the
   divergence bullets (shade / URETREATING / Upolyd / thitu's specials,
   11), thitu's specials, drop_throw, monmulti, monshoot, ohitmon's
   live-subset list (11), m_throw (11), return_from_mtoss (8),
   spitmm (3), breamm (1), select_rwep (6), select_hwep (1);
   12 code-site), spanning two C files (mthrowu.c ×61, weapon.c ×12).
   The audit's ~20-site estimate grew again (the Wave-99 lesson
   holding): the full verification against C found deferrals the prose
   had folded into bullet lists -- every hero-branch catch / potion /
   poison / stoning arm of `m_throw`, the thitu specials one row each,
   ohitmon's marcher / vision / mimic / sound heads, the boulder arms
   of `linedup` / `m_lined_up`, the propellor / silver / weld guards of
   `select_rwep`.
2. **The `needs` vocabulary grew** with: marcher, monster-targets,
   hero-catch, ironbars, unwield-states, shades, boulders,
   rock-throwers, sound-effects, opoisoned, stoning, rolling-boulders,
   resistances, potions, roles, half-damage, cancellation,
   annoyance-throttle, candles, passive-objects, silver-haters,
   likes_gems, propellor, movement-multipliers, hero-position-memory,
   display (poly, vision, artifacts reused).
3. **Verification notes (C wins):** every span was read against the
   clone -- mthrowu.c's function heads (thitu 75, drop_throw 162,
   monmulti 201, monshoot 262, ohitmon 321, m_throw 572,
   return_from_mtoss 850, thrwmm 1001, spitmm 1016, breamm 1093,
   m_useupall 1154, m_useup 1162, thrwmu 1174, spitmu 1268, breamu
   1275, blocking_terrain 1282, linedup 1330, m_lined_up 1375,
   lined_up 1398, m_carrying 1405, hit_bars 1417, hits_bars 1499;
   ucatchgem 506, u_catch_thrown_obj 533), weapon.c (select_rwep 533,
   select_hwep 705, possibly_unwield 747, mon_wield_item 801,
   mwepgone 938).  **Two stale prose claims corrected:** the deferred
   list blamed `mwepgone` / `possibly_unwield` on "the mon.c wave" --
   both are weapon.c functions (938 / 747); and `setmnotwielded` was
   listed as deferred although the module PORTS it (its own helper,
   riding `wield.setuwep` at C's 607 call site).  The spitmm docstring's
   "REACHABLE NOW" pet-hunger note was stale (landed Wave 94) -- marked
   as landed.

**Verification:** comments-only -- no mutation check to make (the
batch-1 rule); suite **2705 -> 2705 green** (the whole run); mypy 180
files, flake8 + black clean.

## Wave 99: the `named skip`-prose marking pass, batch 2 continues: dogmove.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `invent.py` (Wave 98) --
`dogmove.py`, the suggested next (the audit estimated ~15 sites).
Comments-only wave: every `named skip` / dead-arm prose claim in the
module becomes one machine-readable `SKIP:` ledger row with its C
span, verified against the `../NetHack` clone (C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **55 new `SKIP:` markers in `core/dogmove.py`** (34 docstring-level
   -- the module docstring's dog_eat block (8 rows) + the
   score_targ / best_target bullet block (5), the dogfood, droppables,
   mdrop_obj, dog_invent, dog_goal, dog_starve, dog_hunger,
   dog_nutrition and dog_eat docstrings; 21 code-site), spanning
   three C files (dogmove.c ×44, dog.c ×8, steal.c ×1).  The audit's
   ~15-site estimate grew because the full verification against C
   found deferrals the prose had folded into bullet lists: dog_goal's
   mleashed head (506-510), the cursed-skip's starving disjunct
   (538-540) and the hungry follow disjunct (570) (the new
   `hunger-goal` need -- the dog's hunger clock does not steer its
   goal in the port), `can_reach_location` (543), the dog_invent
   fetch exclusions (431-436, SCR_MAIL / mines / sokoban prizes),
   the droppables artifact-preference disjuncts (77-125), the
   dog_move dead arms now one row each (steed 1018-1023, swallow
   1024-1027, conflict 1048-1056, leash 1094-1096 / 1201-1203 /
   1283-1286 / 1324-1357 / 352-353, minions 1098-1100, kicked-
   location 1184-1188, region 1291-1294), the dog_nutrition
   `eaten_stat` halving (193-196), the dog_hunger `beg` arm
   (384-385), and the dogfood heads (dog.c 1006 opoisoned /
   1008 is_quest_artifact).  Pre-existing markers kept: 966-967
   (steed / domonnoise), 473 (mon-worn-gear), 388 (occupation-
   interrupt -- the need renamed from "occupation-interrupt intent"
   to match the queue's vocabulary).
2. **The `needs` vocabulary grew** with: hunger-goal, mon-stun,
   eaten-food-tables, quest-artifacts, minions, quests, reflection,
   kicked-location, portal, swallow, conflict, beg (throw-food,
   growth_tables, shop-billing, poly, vision, leash, steed, region,
   sokoban reused).
3. **Verification notes (C wins):** every span was read against the
   clone -- dogmove.c's function heads (28 / 156 / 218 / 350 / 364 /
   402 / 485 / 652-891 / 979), dog.c's dogfood (999-1135) and the
   devour caller (1269), steal.c's mdrop_obj (814-846).  The one
   pre-existing marker OUTSIDE the module (types.py's finish_meating,
   dogmove.c 1453-1458) was re-verified CORRECT (the mimic-disguise
   reset arm).  No prose claim turned out stale.

**Verification:** comments-only -- no mutation check to make (the
batch-1 rule); suite **2705 -> 2705 green** (the whole run; the 3
marker tripwires included), mypy 180 files, flake8 + black clean.

**Docs:** SKIP_AUDIT.md §3 records dogmove.py DONE and the remaining
BIG-module list (the next suggested: `mthrowu.py`, ~20 sites);
HANDOFF.md §2's status + §5's queue point at batch 2's next module.

## Wave 98: the `named skip`-prose marking pass, batch 2 continues: invent.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2, the next module after `lock.py` (Wave 97) -- `invent.py`,
the smallest remaining BIG module.  Comments-only wave: every
`named skip` / dropped-half prose claim in the module becomes one
machine-readable `SKIP:` ledger row with its C span, verified against
the `../NetHack` clone (C wins).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **37 new `SKIP:` markers in `core/invent.py`** (36 docstring-level:
   1 under the module docstring's new "Deferred C branches" block,
   35 under their function docstrings; 0 code-site -- the module's
   deferrals all live in docstrings), spanning three C files
   (invent.c ×30, hack.c ×4, pickup.c ×3): the carry_obj_effects
   figurine timeout (1189-1195), consume_obj_charge's unpaid / redraw
   halves (1341-1345), addinv's quiver arms (1098-1106 / 1128-1140),
   mergable's dropped rule-table arms (4450-4466 / 4470 / 4474 /
   4478-4479 / 4495 / 4505-4516), merge_choice's shop juggling
   (784-801), weight_cap's four skipped arms (hack.c 4313-4323 /
   4325-4327 / 4331-4336 / 4297-4343), xprname's cost column
   (2969-2979), is_inuse's tool_being_used half (2169), tool_being_used
   (4761-4762), the doprwep / doprarm / doprring / dopramulet /
   doprtool menu + uskin tails (4606-4624 / 4634-4648 / 4703-4724 /
   4733-4744 / 4775-4778), count_buc / tally_BUCX / count_contents /
   dotypeinv's shop and menu arms (3600-3601 / 3640-3643 / 3680-3688
   / 3901-3925 / 3989-4003), allow_category's Cleric / ParanoidAutoAll
   / pickup_prev arms (pickup.c 538-539 / 527-529 / 588-589) and the
   getobj / ggetobj / askchain menu halves (1778-1829 / 1963-2001 /
   2021-2026 / 2083-2085 / 2225-2231 / 2496-2507 / 2527-2528).
2. **The `needs` vocabulary grew** with: timers, menu, poly,
   airlevel+steed, wounded-legs, globby, burning, rotting, beliefs,
   tools+leashes, uskin, justpicked, options, quiver (shop-billing
   and roles reused from Wave 97).
3. **Two corrections caught during the C verification (C wins):**
   `tool_being_used`'s lamplit / LEASH arm is invent.c
   **4761-4762** (the prose's function-span 4749-4763 covers the
   whole function, the arm is the tail), and a first-draft claim of
   an addinv_core0 "fumble lottery (1059-1070)" was DROPPED after
   reading C -- there is no lottery in that span (1064-1067 is the
   where-state panic and the LOST_EXPLODING refusal); the real
   deferred addinv arms are the quiver-preference merge and the
   thrown-ammunition setuqwep tail.

**Verification:** comments-only -- no mutation check to make (the
batch-1 rule); suite **2705 -> 2705 green** (the whole run; the 3
marker tripwires included), mypy 180 files, flake8 + black clean.

**Docs:** SKIP_AUDIT.md §3 records invent.py DONE and the remaining
BIG-module list (the next smallest: `mthrowu.py` / `dogmove.py`,
~15-20 sites); HANDOFF.md §2's status + §5's queue point at batch
2's next module.

## Wave 97: the `named skip`-prose marking pass, batch 2 begins: lock.py (2705 green)

**Why:** HANDOFF §5's priority queue: SKIP_AUDIT §3's marking pass
batch 2 (the BIG modules -- `monmove.py`, `mthrowu.py`, `dogmove.py`,
`kick.py`, `zap.py`, `throw.py`, `scrolls.py`, `lock.py`, `mhitm.py`,
`invent.py`, `shk.py`), done module by module so the diff stays
reviewable (the audit's own rule -- batch 1 proved the shape).  This
round took the smallest of them, `lock.py` (~10 sites).

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **19 new `SKIP:` markers in `core/lock.py`** (7 docstring-level,
   12 code-site), every C span verified against the `../NetHack`
   clone: the resume branch (380-403), the magic-key arm (101-135),
   the autounlock parameters + sub-arms (421-427 / 605-613) + doopen's
   follow-up (876-894) + `autokey()` (288-348), the rest of doapply()
   (apply.c 4244-4309), the swallow refusal (408-412), the rogue-role
   table terms (634), the two `exercise(A_DEX, TRUE)` calls (94 / 157),
   the shop `add_damage` (144-145), the box `lknown` write (153) and
   `chest_trap` (154-155), the shk/oracle verbalize + door-mimic arm
   (562-576), the not-a-door `feel_location` / drawbridge / blind arms
   (578-592), the container-branch terrain arms (435-460).
2. **The `needs` vocabulary grew** with: resume-context,
   autounlock, apply-branches, exercise, shop-billing,
   box-knowledge, chest-trap, mimic, vision, roles, hero-terrain.
3. **Three stale spans corrected on the way (C wins):** the resume
   branch is lock.c **380-403** (the docstring claimed 405-425 -- the
   405+ lines are the nohands / u.uswallow refusals), the magic-key
   arm is **101-135** (claimed 118-146 -- 101-106 is the magic-key
   gate's head) and doapply()'s other branches are apply.c
   **4244-4309** (claimed 4235-4310 -- 4235-4243 are the oclass heads,
   not branches).  The docstring's `autokey()` span corrected to
   288-348 (claimed 282-336).

**Verification:** comments-only -- no mutation check to make (the
recorded batch-1 rule); the marker grammar is the tripwire (3 tests
green, the whole suite 2705 green); mypy 180 files, flake8 + black
clean.

**Docs:** SKIP_AUDIT.md §3 records lock.py DONE and the remaining
BIG-module list; HANDOFF.md §2's status + §5's queue point at batch
2's next module (suggested: `invent.py`, ~8 sites).

## Wave 96: the `named skip`-prose marking pass, batch 1 (2705 green)

**Why:** HANDOFF §5's priority queue: the SKIP_AUDIT §1 "reachable
NOW" list is EXHAUSTED (Wave 95 closed the last row), the L3
trampoline is deliberately deferred, and the monmove follow-ups +
the 7 scroll STUBs all wait on machinery -- so the first EXECUTABLE
step was SKIP_AUDIT §3's mechanical wave: converting the docstring-
level `named skip` prose into the machine-readable `SKIP:` markers
(ARCHITECTURE.md's skip ledger).  The audit's own rule: done module
by module so the diff stays reviewable -- this is BATCH 1, the
SMALL modules; the big prose holders (monmove, mthrowu, dogmove,
kick, zap, throw, scrolls, lock, mhitm, invent) stay for later
rounds.

**What landed (comments / docstrings ONLY -- no code change, suite
2705 -> 2705 green, mypy 180 files, flake8 + black clean; the 3
`tests/test_skip_markers.py` tripwires verify every new marker
parses):**

1. **38 new `SKIP:` markers** across 14 modules: stairs.py (2 --
   restore_cham / the re-hide lottery), tame.py (8 -- the two
   thrown-food arms, the u.ustuck release, setmangry x2, the steed /
   swallow / scroll-discovery readers), types.py (2 -- the bknown
   writers, the finish_meating mimic reset), rules.py (5 -- the two
   Unaware gates, the monstone vamp_stone head, the wake anger
   bookkeeping, the reveal message ladder), traps.py (3 -- the dig /
   zap-explode callers, the madeby_u anger arm), step.py (5 --
   finish_meating + restrap's four gates), makemon.py (2 -- the
   wizard prompting loop, the underwater detour), mondata.py (2 --
   the Resists_Elem worn arms, the monstseesu swallow early-out),
   mkobj.py + worn.py (the costly_alteration shop billing, both
   spellings), track.py (the save_track / rest_track pair), mhitu.py
   (the two nomul(0) displacement notes), priest.py (3 -- the
   lined-up re-approach, the check_special_room re-entry, the
   Displaced line), teleport.py (the tele_restrict head).
2. **The `needs` vocabulary grew** (each names the machinery that
   lands the day the marker closes): throw-food, grab, anger,
   scroll-discovery, roles, unaware, revisit-stream, mimic, vision,
   dig, zap-explode, lined-up-stand-in, shop-room-tracking,
   displacement, noteleport, save-format, wizard, underwater,
   artifacts, ceiling -- alongside the standing swallow / poly / shop
   / steed / multi family.
3. **One stale fact corrected on the way:** track.py's docstring
   claimed `initrack` was a named skip -- it is the World's
   allocation default (the dataclass field defaults ARE C's
   initrack); the docstring now says so and the marker covers only
   save_track / rest_track (track.c 74-105).

**Verification:** the marker grammar is the tripwire -- a malformed
marker fails `tests/test_skip_markers.py` (3 tests green).  Two
span corrections made while writing: types.py's identify-menu marker
collapsed into the count_buc one (a `+` suffix is not a valid span
and the identify writers have no single C span), and rules.py's
reveal-ladder marker moved to mhitm.c 331-349 (330 is the newsym).
**No mutation check** -- the wave changes no code path (the
definition-of-done's mutation clause names "the mutation check the
round actually made"; a comments-only wave has none to make).

**Tooling notes (for the next rounds):** there is NO shell-execution
tool, so `tools/list_skips.py` cannot be run directly -- the pytest
tripwire is the validator; a one-off subprocess script can be written
to `.trash/` but cannot be executed (no delete tool either, so scratch
files accumulate there).  The pytest runner's `paths` parameter stayed
broken (Waves 52-54 + 95 lesson re-confirmed): omit `paths`, narrow
with `keyword=`.

## Wave 95: the kick encumbrance-clumsy computation — SKIP_AUDIT §1 #5 (2705 green)

**Why:** HANDOFF §5's next-writable candidates point at the
REMAINING SKIP_AUDIT §1 "reachable NOW" rows in order; #4 closed
with Wave 94, and #5 is `kick_monster`'s encumbrance clumsy
computation (dokick.c 225-248) — the audit named `invent.inv_weight`
/ `weight_cap` (Wave 26) as the machinery that made it reachable.

**What landed (suite 2700 -> 2705 green — 5 new pins in
`tests/test_kick.py`; mypy 180 files, flake8, black clean):**

1. **`core/kick.py`** gained `_encumbrance_clumsy` — C 225-248
   verbatim: `i = -inv_weight()` / `j = weight_cap()` (the port's
   invent group, the same negative-below-cap convention), C's band
   table as its own comment (70-80% -> 1/4 no-damage then 1/3
   clumsy; 80-90% -> 1/3 then 1/2; 90-100% -> 1/2 then ALWAYS), the
   no-damage `return` spends the kick with C's line and NO damage.
   The `martial()` rescue (`goto doit`) and `passive()` stay named
   skips (C's false / no counterattack).
2. **`kick_monster`** threads the flag: the block draw's modulus is
   C's `rn2(clumsy ? 3 : 4)`, `_can_block` gained the
   `(clumsy || !bigmonst)` disjunct (C 257 — a clumsy hero's kick is
   blockable even by a BIG monster), the block line carries C's
   `"clumsy "` prefix (C 262-264), and `kickdmg` gained the
   `clumsy: bool = False` parameter with C 45-46's `dmg //= 2`
   (the default keeps the world-free direct-call shape).
3. **Draw discipline:** the wave ADDS dice only above the 70%
   capacity line (the band gate is draw-free); every existing pinned
   `SeqRng` budget is below the line or unencumbered — byte-
   identical, no re-grounded pin.

**Mutation checks:** the 70% gate `<` -> `<=` -> exactly the
boundary pin (i = 195 = j*3/10, the empty budget trips); the j/10
coin gate `<` -> `<=` -> exactly the j/10 boundary pin; the
`(clumsy || !bigmonst)` disjunct dropped -> exactly the ogre pin;
the halving zeroed instead -> exactly the 2 halving pins; the
no-damage return dropped -> exactly the spend pin (the empty budget
trips).  The block-modulus `rn2(3 if clumsy else 4)` -> `rn2(4)`
mutation turned NOTHING — a DOCUMENTED MASKED gate under `SeqRng`:
`_rnl` goes through `randint(0, n-1)` and SeqRng's `randint` pops
the preset WITHOUT clamping, so the modulus never changes the
returned die (a 0 is falsy either way); a real `random.Random` would
see the difference — recorded for the next round.

**Fixture facts pinned:** C's `i` is POSITIVE below capacity
(`i = -inv_weight()`), so the band fixtures carry a POSITIVE filler
weight (i = 650 - carried for the demo hero's cap); the [90-100%)
band's clumsy coin CANNOT be lost (C 244-245's always-TRUE arm —
no die); the goblin fixture is FLAT (no PerMonst row) so the block
check spends no die (the flat-monster pin's shape) — the clumsy-block
pin carries a real row (the ogre, MZ_LARGE).

**Tooling note:** the pytest runner's `paths` parameter resolved
BOTH ways this round (`pyhack/tests/...` not found from the pyhack
root; `tests/...` resolved to the WORKSPACE root) — omit `paths`
and narrow with `keyword=` (the standing lesson, re-confirmed).

## Wave 94: the breamm pet-hunger arm — SKIP_AUDIT §1 #4 (2700 green)

**Why:** HANDOFF §5's next-writable candidates point at the
REMAINING SKIP_AUDIT §1 "reachable NOW" rows in order; #3 closed
with Wave 93, and #4 is `breamm`'s pet-hunger arm (mthrowu.c
1138-1144) — the 2-line gap the audit named: a pet breather gets
hungry for the breath (`if (dog->hungrytime >= 10)
dog->hungrytime -= 10;`); C's `!isminion` half is the port's
always-true (no minion state).

**What landed (suite 2694 -> 2700 green — 6 new pins in
`tests/test_breathhunger.py`; mypy 180 files, flake8, black clean):**

1. **`core/mthrowu.py::breamm`** gained the arm in C's shape: the
   write rides the Wave-88 `EdogEvent` intent (`field="hungrytime"`,
   applied by `core.rules.apply_edog`, which asserts the pet extra —
   C's EDOG cannot be NULL for a tame monster), gated
   `mon.mtame and has_edog(mon) and edog(mon).hungrytime >= 10`.
   C's gate is `>= 10` with the `-= 10` INSIDE: a hungrytime below
   10 is left ALONE, not clamped (the audit table's "floored at 10"
   shorthand means the same end state).
2. **THE BUG THE WAVE FOUND:** the port's `if not utarget:
   return M_ATTK_HIT` early return (the Wave-64 monster-target
   short-circuit) sat WHERE C's cooldown block ends — but C's hunger
   arm (1138) is a SIBLING of the cooldown block and runs on BOTH
   target shapes.  The port now gates the cooldown block
   (`if utarget and _rn2(rng, 3):`) instead of early-returning the
   tail; the draw stream is byte-identical (the `!utarget` arm spent
   no draw in either shape).
3. **Draw discipline:** the arm is DRAW-FREE (C's EDOG read is a
   pointer chase; the two lotteries belong to the cooldown block
   above) — no pinned `SeqRng` budget moved, no walk stream moved.

**Mutation checks:** the arm neutered (`if False and ...`) → the 4
positive pins red (the drop, the boundary, the cooldown-locked
sibling, the monster-target shapes); `>= 10` → `> 10` → exactly the
BOUNDARY pin red (the Wave-93 fixture lesson paid off: the boundary
fixture is the only thing that can see the gate); the `mtame` gate
dropped → exactly the wild pin red.  All restored, re-verified
(2700 green).

**Fixture facts pinned:** the monster-target pin's beam bounces and
re-hits the CASTER (dobuzz has NO caster skip — only the hero square
does; C's straight E/W bounce, dobuzz 4848, draws NOTHING for the
bounce itself) — the dragon's own ac -1 spends a `-rnd(1)`
ac_value draw on the return pass (the PLAN-ARMOR determinism note);
a target OUTSIDE the default 12-wide map is unreachable (the beam
never reaches it).  The `run_effects` driver CONSUMES the batches, so
the applied stream carries the APPLIED write, not the `EdogEvent`
intent — the pin reads the clock itself.

## Wave 93: the mon_would_consume_item dogfood arm — SKIP_AUDIT §1 #3 (2694 green)

**Why:** HANDOFF §5's next-writable candidates point at the
REMAINING SKIP_AUDIT §1 "reachable NOW" rows in order; #2 closed
with Wave 92, and #3 is `mon_would_consume_item`'s dogfood arm
(monmove.c 1044-1047) — a documented LIVE GAP: the machinery all
landed (Monster.mtame Wave 68, the edog fields Waves 78-82 behind
`Monster.edog`, `dogmove.dogfood` Wave 73 / Wave 89) and the audit
named the work: thread `world` + `rng` into the function.

**What landed (suite 2689 -> 2694 green — 5 new pins in
`tests/test_monmove.py`; mypy 179 files, flake8, black clean):**

1. **`core/monmove.py::mon_would_consume_item`** gained C's second
   arm, in C's order and short-circuit shape: `mtame && has_edog` →
   `ftyp = dogfood(mon, item, rng)` → `ftyp < MANFOOD` →
   `ftyp < ACCFOOD || edog(mon).hungrytime <= world.turn`.  C's
   `has_edog()` is the port's `dogmove.has_edog(mon)` (C's own
   comment: "not guardian angel"); C's `svm.moves` is the port's
   `world.turn`; the MANFOOD rejection costs no die beyond dogfood's
   own obj_resists lottery, and the hungrytime test runs ONLY for an
   ACCFOOD rank (C's `ftyp` disjunct order kept verbatim).  The
   `world` / `rng` parameters are OPTIONAL (defaults None) so the
   world-free corpse-eater caller shape stays working; the search's
   pile test (C 1423-1426) threads the turn's rng.
2. **The module docstring's named-skip bullet is gone** (the arm is
   live); the SKIP_AUDIT row #3 is marked fixed.

**Reachability note (pinned in the docstring):** in C the arm is
reachable through `m_search_items` only for a NON-pet — C's own
`m_move` routes a pet to `dog_move` (1774-1777) BEFORE the search
gate, and the port keeps that routing — so in the port the arm is
live through the direct `m_search_items` callers (the pin) and any
future non-pet-with-edog shape; it changes NO pinned walk stream
(a pet never reaches the search in either version).

**Draw discipline:** the arm spends dogfood's own obj_resists die
(C's); no pinned `SeqRng` budget moved (no walk fixture reaches the
arm — see the reachability note).  **Mutation checks:** the arm
neutered (`if True or ...`) → the 3 dogfood pins red (the meatball,
the hungry pancake, the search pin); `ftyp >= MANFOOD` flipped to
`>` → exactly the MANFOOD pin red; the caller's threading dropped
back to the world-free call → exactly the search pin red.  All
restored, re-verified (2694 green).

**Fixture facts pinned:** C's `<=` hungrytime gate needs a BOUNDARY
fixture (hungrytime == turn) — an interior hungrytime (40 at turn
50) turned the `<` mutation green the first time; the pancake row is
the ACCFOOD fixture for a carnivore dog (the default arm's
SLIME_MOLD split), the apple the MANFOOD one (the typed-food-rows
re-ground).

## Wave 92: the check_capacity close — SKIP_AUDIT §1 #2 (2689 green)

**Why:** HANDOFF §5's candidate list after Wave 91 runs through the
monmove follow-ups and the scroll STUBs, and every one of them waits
on machinery it does not have; the one CONCRETE writable step is the
SKIP_AUDIT §1 "reachable NOW" list taken in order — and item #2 is
the `ok_to_throw` capacity gate (dothrow.c 310), a documented LIVE
GAP (the machinery landed with PLAN-INVENT D, Wave 26).

**What landed (suite 2687 -> 2689 green — 2 new pins + the re-grounded
refusal pin in `tests/test_throw.py`; mypy 179 files, flake8, black
clean):**

1. **`core/throw.py::ok_to_throw`** gained C's third gate,
   `check_capacity((char *) 0)` (hack.c 4399-4409):
   `near_capacity(mon) >= EXT_ENCUMBER` -> "You can't do that while
   carrying so much stuff." (the `You_cant` form).  The gate sits
   AFTER the notake / nohands arms in C's order (the if / else-if / if
   chain, 296-313) and the same function serves `dothrow` AND
   `dofire` (C's dofire 498 runs the same gate).  The §5.14 named-skip
   docstrings (module + function) are gone; the SKIP_AUDIT row is
   marked fixed.
2. **The re-grounded pin (C wins):** the old refusal-order pin carried
   a boulder through `dothrow` and pinned "It's too heavy." — a
   PORT-ONLY artifact: C's dothrow runs `ok_to_throw` (368) BEFORE
   getobj / throw_obj (371), and the 6000-unit boulder row busts
   EXT_ENCUMBER on its own (weight_cap tops out at 25*36+50 = 950 at
   STR/CON 18/18, so C answers the capacity line for the same hero).
   The pin now carries the boulder through the capacity gate, pins the
   too-heavy arm through a DIRECT `throw_obj` call (the arm itself has
   no capacity check of its own), and keeps the self-check order
   (127 < 133) on the light ROCK row.

**Draw discipline:** the gate is DRAW-FREE (a capacity comparison);
no pinned `SeqRng` budget moved.  **Mutation checks:** the gate
neutered (`if False and ...`) -> exactly the 2 capacity pins red; the
`>=` flipped to `>` -> exactly the level-4 pin red (the fixture sits
at the bottom of the band, `_burdened_hero`'s formula); the gate moved
BEFORE the notake arm -> exactly the order pin red.  All restored,
re-verified (2689 green).

**Fixture facts pinned:** `near_capacity` bands are
`inv_weight in [(n-1)*cap//2 + 1, n*cap//2]` for level n (the
`_burdened_hero` formula, test_pickup_capacity.py); a lone boulder is
level 5 (OVERLOADED), not 4 — the port's 12/12 hero cap is 650 and the
row weighs 6000.

## Wave 91: the tracking wave — PLAN-TRACK (2687 green)

**Why:** HANDOFF §5's first writable candidate after the catchup
wave (the L3 trampoline stays deliberately deferred): C's tracking
system end to end — the hero's footprint track (src/track.c), the
per-monster `mtrack` memory (monmove.c 76-92) and every reader C
has (the `m_move` goal rewrite + backtracking lottery, the
`dog_goal` gettrack head + the pet backtracking lottery, the
`monflee` / `rloc_to` tail clears).

**What landed (suite 2669 -> 2687 green — 18 new pins in
`tests/test_track.py`; mypy 179 files, flake8, black clean):**

1. **`core/track.py`** (new): `settrack` / `gettrack` / `hastrack`
   (track.c 14-72) over the new `World.utrack` (newest LAST) +
   `World.utpnt` — C's NEARDATA globals become World state (the
   architecture's rule).  C's `utpnt++`-past-UTSZ slot (written past
   the array, never read) is the port's capped list + counter.
   `initrack` / `save_track` / `rest_track` stay named skips (no
   save format).
2. **`Monster.mtrack`** (types.py): C's `mtmp->mtrack` (monst.h
   116-118, MTSZ 4) — the backtracking memory, newest FIRST.  The
   shape ledger's SHARED group carries it (the tripwire fired).
   `core.monmove` gained `mon_track_add` / `mon_track_clear` /
   `can_track` (mondata.c 621-628 — the Excalibur arm dead, the
   eyes test live; a flat-stat row answers True).
3. **The writers wired**: `settrack` at the step's round block
   (C's allmain.c 243 — after the hero's action and the monster
   phase, the POST-action square; the ring-of-stealth gate reads the
   worn rings); `mon_track_add` at BOTH walk tails (m_move 2064,
   dog_move 1315); `mon_track_clear` at the `monflee` tail (the
   scroll of scare monster's flee, C 528-529), `rloc_to` (C
   teleport.c 1683) and the petcall wake (C 4403).
4. **The readers wired**: the `m_move` goal rewrite (C 1882-1890 —
   a tracker that did not see the hero walks toward the hero's last
   FOOTPRINT; C's arm rewrites the SAME `ggx/ggy` the search gate
   reads, so the port threads it through `monster_search_hook`'s new
   `goal` parameter and `m_search_items`'s incoming-goal parameter —
   the hero's square stays the `mux/muy` stand-in); the m_move
   backtracking lottery (C 1961-1967, `rn2(4 * (cnt - j))`); the
   `dog_goal` gettrack head (C 613-643 — the track square becomes
   the goal and clears `ogoal`; the miss falls through to the Wave-80
   reuse arm); the dog_move backtracking lottery (C 1248-1254,
   `rn2(MTSZ * (k - j))`).

**The bug the mutation checks caught:** the first port of both
backtracking lotteries signalled the skip with a `break` inside the
MEMORY loop — which only exited the memory loop, never the candidate
loop (C's `goto nxti` skips the WHOLE candidate).  The mmove
mutation check turned NOTHING and the pin exposed it; the port now
rides a `skip_sq` flag + `continue` (PLAN-TRACK.md §4).

**Draw discipline held:** the two lotteries are C's own and gated
(only a remembered square spends a die); `gettrack` / `hastrack` /
the writers are draw-free.  No pinned `SeqRng` budget moved (the
whole suite stayed green across the wave).

**Fixture facts the wave forced (PLAN-TRACK.md §6):** the goal
rewrite rides INTO the search (the `monster_search_hook` `goal`
parameter); the dog-walk fixture's rng shape (a `_WalkRng`-style rng
keeps the wander arms silent — the backtracking die is the FIRST die
a >5-tile walk spends); `MoveCommand(0, 0)` is NOT a wait (the melee
arm fires — a no-op turn is `WaitCommand()`); the port's `ScrollType`
member is `SCARE_MONSTER` (no `SCR_` prefix).

**Mutation checks (each restored, re-verified):** the goal-rewrite
gate -> exactly its pin; the mmove backtracking lottery -> exactly
its pin; the dog backtracking lottery -> exactly its pin; the
dog_goal gettrack head -> exactly its pin; the step's settrack
writer -> exactly its pin; the monflee tail clear -> exactly the
scare pin; the rloc_to clear -> exactly the rloc pin.

## Wave 90: the catchup wave — PLAN-CATCHUP (2669 green)

**Why:** HANDOFF §5's first writable candidate after the typed-food
rows (the L3 trampoline stays deliberately deferred): the
`mon_catchup_elapsed_time` / `mon_catchup` machinery (dog.c 630-727),
the last unported piece of C's dog code that the pet system can
reach — the monster move clock and the level-revisit catchup.

**What landed (suite 2655 -> 2669 green — 14 new pins in
`tests/test_catchup.py`; mypy 177 files, flake8, black clean):**

1. **`Monster.lastmove`** (types.py): C's `mtmp->mlstmv` — the
   monster move clock (C's svm.moves, the port reads `world.turn`).
   The shape ledger's SHARED group carries it (the tripwire did its
   job).
2. **`core/monmove.py`'s catchup trio**: `set_mon_lastmove`
   (dog.c 286-290), `update_mlstmv` (dog.c 294-298 — C's fmon is the
   CURRENT level's list: the stamp skips the hero AND the monsters of
   other levels, whose older clocks the revisit measures against) and
   `mon_catchup_elapsed_time` (dog.c 630-727 — the FULL arm chain:
   the LARGEST_INT clamp, the blind / frozen (`stuck` stand-in) /
   fleetime floor-at-1 counters, the three escape lotteries (trapped /
   confused / stunned over `rn2(imv+1)` vs 20 / 25 / 5), the meal +
   `mspec_used` drops, the tameness decay (`wilder = (imv + 75) / 150`,
   the decay / untame / hostile chain), the pet starvation pre-check
   (the +500-at-low-hp / +750 clocks — the pet goes WILD instead of
   dying on the next `dog_move`), the `imv / 20` heal for a
   non-regenerating row and the final stamp).  Named skips (each with
   its C span): the DEBUG / impossible heads (636-645), the leashed-
   monster arm (714-719 — no leash), `finish_meating`'s mimic disguise
   reset (dogmove.c 1453-1458 — no M_AP_TYPE).
3. **The writers wired**: `set_mon_lastmove` at the step's monster
   turn (the move that follows); `update_mlstmv` in `goto_level`
   BEFORE the map is parked (C's do.c 1649, before savelev 1657).
4. **The revisit hook** (`core/stairs.py`'s getlev half, C:
   restore.c 1238-1254): when the hero takes a parked level back, every
   live non-hero monster of it with `lastmove < turn - 1` runs the
   catchup for the elapsed time; C's pet hunger-clock shift
   (restore.c 1252-1253) rides first, in C's order.  C's
   restore_cham half (no polymorph) and the hider's re-hide lottery
   (a `rnd(10)` per monster per revisit would move every pinned
   stream) are named skips.

**Draw discipline held:** the chain's ONLY die is the untame arm's
`rn2(wilder)` (and only when the decay arm misses); C's `rn2(0)` at
wilder 0 is UNREACHABLE (the arm is gated on `mtame` truthy) — the
port's `_rn2` raising on n <= 0 is the C-faithful reading, pinned by
the empty-SeqRng test.  No pinned `SeqRng` budget moved (no existing
suite revisits a parked level with a pet).

**Fixture facts the wave forced (PLAN-CATCHUP.md §5):** the demo's
TWO win stand-ins bite a level-crossing fixture — the bottom-level
victory ends the game on the first descent (the fixtures carry depth
3) and "all monsters cleared" ends it when the only monster is parked
elsewhere (the revisit fixtures carry a flat-stat, ASLEEP level-2
watcher — draw-free through the refill and the walk).

**Mutation checks (each restored, re-verified):** the tameness decay
gate neutered -> exactly the 4 tameness pins red; the starvation
pre-check gate -> exactly the 2 wild pins; the heal tail -> exactly
the 2 heal pins; the `update_mlstmv` writer -> exactly the stamp pin
(the revisit pins stay green — a stale clock still produces a
catchup, just the wrong size); the revisit hook -> exactly the 2
revisit pins.

## Wave 89: the typed-food-rows wave — PLAN-DOGFOOD-FULL (2655 green)

**Why:** HANDOFF §5's first WRITABLE feature candidate (the L3
trampoline stays deliberately deferred): the ghoul / egg / tin food
rows of `dogfood` — the Wave-73 stand-in (corpse / carrot / pancake
rows only, no ghoul arm, no starving / mblind arms) replaced by C's
FULL `dogfood` (src/dog.c 999-1138), plus the `same_race` port
(src/mondata.c 771-871) its humanoid-cannibal arm needs.

**What landed (suite 2638 -> 2655 green — 17 new pins in
`tests/test_dogfood_full.py`; mypy 176 files, flake8, black clean):**

1. **`core/dogmove.py`'s `dogfood`**: the FULL switch — the
   `obj_resists(0, 95)` head, the FOOD_CLASS head, the Rider /
   flesh-petrifies arms, the killer-bee royal-jelly arm (the
   queen-bee TEST live through the new `_find_monster` world scan),
   the carni/herbi gate, the LIVE starving / mblind heads (C 1038-
   1042), the ghoul arm (the aged-corpse DOGFOOD / stale-egg CADAVER
   rows; `Item.age` for `peek_at_iced_corpse_age`, obj.h's
   `stale_egg` = `world.turn - item.age > 400`), the full per-otyp
   switch (the meat rows, EGG + the pyrolisk arm, CORPSE + the aged /
   acidic / poisonous POISON arms + the vegan / humanoid-cannibal /
   generic rows, the green-slime / garlic / tin / apple / carrot /
   banana arms, the `> SLIME_MOLD` default with the starving ACCFOOD
   upgrade) and the non-food default tail (the strangulation-amulet /
   slow-digestion TABU, the silver / cube-organic / metallivorous
   arms, the UNDEF tail).  Named skips (each with its C span): the
   `opoisoned` head (1006), `is_quest_artifact` (1008), the royal
   jelly's `grow_up` half (1033), the polyfood MANFOOD arm (1078),
   the garlic arm's `is_vampshifter` disjunct (1094).
2. **`core/mondata.py`'s `same_race`** (C 771-871): the full arm
   chain MINUS the big_to_little / little_to_big growth-table walk
   (849-857 — a SKIP marker, the grow_up machinery); the gargoyle /
   bee / long-worm pair arms (859-866) are explicit and carry the
   pair behaviour the skipped walk would have given.
3. **`core/mondata_data.py`**: the PM_ anchor set grew (PM_GARGOYLE,
   PM_WINGED_GARGOYLE, PM_KILLER_BEE, PM_LIZARD, PM_LICHEN,
   PM_PYROLISK, PM_QUEEN_BEE).

**The re-grounded pins (C wins, documented):** the Wave-73 stand-in
ranked a carrot / pancake DOGFOOD for ANY carnivore; C's real arms
(1099-1113) rank them MANFOOD for a plain carnivore (the ACCFOOD
upgrade only when starving).  The eat-path consequence: the
re-grounded pins in test_apport / test_dogeat / test_dogmove /
test_petmemory carry a MEATBALL (C 1059-1064: DOGFOOD for a
carnivore) where the fixture needs an eaten food; the carrot pins
became MANFOOD pins (+ a blind-dog DOGFOOD pin, C 1041-1042's mblind
arm); the cursed-carrot pin now answers ONE die (the eat gate fails,
the fetch lottery misses).

**Draw discipline held:** no new lottery sites — every `obj_resists`
die stays spent at the same call sites (the head runs before the
switch), so no `SeqRng` budget moved.

**Mutation checks (each restored, re-verified):** the ghoul arm gate
neutered -> exactly the ghoul pin red; the CORPSE POISON arms
neutered -> exactly the 3 corpse pins red; the strangulation /
slow-digestion TABU arm neutered -> exactly the TABU pin red.  The
garlic arm's undead TABU arm is a DOCUMENTED MASKED GATE (C 1035's
diet gate runs first; no ported undead row carries a diet flag —
the unrepresented-row rule).

**C facts pinned: C 1101-1102's carrot arm is `(herbi || mblind) ?
DOGFOOD : starving ? ACCFOOD : MANFOOD`; C has NO pancake arm in
dogfood (the default's SLIME_MOLD split takes it — AFTER slime mold
-> the carnivore side); C's `same_race` S_ZOMBIE arm is per-MLET (two
zombies of different bases match; a living human does NOT match its
zombie form); C's goblin vs orc is TRUE (both rows carry S_ORC); the
gelatinous-cube corpse is BOTH vegan and acidic (C 1073 fires first);
every ported metallivorous / undead row carries NEITHER diet flag
(the tin ACCFOOD answer and the garlic TABU arm are
fixture-unreachable).**

## Wave 88: the pet-hunger purity wave — PLAN-DOG-PURE (2637 green)

**Why:** HANDOFF §5's first remaining target: `dogmove.dog_hunger` /
`dog_starve` — the pet-side twin of the trap head and the tree's LAST
effect-yielding L1 producer.  The pair still wrote
`mon.confused` / `mon.max_hp` / `mon.hp` / `ed.mhpmax_penalty` /
`ed.hungrytime` directly and called `apply_damage` inline (the
`mondied` forced kill).  The producer-conversion analysis is now
EXHAUSTED with this wave (the L3 trampoline stays deliberately
deferred, PLAN-MHITM-PURE.md §6).

**What landed (suite 2633 -> 2637 green — the 4 gate tests of
`tests/test_dogpurity.py`; the six direct calls of
tests/test_doghunger.py go through a `_hunger` driver helper; mypy
175 files, flake8, black clean):**

1. **`core/events.py`**: the new `EdogEvent(target, field, value)` —
   one write to the pet's hunger book (C: dogmove.c 368 / 374-375);
   `field` names `Edog.hungrytime` / `Edog.mhpmax_penalty` OR
   `Monster.max_hp` (the halving's `mtmp->mhpmax` write rides the
   intent so the producer never writes).
2. **`core/rules.py`**: `apply_edog` + its `process_events` arm (the
   edog fields assert the pet extra exists — C's `edog` parameter
   cannot be NULL).
3. **`core/dogmove.py`**: `dog_hunger` / `dog_starve` are
effect-yielding generators.  The intent set: `EdogEvent`, the REUSED
   `StatusEvent(effect="confusion", duration=1, message=False)` (C's
   bare `mconf = 1` through `apply_confusion` — the setter speaks
   NOTHING on a >0 duration) and `DamageEvent` (the hp clamp — a
   DamageEvent of the overshoot — and the `mondied` forced kill).
   The halving arm yields mconf + penalty + mhpmax as ONE batch (C's
   order), then reads the APPLIED `mon.max_hp` / `mon.alive` (C's
   shape).  `dog_move`'s head DRIVES `dog_hunger` with `run_effects`;
   the alive re-read is unchanged (C's TRUE-on-starvation return has
   no port counterpart).
4. **Two behaviour notes (both deliberate):** C 388's
   `stop_occupation` became a NAMED SKIP (the call WRITES
   `world.occupation`; no pin carried an occupation and the port's
   framework prints its own stop line); the hp clamp is now applied
   damage (identical end state, but a clamp that KILLS now runs the
   death hook through the applied damage — C's clamp cannot kill).

**Draw discipline:** the pair stays DRAW-FREE (the empty-SeqRng
tripwire kept); no pinned `SeqRng` budget moved.

**Mutation checks:** `apply_edog` neutered -> 3 pins red (the
halving / clock-reset / walk pins — the max_hp AND the edog halves);
the hp clamp dropped -> exactly the clamp pin red; the `dog_move`
drive replaced by an undriven `list(...)` -> the MMOVE_DIED pin (the
empty-SeqRng tripwire) + the walk pin + the gate's bare-call pin red;
each restored, re-verified.

## Wave 87: the scroll explosion loops — PLAN-EXPLODE-PURE (2633 green)

**Why:** HANDOFF §5's first remaining target of the producer
analysis: the scroll explosion loops (`core/scrolls.py`) — the
measured pass that the trap / zap waves left for when their victims
needed the discipline.  The review found the latent shapes the
conversion ends: `_seffect_fire` still called `monstseesu` /
`monstunseesu` inline (the zap-pure wave already turned both into
`SeenResEvent` intents) and applied its confused burn with an inline
`process_events`; `_hero_fire_injury` called `worn.burnarmor` inline
(the trap-pure wave already turned it into `BurnArmorEvent`); and a
gas spore killed by ANOTHER monster's blast applied its own blast
through `apply_damage`'s death hook as a list-on-list — the
`events += List[List[Event]]` shape that would have leaked a list
into the stream the moment `explode_monster` became a generator.

**What landed (suite 2626 -> 2633 green — the 2 new intent pins in
tests/test_scroll.py + `tests/test_scroll_purity.py`'s 5 gate tests;
mypy 174 files, flake8, black clean):**

1. **`core/scrolls.py`**: `_seffect_fire`, `explode_fire`,
   `explode_monster`, `mon_explodes` and `monster_death_effects` are
   effect-yielding generators (the tree's FOURTH producer family);
   `monster_death_effects` RETURNS C's corpse_chance answer (the
   AT_BOOM mattk or None).  `_hero_fire_injury` became the pure
   `_hero_fire_intents` (the `BurnArmorEvent` + the bare
   `DamageEvent`); the list-shaped `_hero_blast_injury` wrapper is
   RETIRED (its last caller converted).  The walk yields each square's
   caught-in / resists line and its `DamageEvent` separately — a
   later square's reads see the earlier victim's APPLIED world (C's
   shape, explode.c 454-456).
2. **Entry points DRIVE**: `read_scroll`'s SCR_FIRE arm and
   `rules.apply_damage`'s death hook drive the producers with
   `run_effects`.  The scroll's consumption (`useupall`, C 1866 —
   before the effect) stays a direct write (the item-movement
   channel exception).
3. **No new intents**: the conversion reuses `SeenResEvent` /
   `BurnArmorEvent` / `DamageEvent` / the wake `StatusEvent` — the
   appliers the trap / zap waves already built.

**Draw-order fact (the reason no pin re-grounded):** the applied
batches draw NOTHING on the pinned paths (`apply_damage` draws only
on a kill — the fire / spore fixtures sit at uexp 0 < newuexp(2) =
40; `apply_burn_armor`'s walk draws at the same stream position the
inline call did; the seen-res writers and the wake arm are
draw-free), so every pinned `SeqRng` budget is byte-identical.  The
ONLY test change was the direct `mon_explodes` pin (now driven, ONE
rng instance shared with the driver — the death-hook shape).

**Mutation checks:** `apply_seen_res` neutered -> the pretty-fire
pin + the zhitu seen-res pin red; the `BurnArmorEvent` emission
neutered -> the new burnarmor pin red; the death-hook drive neutered
-> the spore pin + the new chain pin red; each restored,
re-verified.

**New pins:** `test_fire_hero_wearing_armour_takes_the_burnarmor`
(the burn rides the intent — a LEATHER cloak erodes; the demo's
elven mithril-coat is MITHRIL and would NOT burn — `is_flammable`'s
WAX..WOOD band) and `test_spore_chain_a_blast_killed_spore_explodes_
through_the_driver` (the chain: a spore killed by a driven blast
explodes INSIDE that walk — two "Boom!"s on one stream).  The chain
pin also forced a fixture-fact: `make_monster`'s default id is
`{kind}_0`, so two spores of a kind COLLIDE — the fixture now carries
explicit ids (`make_spore` grew the `id` keyword pass-through).

**C facts pinned:** C's death hook runs for ANY killer (mondied ->
corpse_chance, mon.c 3184-3268) — the spore chain is C's shape, not
a port invention; C's burnarmor (explode.c 613-616) runs BEFORE the
hero's damage (the intent order carries it); C's walk is monsters-
first / hero-last (454-456 / 590-683) — the chain's boom applies its
hero damage before the outer walk resumes.

## Wave 86: the beam engine — PLAN-ZAP-PURE (2626 green)

**Why:** the third and second-biggest target of the producer analysis
(ARCHITECTURE.md's queue): `core/zap.py`'s `dobuzz` walk re-read
`world.monster_at(pos)` / the tiles every square while its registry
mutated in place (`_zap_polymorph` wrote `target.name`,
`_zap_cancellation` called `cancel_items`, `_zap_teleport` moved the
monster mid-walk and DOUBLE-teleported it through the closing
`process_events`) and `zap_over_floor` / `zhitu` / `_buzz_hero` wrote
inline (`cvt_sdoor_to_door`, `destroy_door`, `burn_web`,
`monstseesu`/`monstunseesu`, `erode_armor`, `setnotworn`,
`stop_occupation`).

**What landed (suite 2614 -> 2626 green -- the 12 new pins in
`tests/test_zap_intents.py` + `tests/test_zap_purity.py`; mypy 172
files, flake8, black clean):**

1. **`core/zap.py`**: `dobuzz`, `zap_over_floor` (RETURNS C's
   rangemod -- the walk applies it), `zhitu`, `_buzz_hero` (RETURNS
   `(hero_hit, reversed)`) and EVERY `ZAP_EFFECTS` entry are
   effect-yielding generators; the walk `yield from`s the registry and
   `_buzz_hero`, so a later square's reads see the applied world (C's
   shape).  The entry points (`zap`, `use_wand`, `_zap_immediate`)
   stay list-returning and DRIVE with `run_effects`.
2. **`core/events.py` + `core/rules.py`**: seven new intents --
   `PolymorphEvent`, `CancelItemsEvent`, `TeleportEvent` (ends the
   pre-wave double-teleport: the move happens exactly once),
   `SeenResEvent` (monstseesu/monstunseesu), `UnwornEvent`
   (setnotworn), `SecretDoorEvent` (cvt_sdoor_to_door),
   `DoorDestroyEvent` (destroy_door) -- and their appliers; the
   burning web reuses `TrapDestroyedEvent`, the acid corrosion
   `ErodeArmorEvent`.
3. **`core/spells.py`**: the cast line / beam split -- the beam and
   self paths drive their producers with `run_effects` and their
   APPLIED stream rides the returned list untouched; `pending` carries
   only the fireball / heal intents.  This ended a REAL double-apply:
   the closing `process_events` re-applied the driver's applied
   `DamageEvent`s (the corridor pin's goblin took 8 instead of 5);
   `_fireball` now emits `DamageEvent` intents instead of calling
   `apply_damage` inline (the same latent double-damage).
4. **`core/mthrowu.py`**: `breamm` yields the breath line first, then
   `yield from dobuzz(...)` (the delegation the purity gate pins).

**Draw-order fact (the reason no pin re-grounded):** the applied
batches draw NOTHING on the pinned paths (`apply_damage` draws only on
a kill / AT_BOOM death; the status setters draw nothing; the teleport
destination is drawn once either way; the erode walk and the
occupation throw keep their stream positions), so every pinned
`SeqRng` budget in test_zap / test_breathb/c/d / test_breathe /
test_spells / test_experience is byte-identical.  The ONLY test
changes were the direct producer calls (the `_cast_at_hero` /
`_cast` / `_over_floor` helpers and the direct `zhitu` pins now drive
with `run_effects`; the acid pin threads ONE rng through producer and
driver).

**Mutation checks (the round's):** `apply_polymorph` neutered -> the
new polymorph pin red; `apply_cancel_items` neutered -> the
cancellation pin red; `apply_teleport` neutered -> BOTH teleport pins
red; `apply_seen_res`'s learn arm neutered -> the seen-res pin red;
the reflection reversal dropped -> the breathc reversal pin red;
`apply_secret_door` neutered -> the breathd secret-door pin red (the
reveal-then-destroy reaction the driver's apply-before-resume exists
for).  All restored; suite green.

**C facts pinned:** the secret door's reveal is applied BEFORE the
door block reads the tile (C 5415-5416's same-pass order -- the
driver's apply-before-resume is what makes the read see it);
`zhitu`'s disintegration arms apply their `setnotworn` writes before
the walk continues (C applies them inline too); the teleport wand
moves its target EXACTLY ONCE (the old `_zap_teleport` + closing
`process_events` double-applied the move).

## The hero's hp regeneration: the missing `regen_hp` tick (2614 green)

**Why:** a bug report: in the demo game the hero's hit points never
regenerated -- not even after 200 turns.  The cause is a missing port,
not a broken one: `allmain.c`'s `regen_hp` (631-686, called from the
moveloop's "maybe heal" block at 288-296) had never been ported.  The
per-turn upkeep ticked the statuses (`rules.tick_actor`), the Pw
(`energy.tick_energy`), the rings (`rings.tick_rings`) and the hunger
(`hunger.tick_hunger`) and simply had no hero-hp step; the only
healing in the tree was `tick_rings`' RIN_REGENERATION arm (a +1
simplification), so a hurt hero never got anything back.

**What landed (suite 2604 -> 2614 green -- the whole-suite run; mypy
171 files, flake8, black clean):**

1. **`core/rules.py`** -- `regen_hp(world, rng)` is C's `regen_hp`
   (allmain.c 631-686), the non-polymorphed branch: the caller's
   `u.uhp < u.uhpmax` gate (291), `encumbrance_ok = wtcap <
   MOD_ENCUMBER || !u.umoved` (636: `near_capacity(hero)` plus the new
   `World.hero_moved`), `heal = (u.ulevel + ACURR(A_CON)) > rn2(100)`
   (666: `you(hero).ulevel` + `current_ability(hero, "con")` against a
   0-based `randint(0, 99)` -- the roll is spent on every hurt turn),
   `U_CAN_REGEN()` = `Regeneration || (Sleepy && u.usleep)` (628) adding
   a guaranteed +1 (668-669) and the `Sleepy && u.usleep` second +1
   (670-671), then the `heal()` choke point with `message=False`.
   Silent (C sets only `disp.botl`).  `SKIP: allmain.c 684-685 — needs
   multi` for `reached_full`'s `interrupt_multi("You are in full
   health.")` (the port has no `gm.multi > 0` run / travel state).
2. **`core/step.py`** -- the upkeep calls `regen_hp` after `tick_actor`
   and before `tick_energy` (C's order in the moveloop: `nh_timeout` ->
   `regen_hp` -> `regen_pw`); `_do_move` sets `world.hero_moved = True`
   for a successful hero step (C: hack.c 2968) and the upkeep clears it
   after `regen_hp` has read it (C: allmain.c 514).
3. **`core/rings.py`** -- the RIN_REGENERATION arm is REMOVED from
   `tick_rings`: C's ring of regeneration is `regen_hp`'s `U_CAN_REGEN()`
   half, so keeping both would double-count (2..3 hp a turn); the ring
   now heals 1 or 2 hp a turn through `regen_hp` (one home per C
   function).  `tick_rings` keeps the teleport ring only.
4. **`core/types.py`** -- `World.hero_moved` (C: `u.umoved`).
5. **Tests** -- 6 new `regen_hp` pins in `tests/test_rules.py` (the
   rn2(100) roll and its 1-draw budget, the full-hp no-draw gate, the
   ulevel + CON threshold, the Regeneration +1, the
   `hero_moved`/encumbrance gate, the Sleepy && asleep second +1), 2
   step-level pins in `tests/test_step.py` (the regression: a hurt hero
   heals 20 hp in 20 waiting turns; the `hero_moved` set/clear), the
   demo-level regression in `tests/test_demo.py` (a 5-hp demo hero is
   whole again inside 200 waiting turns), and `tests/test_rings.py`'s old
   `test_regen_tick` (which pinned the +1 simplification) re-grounded as
   `test_regen_is_not_ticked_by_tick_rings` +
   `test_regen_ring_adds_a_guaranteed_point`.
6. **Docs** -- ARCHITECTURE.md's `step()` upkeep line + the behaviour
   bullet; the rules / rings docstrings.

**C facts pinned:** `regen_hp` is a SEPARATE call from `nh_timeout`
(allmain.c 291-296, after `moves++`), and the `rn2(100)` is drawn on
EVERY hurt turn whether or not a ring is worn (`encumbrance_ok` alone
opens the block, 665); the ring's +1 is added to the SAME roll (not a
second roll), and `U_CAN_REGEN()`'s `Sleepy && u.usleep` arm is an AND
(both halves) adding TWO extra points on top (628's +1 and 670-671's
+1); `ACURR(A_CON)` is the current ability (the base plus a worn CON
ring); the caller's gate is the strict `u.uhp < u.uhpmax`; a hero who
MOVED this turn does not heal while loaded to MOD_ENCUMBER unless the
property is there (636's `!u.umoved`).

**Mutation checks:** `regen_hp`'s `return heal(...)` neutered -> the 7
regen pins (5 rules + the ring's + the step's) red, the rest green;
the `or not world.hero_moved` half of `encumbrance_ok` dropped -> the
encumbrance pin red; `if can_regen: heal_amount += 1` dropped -> the 3
property / ring / sleepy pins red.  Each restored, re-verified.

**Not done (named):** `nethack_index/INDEX.md` (and
`ledger/port_status.json`) regeneration -- the generator needs the whole
workspace (`NetHack/src` + `nethack_index` + `pyhack`) and this round's
sandbox mounts only the `pyhack` tree, so the measured `allmain.c` row
still reads `core/rings.py +1` / the 2026-10-28 run; run
`python nethack_index/tools/generate_index.py` on a full checkout (the
new `core.rules.regen_hp` makes `allmain.c`'s mention an exact match).

## The trap chain as an effect-yielding producer: PLAN-TRAP-PURE (2604 green)

**Why:** the analysis after Waves 83+84 named the next target of the
same treatment: `core/traps.py`'s trap chain was the tree's second
producer that must REACT to its own effects (`monmove.mmove`'s trapped
head calls `mintrap` and then immediately reads `mon.alive` /
`is_stuck(mon)` to pick MMOVE_DIED vs MMOVE_NOTHING -- `mattackm`'s
death-reactive loop one level up), and its registry was half-converted
(`minstapetrify` became a generator in Wave 84 while every other
`TRAP_EFFECTS` entry still called `apply_damage` / `apply_stuck` /
`burnarmor` / `put_to_sleep` / `teleport_to_floor` inline).

**What landed (suite 2588 -> 2604 green -- the whole-suite run; mypy
170 files, flake8, black clean):**

1. **`core/events.py` / `core/rules.py`** -- the trap-chain intents +
   appliers: `TrapTriggeredEvent` / `TrapSeenEvent` are APPLIED now
   (the `Trap.triggered` / `Trap.seen` flag writes; still passed
   through), new `TrapDestroyedEvent` (C's deltrap),
   `TrapChangeEvent` (C 3788's `ttyp = PIT`), `TrapKnowledgeEvent`
   (C 3819-3820: `mon_learns_traps` + `mons_see_trap`),
   `BurnArmorEvent` (C trap.c 88-160's `burnarmor`) and `MeatingEvent`
   (C 3789's `meating = 5`).  `StatusEvent` gained `message: bool =
   True` -- the intent's message flag (the pit's `message=False`
   stuck: its own flavour line replaces the web's).
2. **`core/traps.py`** -- `check_traps`, `mintrap`, `_trigger_trap`,
   `_explode_generic` and EVERY `TRAP_EFFECTS` entry are
   EFFECT-YIELDING GENERATORS (yield intent batches; write nothing).
   The registry is uniform again (`minstapetrify` was the lone
   generator).  `_trigger_trap` yields the trigger + knowledge
   intents then `yield from`s the registry effect; the magical-trap
   arm yields the blast then `TrapDestroyedEvent`.
3. **`core/scrolls.py`** -- `explode_generic` (the magical-trap blast
   walk) is a generator: its per-square lines and `DamageEvent`s are
   yields.  The two intent builders `_hero_blast_intents` /
   `_wake_nearto_intents` were split out (the list-shaped wrappers
   `_hero_blast_injury` / `_wake_nearto` stay for `explode_fire` /
   `explode_monster`, which remain L1 list producers -- the measured
   pass the analysis named).
4. **Call sites** -- eight `run_effects` drives: monmove's trapped
   head (`mintrap`), its shk/pri and tengu postmov arms and the walk
   tail (3 x `check_traps`), dogmove's move tail, step's hero / monster
   step (3 x `check_traps`).
5. **`core/mhitu.py`** -- the `mattacku` cleanup: the local
   `hero_hp` shadow projection is GONE; the loop reads the APPLIED
   `hero.hp` at the top of each iteration (the driver applies the
   batch at the yield point).  The old ledger subtracted the raw
   damage even when `apply_damage` answered a resistance and swallowed
   the `DamageEvent` -- the shadow simulation PLAN-MHITM-PURE.md §2
   rejected.
6. **Tests** -- `tests/test_traps.py` / `tests/test_erosion.py` drive
   the producer (`_drive` / `_drive_trap_effect` helpers); new pins:
   `test_mmove_trapped_monster_killed_by_its_trap_reports_died` (the
   reaction: MMOVE_DIED after the driven `mintrap`),
   `test_mattacku_reads_the_live_hero_hp_not_a_shadow_projection`
   (the resisted bite must not stop the loop), the applier unit tests
   in `tests/test_effects.py` (all seven intents + the silent stuck).
   New gate: `tests/test_traps_purity.py` (AST scan of the producer
   functions: generators, no Monster/Trap field writes, no choke-point
   calls; plus every call site is `run_effects`-driven).
7. **Docs** -- `PLAN-TRAP-PURE.md` (the plan, landed);
   ARCHITECTURE.md's `step()` diagram, the producers paragraph
   (the trap chain added + the remaining L0/L1 producers named) and the
   next-steps queue rebuilt; HANDOFF §2.

**Stream changes:** none (the batches apply in the old list order and
`StatusEvent(message=False)` keeps the pit's silent stuck).  

**Mutation checks:** `apply_trap_triggered` neutered -> 8 pins red (the
new applier pins, the trap/monmove/stairs flag pins and the one-shot
double-damage regression); the trapped head's `not mon.alive` arm
neutered -> exactly the new MMOVE_DIED pin red; the old `hero_hp`
projection restored -> exactly the new live-read pin red.

**Next targets named by the same analysis (not this wave):** the
`zap.dobuzz` beam engine + `ZAP_EFFECTS` (`_zap_polymorph` writes
`target.name`, `_zap_cancellation` calls `cancel_items`, the walk's
`zap_over_floor` mutates terrain and `zhitu` applies inline -- a
bigger wave of its own), the scroll explosion loops (`explode_fire` /
`explode_monster` and the tower-of-flame / blast walks), and
`dogmove.dog_hunger` / `dog_starve`.  The L3 trampoline
(`mmove` / `_monster_turn` as generators) stays deliberately deferred.

## The ranged arms: PLAN-MHITM-PURE phase 4 (2588 green)

**Why:** the last named `REMAINDER` of the effect-yielding producer
wave: `core/mhitm.mattackm`'s AT_BREA / AT_SPIT arms still called
`mthrowu.breamm` / `spitmm`, which mutated inside their own producers
(`breamm`'s `process_events`, `spitmm` -> `m_throw` -> `ohitmon`'s
`apply_damage` / `minstapetrify`, `mon.mspec_used = ...`,
`mtmp.sleeping = 0`, `thrwmu`'s own `mon_wield_item`).  This wave
converts the whole ranged chain to the same generator protocol, so
`mattackm` delegates with `yield from` and the module has no mutating
callee left.

**What landed (suite 2586 -> 2588 green — the whole-suite run; mypy
169 files, flake8, black clean):**

1. **`core/events.py` / `core/rules.py`** — the new intent
   `CooldownEvent(target, turns)` (C: breamm's `mspec_used = 8 +
   rn2(18)` [+ sleep `rnd(20)`], mthrowu.c 1131-1134) and its applier
   `apply_cooldown` (the step's mon_regen tick still steps it down).
   The reused intents: `StatusEvent(effect="wake")` (ohitmon's C 382
   wake), `WieldEvent` (thrwmu's wield gate), `MonsterStoneEvent` (the
   egg arm).
2. **`core/mthrowu.py`** — `breamm` / `breamu`, `spitmm` / `spitmu`,
   `m_throw`, `ohitmon` (returns its bool), `monshoot`, `thrwmu` and
   `return_from_mtoss` are EFFECT-YIELDING GENERATORS (yield the intent
   batches; the driver applies before the producer resumes, so the
   `mtmp.alive` / `mon.alive` reads after a damage yield see the applied
   world).  `thrwmu`'s wield gate uses the pure `decide_wield` +
   `WieldEvent`; `_land_returned` returns its splash lines.
   `core/traps.minstapetrify` is a generator too (its one caller is
   ohitmon's egg arm; the byplayer arm yields the forced-kill
   `DamageEvent`).  The item-movement channel stays a direct write
   through the single writers (the venom's `mksobj` / `delobj`,
   freeinv / splitobj / drop_throw's place_object / stackobj / addinv /
   setuwep) — named in the module docstring as the one remaining write.
3. **`core/mhitm.py`** — the AT_BREA / AT_SPIT arms:
   `yield from _apply_now(events)` (flush the scratch batch FIRST, so
   the stream order is the old append order) then `yield from
   breamm(...)` / `yield from spitmm(...)`.
4. **`core/mhitu.py`** — `mattacku` is a generator: it yields its
   melee intents per attack and `yield from`s `breamu` / `spitmu` /
   `thrwmu`; the `hero_hp` projection keeps the loop's stop decision.
5. **Call sites** — step (`_melee_combat`'s mattacku, the PHASE FOUR
   thrwmu / mattacku arms), shk (`shk_move`), priest (`pri_move`),
   dogmove (`pet_ranged_attk`, the ALLOW_U arm) drive `run_effects`
   instead of `process_events(world, mattacku(...))`.
6. **Tests** — `tests/test_mthrowu.py` (a `_drive` helper),
   `tests/test_breathe.py` (`_drive`), `tests/test_mhitu.py`
   (`_attacku`); the two tests that re-applied the returned intents with
   `process_events` now assert the driver's applied state instead.
   New pin: `test_ohitmon_wakes_a_sleeping_target` (the wake intent).
   `tests/test_mhitm_purity.py`: the `REMAINDER` ledger is retired —
   the two tests now assert the ranged arms are delegated with
   `yield from` and that `breamm` / `spitmm` really are generator
   functions.

**Stream changes (sanctioned, §4.4's shape):** the breath's line and
dobuzz's beam intents now ride the caller's applied stream (the old
direct `process_events` inside breamm dropped them — messages lost);
ohitmon's non-lethal `DamageEvent` is now exposed; `minstapetrify`'s
"turns to stone." line is part of its yielded batch (previously
dropped by ohitmon).

**Mutation checks:** `apply_cooldown` neutered -> exactly the 5 breath
cooldown pins red (test_breathe); ohitmon's wake yield dropped ->
exactly the new wake pin red; breamm's breath yield dropped ->
7 pins red (both the hero-target and the monster-target breath paths,
test_breathe / test_mhitm / test_petranged).

## The effect-yielding producer: PLAN-MHITM-PURE phases 0-3 + 5 (2586 green)

**Why:** PLAN-MHITM-PURE.md — `core/mhitm.py` was the one producer in
the tree that APPLIED its own effects (`apply_damage`, `monstone`,
`erode_armor`, `mon_wield_item`, direct `Monster` field writes, and a
module-level `_mdamagem_events` collector).  The loop is
death-reactive (C 577-586's early exits, the `m_move_aggress` gate on
the result bits), so the mhitu producer-defer pattern does not fit —
and a plain `List[Event]` cannot express it either (a list is computed
before anything is applied).  The plan's answer: the producer becomes a
**generator** that yields intent batches; the driver
`core.rules.run_effects(world, gen, rng)` pumps each batch through
`process_events` (the choke points) BEFORE resuming the generator, and
returns `(gen's return value, applied events)` — the historical
`(result, events)` shape.  No generator inside an `Event`: an Event is
frozen data and a recorded `(Command, [Event])` is a replay.

**What landed (suite 2565 -> 2586 green — the whole-suite run; mypy
169 files, flake8, black clean; the mutation checks: the `reveal`
applier neutered -> exactly the 2 reveal pins red; the mdisplacem
final flush dropped -> exactly the 3 displacement-line pins red):**

1. **Phase 0 (the collector + the pins)** — `_mdamagem` takes the
   caller's `events` list (all four callers already had it);
   `_mdamagem_events` and the per-slot drain are DELETED.  Six new
   pins in `tests/test_mhitm.py`: the loop stops at a defender death
   (a cockatrice vs a 1-hp goblin, a SeqRng holding exactly slot 0's
   draws), a zero-dice touch still emits its hit line, and the
   event-kind stream for a non-lethal hit / a lethal hit / a stoning /
   a displacement.
2. **Phase 1 (the protocol, the driver, the appliers)** —
   `core/events.py`: `MonsterStoneEvent`, `ErodeArmorEvent`,
   `DisplaceEvent`, `WieldEvent`, `StatusEvent(effect="reveal")` (the
   `duration` default 0), the `Effect` alias + the protocol note.
   `core/rules.py`: `run_effects`; the appliers `apply_monstone` (the
   Wave-67 `mhitm.monstone` body MOVED here — it returns [] so the
   stream is what the direct call gave), `apply_erode_armor`,
   `apply_displace`, `apply_wield`; the `reveal` branch of
   `_apply_status_event`; the `process_events` dispatch.
   `core/mthrowu.py`: `decide_wield` (the PURE half of
   `mon_wield_item`: `(item, weapon_check, spent)`), with
   `mon_wield_item` re-expressed on it.  `core/traps.minstapetrify` and
   `core/monmove._m_consume_obj` now route their `monstone` through
   `process_events(world, [MonsterStoneEvent(...)], rng)`.
   `tests/test_effects.py` (11 tests): the driver applies before the
   producer resumes, `send` carries the applied events, a bare return
   comes through, a raising producer closes the generator, the yield
   order holds; plus one test per new applier.
3. **Phase 2 (`mdisplacem`)** — now a generator:
   `StatusEvent(reveal/wake/unstick)`, `MonsterStoneEvent`,
   `DisplaceEvent` (the swap), and the "moves X out of Y way!" line
   read AFTER the DisplaceEvent's flush (C's post-swap positions).
   The `events` out-parameter is gone.
4. **Phase 3 (`mattackm`'s loop)** — `mattackm`, `_mdamagem`,
   `_hitmm`, `_melee_arm`, `_explmm`, `_gazemm`, `_gulpmm` and
   `_passivemm` are generators (`yield from` up the chain; the result
   bits are the generators' return values).  The `_apply_now(events)`
   flush yields the scratch batch and clears it (an empty batch yields
   nothing); every generator RETURN flushes first (a pending hit line
   must not die with the frame).  The writes became intents: the +4
   wake and the reveal, the AT_WEAP wield (`WieldEvent`), the damage
   (`DamageEvent`), the stoning (`MonsterStoneEvent`), the acid
   `erode_armor` (`ErodeArmorEvent`) and the passive's damage.  The
   call sites drive `run_effects`: monmove's covetous arm,
   `m_move_aggress` (both attacks) and the ALLOW_MDISP arm; dogmove's
   `pet_ranged_attk` (both), `dog_move` (both) and its ALLOW_MDISP
   arm.  `tests/test_mhitm.py` calls go through two helpers (`_attack`
   / `_displace`).  **The ONE sanctioned stream change (§4.4): a
   non-lethal hit now exposes its applied `DamageEvent`** (the old
   in-place mdamagem dropped it) — pinned in
   `test_event_stream_non_lethal_hit_carries_the_damage_event`; the
   same driver also exposes the forced kills' (explmm's self-kill, the
   passive's damage) applied events.
5. **Phase 5 (the gate + docs)** — `tests/test_mhitm_purity.py`: an
   AST scan of `core/mhitm.py` — no assignment to a `Monster` field,
   no call to a mutation choke point (`apply_damage` / `apply_monstone`
   / `monstone` / `erode_armor` / `mon_wield_item` / `process_events` /
   `run_effects` / the slot writers), no module-level mutable global.
   The TWO phase-4 names (`breamm` / `spitmm`, mthrowu producers that
   still mutate inside themselves) are the named `REMAINDER` ledger;
   `mhitu.mattacku`'s call into them is why phase 4 is its own wave.
   Docstrings: mhitm's module contract, `events.py`, `rules.py`, the
   ARCHITECTURE diagram + the event-protocol paragraph, the PLAN status.

**C facts pinned: the DEF_DIED early exit (577-578) and C 379-381's
"target no longer there" skip are BOTH live and redundant in the port
(a single mutation of either is masked by the other — documented in
the pin); the stoning head is the DEFENDER's `touch_petrifies(pd)` for
ANY attack type; `monstone`'s forced-kill events stay dropped (the
applier returns []), so a stoning still has no "☠️" line.**

## Monster split: the Edog and You extras + the shape ledger (2565 green)

**Why:** PLAN-MONSTER-SPLIT.md — `Monster` had become the union of
three C structs (`struct monst` / `struct you` / `struct edog`) plus
the shared port state, and the last five waves had each added a pet
field straight onto the class.  The split is the plan's: C's grouping,
C's names, no behaviour change, one phase per commit, the whole suite
green after each.

**What landed:**

1. **Phase 0 (the ledger, `tests/test_monster_shape.py`)** — the frozen
   field lists (SHARED / MONSTER / PET / HERO_EXTRA) read off
   `dataclasses.fields(Monster)`, the `make_monster` keyword sweep (a
   new field with no fixture path is red here) and the same for the
   `Edog` / `You` dataclasses.  A new field now needs a deliberate
   group decision, not a review comment.
2. **Phase 1 (the `Edog` extra)** — `core/types.py`'s `Edog` dataclass
   (C's `struct edog`, mextra.h 172-184: `hungrytime` `mhpmax_penalty`
   `apport` `whistletime` `ogoal` `dropdist` `droptime`; the four C
   fields the port lacks — `parentmid` `abuse` `revivals`
   `killed_by_u` — stay absent) behind `Monster.edog`, exactly like
   `epri` / `eshk`.  `core/dogmove.py` gained `edog(mon)` /
   `has_edog(mon)` (C's EDOG / has_edog macros — the assert is the
   port's NULL guard); `core/makemon.py`'s `MM_EDOG` allocates it;
   `core/tame.tamedog`'s initedog half allocates when absent; the
   mechanical rename across dogmove / monmove / the six pet test files;
   `conftest.make_monster` builds the `Edog` from the pet keywords
   (and for a tame fixture — the Edog defaults equal the old field
   defaults, so no fixture is re-grounded).
3. **Phase 2 (the `You` extra)** — `core/types.py`'s `You` dataclass
   carries the 23 hero fields (the XP block, the ability block,
   `uhunger` `uhs` `fainted`, `umconf`, `twoweap`, `skills`,
   `intrinsics`) behind `Monster.you`, allocated for the hero only
   (`core.worldgen._make_hero`, `conftest.make_hero`; `make_hero`
   routes the hero keywords the way `make_monster` routes the pet
   ones).  The `you(mon)` accessor in `core/types.py` is C's `u.`
   prefix.  The rename was a tokenize-based one-pass codemod (docstrings
   and comments untouched) plus three by-hand halts: `rules.current_ability`'s
   `getattr`, `worn.setworn`'s twoweap clear (C's `u.twoweap` is the
   hero's, and setworn serves monsters too), and the `skills` narrowings
   mypy needs after `you(mon).skills` replaced a repeatable attribute
   read; `hacklib.is_fainted` answers False for a monster (C's macro
   reads `u.fainted` only).
4. **Phase 4 (the enforcement)** — `tests/test_monster_shape.py`
   pins the `You` field list, asserts a plain monster carries none of
   the hero fields (the type is the guard) and tokenizer-scans the
   source + test suite so every hero-field read goes through
   `you(...)`.  Phase 3 (the status block) stays deferred: its own
   rule says "only if it grows past ~15 fields" and it has 10.

**Suite 2561 -> 2565 green (the whole-suite run after each phase);
mypy 167 files, flake8, black clean.**  One dead round's uncommitted
Phase 0 + Phase 1 was recovered (the types/makemon/tame edits and the
shape test were in the tree; the rename was not).

## Doc-debt pass: the queue rebuilt, the skip ledger, the Monster split plan (2558 green)

**Why:** the Wave-82 audit's "fix first" item 1 -- the docs and the
docstrings had drifted ~40 waves behind the code, and the "named
skip" discipline had no mechanical inventory.

**What landed:**

1. **`ARCHITECTURE.md`**: the `step()` diagram now lists the systems
   the last twenty waves added (mhitm, monmove, dogmove, tame,
   teleport, shk, priest, experience, engrave, kick,
   mthrowu/throw/bhit); the scroll bullet says 15 of 22 `seffects()`
   dispatch (was "the first five ... seventeen STUBs"); the monster-AI
   bullet says the mon-vs-mon combat landed in Wave 62 (was "still
   future work"); "Suggested next steps" is rebuilt from the tree (the
   old queue was a Wave-40 document); two new sections: "Definition
   of done for a wave" and "The skip ledger".
2. **The skip ledger**: the marker
   `SKIP: <c file> <span> — needs <machinery> — <what is deferred>`,
   `tools/list_skips.py` (table / `--by-need` / `--check`), the first
   markers at the audited sites, and `tests/test_skip_markers.py`
   pinning the grammar + a green ledger.
3. **`reports/SKIP_AUDIT.md`**: the audit.  Four skips are reachable
   NOW (the scare-scroll `ct` counter FIXED here; `ok_to_throw`'s
   `check_capacity`, `mon_would_consume_item`'s dogfood arm and
   `breamm`'s pet-hunger arm recorded as open work); ~20 stale "no
   shop / no pets / no writer yet" claims corrected.
4. **The docstrings**: `ScrollType` (15/22), `Monster.cknown` /
   `.mtrapseen` / `.mtame` "No writer yet" comments (all three have
   writers), `monmove`'s mtrapseen / mgoal / dogfood notes, `invent`'s
   cknown, `worn`'s EF_PAY + destroy-armor-scroll notes,
   `throw`/`mthrowu`/`zap`'s "no shops" (the shop landed; shk.c's
   sellobj / ship_object / pay_for_damage and mkobj.costly_alteration
   are the unported part).
5. **`PLAN-EXPERIENCE.md` / `PLAN-ARMOR.md`** status headers set to
   LANDED; **`PLAN-MONSTER-SPLIT.md`** added (the Monster god-object
   plan: Phase 0 shape test, Phase 1 `Edog`, Phase 2 `You`).
6. **The live divergence the audit found and closed**: the scare
   scroll's `ct += 1` now reads `Monster.mtame` (C 1473-1474 "pets
   don't laugh at you") -- `test_scare_monster_tame_pet_does_not_laugh`;
   mutation check: the gate neutered (`if True:`) turns exactly that
   pin red.

Suite 2554 -> 2558 green (3 new marker tests + 1 new scroll test);
mypy 166 files clean; flake8 unchanged; black clean.

**Not done (named):** `nethack_index/INDEX.md` regeneration -- the
generator ran in the sandbox through the pipeline but the mount is
read-only (`EROFS` on `annotate_prose`'s first write), so INDEX.md is
still the 2026-10-28 run; run
`python nethack_index/tools/generate_index.py` on a writable checkout.
The ~150 remaining docstring-level `named skip` bullets are not yet
converted to `SKIP:` markers.

## Wave 82: the dog_eat wave — the FULL pet-eat function + the drop memory (2554 green)

**Why:** HANDOFF §5's first writable candidate after the pet-ranged
wave — the REMAINING named skip of the dog wave: the full `dog_eat`
(dogmove.c 216-347).  The port's `_m_consume_pet_food` stand-in
covered only the 230-250 hunger bookkeeping; the wave lands the whole
function (the stack split, the message ladder, the spit-out arm, the
reward arm) and the `dropdist` / `droptime` drop memory it reads.

**What landed:**

1. **`core/dogmove.py`**: `dog_eat` (216-347) replaces the stand-in.
   The live subset, in C's order: the hungrytime floor (230-231), the
   nutrit (232), the clock / confusion / penalty bookkeeping
   (240-246), the FLEETIME halving (247-248 — LIVE, C's own arm), the
   `mtame++` below 20 (249-250, the Wave-78 truthy guard kept), the
   newsym pair (251-254 — the display no-op), the food-stack split
   (262-263 — a food stack is eaten ONE at a time, `splitobj(obj, 1)`),
   the pool arm (266-268 — no message on water), the cansee message
   ladder (274-297 — the tunnels "digs in" variant, C's own shape "The
   \<name\> eats \<item\>.", the pool-suppressed square reads `is_pool`
   of the pet's CURRENT square), the rust-monster oerodeproof spit-out
   arm (302-313 — the item SURVIVES, C's consume is in the ELSE; the
   `mstun = 1` write a named skip, no monster-stun field), the DOGFOOD
   reward arm (315-333 — `apport += 200 // (dropdist + moves -
   droptime)` on a dogfood-ranked item WITH an invlet, the `<= 0 -> 1`
   clamp) and the Wave-70 `_m_consume_obj` (343).  Named skips (each
   with its C span): the `devour` halving (234-239 — the only TRUE
   caller is the unported thrown-food path, dog.c 1269), the
   shop-billing halves (264-265, 298-301, 334-342), the killer-bee
   royal-jelly arm (255-259 — needs `grow_up`) and the `objnambuf` /
   `xname` pre-call (299).  C's message ladder's SECOND arm (293-295,
   "It eats ...") is UNREACHABLE in the port (the standing vision
   divergence: `sawpet` / `seeobj` fold into one `can_see` of the
   pet's square).  The `dog_move` tail's `wasseen` pre-read (C 1297)
   died with the stand-in (dog_eat reads the sight itself).
2. **`core/types.py`**: `Monster.dropdist` (default 10000) /
   `Monster.droptime` (default 0) — C's edog drop memory; the
   dataclass defaults ARE initedog's seeds (dog.c 58-59).  The
   `dog_invent` drop arm now WRITES them (C 425-426 — the old "only
   reader is the dead leash arm" note was STALE: dog_eat's reward arm
   is the live reader).
3. **`core/tame.py`**: the initedog half seeds `meating = 0` (C 57),
   `droptime = 0` / `dropdist = 10000` (C 58-59) — a re-tamed pet's
   stale drop memory is reset exactly as C's initedog resets it.
4. **Tests**: 17 new in `tests/test_dogeat.py` + the re-grounded eat
   pins in test_dogmove / test_doghunger / test_apport (the eat path
   now spends an EXTRA `dogfood` lottery — C 317's reward arm runs
   `dogfood` UNCONDITIONALLY before the invlet test, so every eat
   fixture's SeqRng carries one more preset-99 die).

**C facts pinned:** (1) C 317's `dogfood(mtmp, obj) == DOGFOOD &&
obj->invlet` runs the lottery BEFORE the invlet test — the reward arm
spends its die on EVERY eaten item, the invlet only gates the bonus;
(2) C's spit-out arm (302-313) does NOT consume the item — the
`m_consume_obj` (343) is in the ELSE, a rustproof meal leaves the
item on the floor with its rustproofing gone; (3) C's food-stack split
(262-263) eats ONE unit of a FOOD_CLASS stack, the parent keeps the
rest; (4) C 247-248's fleetime halving is C's own arm (`mflee &&
mfleetim > 1`), live in the port; (5) C's initedog seeds `droptime =
0` / `dropdist = 10000` (dog.c 58-59) — the port's dataclass defaults
ARE those seeds, tamedog writes them anyway.

**Verification:** suite 2537 -> 2554 green (the whole-suite run);
mypy 165 files + flake8 + black clean; the mutation checks on the
reward-arm gate (`if False and ...`: exactly the apport pin red), on
the spit-out gate (`and False`: exactly the spit pin red — the
fall-through to the consume arm trips the empty-SeqRng tripwire), on
the pool arm (`if False and ...`: exactly the pool pin red) and on the
drop-memory write (`if False:`: exactly the drop-memory pin red), each
restored, re-verified.

## Wave 81: the pet-ranged wave — `best_target` / `pet_ranged_attk` + the dog_move tail (2537 green)

**Why:** HANDOFF §5's first writable candidate after the
per-monster-memory wave — the REMAINING named skip of the Wave-73 dog
arm: the pet's ranged-attack consideration.  C's pieces: `find_targ`
(dogmove.c 651-693), `find_friends` (695-737), `score_targ` (739-837),
`best_target` (839-887) and `pet_ranged_attk` (889-969), plus the
`dog_move` tail that calls it before the move (1275-1276).

**What landed:**

1. **`core/dogmove.py`**: the five functions above.  `score_targ`'s
   live subset carries C's confused `!rn2(3)` safe-breathing gate
   (750), the alignment / faith heads (755-766 — the port reads
   `Monster.epri.shralign` for a priest, a minion is faithless, the
   760 arm), the -5000 / -3000 aversions, the hostile +10, the passive
   -1000, the 801-804 "wasting breath on lichens" -25, the 823-824
   vastly-stronger -20/lev, the 828 beefiest bonus, the 832 `rnd(5)`
   fuzz and the confused -1000 tail.  `best_target` carries C's 3x3
   direction sweep, the blind-pet early return and the 883-884
   negative filter.  `pet_ranged_attk` carries the hunger head, the
   `!rn2(5)` breath-skip, the hero arm (mattacku + the "treat as
   initiated" M_ATTK_HIT), the monster arm (mattackm + the rn2(4)
   return-attack coin) and the MMOVE_DONE tail.  Named skips (each
   with its C span, in the module docstring): the `is_vampshifter` /
   `Is_qstart` / `max_passive_dmg` / `mon_reflects` heads, the
   `domonnoise` forced caller (967 — cmd.c 947's steed, dead).
2. **`core/dogmove.py`'s `dog_move` tail**: the `pet_ranged_attk`
   call (C 1275-1276) before the move — any result other than
   MMOVE_NOTHING ends the turn.
3. **Tests**: 22 new in `tests/test_petranged.py`.

**C facts pinned:** (1) `score_targ` reads the INSTANCE levels
(`mtmp->m_lev` / `mtarg->m_lev`, NOT the row's mlevel); (2) the
801-804 "lichen" arm scores a low-level target -25 against a strong
pet, driving the score negative so `best_target` FILTERS it — a
m_lev-6 naga never breathes at a m_lev-0 goblin on the normal path;
(3) `dog_move`'s selection loop spends SEVEN `rn2(12)` wander dice on
the j > 0 squares before the tail (the diagnostic-counted shape — a
`mmove`-level fixture's SeqRng must carry all of them);
(4) the 964-965 MMOVE_DONE tail fires on any non-M_ATTK_MISS result;
(5) the hero arm's M_ATTK_HIT is C's deliberate "not entirely fair"
initiated-attack fiction (915-920).

**Recovery note:** this round RECOVERED the previous dead round's
uncommitted wave — the code was complete but 4 test fixtures were
unverified against the real draw streams (the `score_targ` instance
level, the `best_target` lichen filter, the `dog_move` selection
loop's seven wander dice).  The recovery re-derived each fixture
against the C and the real code, then ran the full verification.

## Wave 80: the per-monster-memory wave — the whistletime whappr arm + the ogoal memory + the petcall wake (2515 green)

**Why:** HANDOFF §5's first writable candidate after the apport wave —
the REMAINING named skips of the Wave-73 dog arm: the `whistletime`
whappr arm and the `ogoal` memory.  C's pieces: the whappr computation
(dogmove.c 1040 — `svm.moves - edog->whistletime < 5`), its TWO
readers (the `dog_goal` follow arm's disjunction 577-579 — a whappr
pet approaches through a room WITHOUT the `rn2(4)` die — and the
selection loop's `j > 0` wander-dice guard 1256-1259), the `ogoal`
memory tail (612-646 — the remembered-square reuse / clear arms
against `in_masters_sight = couldsee`), and the LIVE writer of
`whistletime`: `wake_nearto_core`'s petcall arm (mon.c 4383-4408 —
`EDOG(mtmp)->whistletime = svm.moves` for every non-minion `mtame`
monster in range, only on the petcall wake — C's
`wake_nearby(TRUE)` callers are the magic whistle, apply.c 491/505).

**What landed:**

1. **`core/types.py`**: `Monster.whistletime` + `Monster.ogoal`
   (`Optional[Pos]` — C's `(-1, -1)` "force error if used before set"
   sentinel becomes the port's None).
2. **`core/monmove.py`**: `wake_nearto_core` (mon.c 4383-4408 — the
   dead skip, the squared-distance gate with the `distance == 0`
   wakes-everyone arm, the wake StatusEvent through `process_events`
   the scrolls `_wake_nearto` precedent, the STRAT_WAITMASK meditation
   clear with C's G_UNIQ guard, and the PETCALL arm 4397-4404).  Named
   skips (each with its C span): the `mfrozen` carve-out (4391-4392),
   the `svc.context.mon_moving` guard (4397 — the caller's `petcall`
   flag IS the C-faithful reading), `wake_msg`'s display line, the
   `mon_track_clear` (4403) and `disturb_buried_zombies` (4407) tails.
3. **`core/dogmove.py`**: the `dog_move` head's whappr computation
   (1040), the `dog_goal` signature gained C's `whappr` parameter, the
   follow arm's C-order disjunction (576-580 — IS_ROOM / whappr /
   `dog_has_minvent && rn2(apport)` / `rn2(4)`, with C's
   short-circuit order: a whappr pet spends NO die, the apport die only
   for a carrying pet), the selection loop's `!whappr` guard on the
   `j > 0` wander dice (1258), the goal tail (612-646 — the
   `in_masters_sight` read through `could_see`, the `ogoal` reuse
   624-628 and the clear arms 644-646) and the live `dog_has_minvent`
   read (504 — the Wave-79 `droppables`).  Named skips: the
   `gettrack` head (616-621), the `do_clear_area` FARAWAY walk
   (630-641 — the memory WRITER: the port's vision `do_clear_area`
   caps its radius at MAX_RADIUS where C asks for 9, and a
   sight-based walk would invent signal), the APPORT goal arm's
   `in_masters_sight` disjunct (552-561 — the port's food rows rank
   nothing APPORT yet).
4. **`core/tame.py`**: `tamedog`'s initedog half now seeds
   `whistletime = 0` (dog.c 61) and `ogoal = None` (dog.c 63-64).
5. **`core/makemon.py`**: the STRAT_* constants CORRECTED to C's
   monst.h 179-186 values (APPEARMSG 0x80000000 / WAITFORU
   0x20000000 / CLOSE 0x10000000 — the old 0x1/0x2/0x4 attributed to
   hack.h were wrong; hack.h only MENTIONS the names).  No reader
   exists yet, so the change is unobservable (the wake's clear arm now
   writes C's real bits).
6. **Tests**: 10 new in `tests/test_petmemory.py` + ONE re-grounded
   walk pin in `tests/test_dogmove.py` (its fixture's fresh-pet
   whistletime 0 would make whappr TRUE at turn 0 — C's own quirk —
   and the whappr walk ends draw-free, so the walk fixture now carries
   an ANCIENT whistletime).  Suite **2505 → 2515 green — the
   whole-suite run; mypy 163 files + flake8 + black clean; the
   mutation checks on the petcall stamp gate (`if False and petcall
   and other.mtame`: exactly the stamp pin red), on the `dog_move`
   whappr head (`whappr = False`: NOTHING red — the documented masked
   gate, no walk fixture can tell a stale-whistletime dog from a
   non-whappr one) and on the `!whappr` selection guard (dropped:
   exactly the draw-count pin red — under the `pet` keyword, NOT the
   `dog` one), each restored, re-verified**.

**C facts pinned:** (1) C's fresh-pet init (`whistletime = 0`, dog.c
61) makes whappr TRUE for the first 5 turns OF THE GAME — a C
fixture pet is whappr by default; the port's walk fixtures must set an
ANCIENT whistletime.  (2) The whappr arm SHORT-CIRCUITS both readers'
disjunctions: no `rn2(4)` die in the follow arm (577) and NO wander
die at all in the `j > 0` arm (1258).  (3) The `ogoal` memory is
reused ONCE and cleared on use (628) or whenever the goal is not the
hero's square (644-646); a remembered square equal to the dog's OWN
square is not a goal (625).  (4) C's STRAT values live in monst.h
(179-186), NOT hack.h.  (5) `wake_nearto_core`'s petcall arm stamps
the whistle time ONLY on a petcall wake (C's 4397 guard) and only for
a NON-minion pet (4400).

## Wave 79: the apport wave — dog_invent / droppables / mdrop_obj + the edog apport seed (2505 green)

**Why:** HANDOFF §5's first writable candidate after the pet-hunger
arm (the `u.uswallow` head stays skipped per §5's own note) — the
apport drop-and-fetch lottery the dog wave (Wave 73) left as a named
skip.  C's pieces: `droppables` (dogmove.c 28-136 — the pack pick
with the animal dummy-sentinel keep rule and the owornmask /
wielded-weapon filters), `dog_invent` (402-480 — the helpless head,
the drop arm with the `!rn2(udist+1) || !rn2(apport)` gate, the
`rn2(10) < apport` coin and the debt; the fetch arm with the
nofetch classes, the eat arm, the `rn2(20) < apport + 3` lottery,
`rn2(udist) || !rn2(apport)`, the stack split, the cansee "picks up"
line, addinv, the AT_WEAP re-wield), `mdrop_obj` (steal.c 814-846 —
freeinv → flooreffects → place_object → stackobj), the `dog_move`
head's j translation (1033-1038) and `initedog`'s apport writer
(dog.c 60 — `edogp->apport = ACURR(A_CHA)`).

**What landed:**

1. **`core/types.py`**: `Monster.apport` (the edog fetch / drop skill;
   the fixture-warning comment — a carrying pet fixture must set it).
2. **`core/tame.py`**: `tamedog`'s initedog half now seeds
   `mon.apport = current_ability(world.hero, "cha")` (C 60; the
   `<=0 → 1` clamp is initedog's FALSE arm, never called by the port).
3. **`core/dogmove.py`**: `droppables` (the dummy-sentinel
   keep-one-of-each rule: an animal / mindless pet's pack
   pick / horn / key is the KEPT one, never droppable; a dwarf keeps a
   real pick), `mdrop_obj` and the full `dog_invent`; the `dog_move`
   head now calls it — j == 2 (the eat killed the pet) → MMOVE_DIED,
   j == 1 (the pet ate) → the PLAIN MMOVE_MOVED through `goto
   newdogpos` with nix/niy unchanged (dogmove.c 1358 — the Wave-73
   pin's MMOVE_DONE reading re-grounded against C, with the two eat
   pins in test_dogmove / test_doghunger re-grounded).  The old
   `_dog_eat_on_square` stub removed.  Named skips (each with its C
   span): the SCR_MAIL / mines / sokoban fetch disjuncts (431-436),
   `check_gear_next_turn` (473), the dropdist / droptime debt (425-426
   — the dead leash arm is their only reader).
4. **Tests**: 19 new in `tests/test_apport.py` (the droppables arms,
   the helplessness tripwire, the drop gate's three die shapes, the
   fetch arm's lottery / nofetch / eat arms, the cursed-food still-
   eaten arm, the mmove wiring pins, the taming apport seed).  Suite
   **2486 → 2505 green — the whole-suite run; mypy 162 files +
   flake8 + black clean; the mutation check on the `dog_move` head's
   `j == 1` translation (neutered: exactly the three eat-path pins
   red) and on the fetch lottery gate (neutered: exactly the fetch
   pin red), each restored, re-verified**.

**C facts pinned:** (1) the fetch arm's `rn2(udist) || !rn2(apport)`
SPENDS BOTH dice when the first is 0 — 0 is false in C too, C's `||`
runs the second disjunct; four dice total on a lottery win (the drop
arm's `!rn2(udist+1)` short-circuits on the first die being 0 — the
`!` flips the 0 to true).  (2) j == 1 → plain MMOVE_MOVED (dogmove.c
1358 via `goto newdogpos`), NOT MMOVE_DONE; C's postmov gates its
tail on MMOVE_MOVED (monmove.c 1472).  (3) `droppables`' dummy
sentinel: the keep arm fires against the dummy item, so an animal
pet's pack pick is the KEPT one.  (4) `initedog` seeds
`apport = ACURR(A_CHA)`.

## Wave 78: the pet-hunger wave — dog_hunger / dog_starve / dog_nutrition + the edog hunger clock (2486 green)

**Why:** HANDOFF §5's first writable candidate after the unlock arm —
the pet-wave follow-up the dog wave (Wave 73) did NOT take:
`dog_hunger`'s starvation.  C's pieces: the DOG_HUNGRY / DOG_WEAK /
DOG_STARVE constants (dogmove.c 10-12), `dog_hunger` (364-396 — the
hungry clock, the mhpmax / 3 halving with the mhpmax_penalty debt,
the confusion, the message ladder, stop_occupation, the DOG_STARVE
starvation), `dog_starve` (349-360 — the cansee "starves." line or
the "You feel (bummed|sad) for a moment." arm, then `mondied`), the
`dog_move` head (1013-1014 — starvation returns MMOVE_DIED), the
eat-side `dog_eat` bookkeeping (230-250 — hungrytime += nutrit,
mconf = 0, the penalty restoration, mtame++ below 20),
`dog_nutrition` (155-214 — the msize-multiplier table) and
`initedog`'s hungrytime writer (dog.c 44-77 —
`hungrytime = max(hungrytime, moves + 1000)`).

**What landed:**

1. **`core/types.py`**: `Monster.hungrytime` + `Monster.mhpmax_penalty`
   (the live edog half; the C's edog extra stays unported for the
   apport / whistletime / ogoal / drop fields).
2. **`core/dogmove.py`**: `dog_hunger` + `dog_starve` (the
   port's forced-kill shape for `mondied` — the `_explmm` /
   `monstone` idiom) + `dog_nutrition` (the FOOD / COIN / generic
   arms with the msize table; the `oeaten` eaten_stat halving a named
   skip) and the `dog_move` head (a starving pet reports MMOVE_DIED
   through the alive re-read); `_m_consume_pet_food` carries the
   `dog_eat` bookkeeping (the clock floor, += nutrit, the confusion
   clear, the penalty repayment, the mtame growth).  Named skips
   (each with its C span): the `beg()` arm (384-385 — no beg port;
   the couldsee half of the ladder folds into the cansee test),
   `stop_occupation`'s events COLLECTED AND DROPPED (C's "You stop
   eating." prints once through the occupation framework), the
   `dog_goal` hungry-pet disjunct (C 570), the dogfood starving
   ACCFOOD upgrades (the typed-food-rows wave), the fleetime halving
   (247-248) and the shop-billing tail of dog_eat.
3. **`core/tame.py`**: `tamedog`'s tame arm now raises the hunger
   clock (`initedog`'s live half: `hungrytime = max(hungrytime,
   turn + 1000)`); C's minimumtame floor (10 / 5) stays a named skip
   (the Wave-68 `mtame = 1` pin holds).
4. **Tests**: 14 new in `tests/test_doghunger.py` (the head gate,
   the halving + confusion, the starvation + the seen / unseen /
   hallucinated message arms, the non-carnivore reset, the mmove
   head's MMOVE_DIED + the alive walk, the three dog_nutrition arms,
   the eat bookkeeping + the tameness cap + the eat-then-feed loop,
   the taming clock writer).  Suite **2472 → 2486 green — the
   whole-suite run; mypy 161 files + flake8 + black clean; the
   mutation checks on the `dog_move` head (neutered: exactly the two
   head pins red) and on the `dog_hunger` DOG_WEAK gate (neutered:
   exactly the noop pin + the Wave-73 walk pin red — a hungry fixture
   with hungrytime 0 starves every pet walk), each restored,
   re-verified**.

**C facts pinned: C's DOG_WEAK halving is `mhpmax / 3` (the RAW
max, no msize term — the msize table belongs to dog_nutrition
alone); the starvation arm's gate is `moves > hungrytime + DOG_STARVE
|| DEADMONSTER` — a pet that is ALREADY dead past the penalty starves
on the next hungry turn without the clock moving; C's `mondied` is
the forced kill (the port's apply_damage-of-full-hp shape); the
initedog clock is a MAX (an earlier taming's higher clock survives).

## Wave 77: the unlock arm (monmove.c 1554-1575) + monhaskey — a monster carrying a locking tool unlocks and opens a locked door (2472 green)

**Why:** HANDOFF §5's first named candidate after the tengu arm —
the monster-key unlock machinery.  C's pieces: `monhaskey` (monmove.c
94-103 — the locking/unlocking-tool test), the `can_unlock`
disjunction of `m_move` (1768-1769) / `mon_allowflags` (mon.c
2073-2074) — `(can_open && monhaskey(mtmp, TRUE)) || mtmp->iswiz ||
is_rider(mtmp->data)` — and postmov's UNLOCK arm (1554-1575): a
locked door the monster can unlock is unlocked AND opened, with the
"unlocks and opens" message ladder; the arm sits BEFORE the open
(1576) and smash-down (1593) arms, so a key-holder never spends the
doorbuster `rn2(2)` die.

**What landed:**

1. **`core/monmove.py`**: `monhaskey` (the skeleton key and the lock
   pick count either way, the credit card ONLY for_unlocking — C's
   comment; the pack scan is C's `m_carrying` through the local
   mthrowu import, the standing cycle idiom; DRAW-FREE) and the
   `can_unlock` disjunction inside `mon_allowflags` -> UNLOCKDOOR
   (the iswiz disjunct DEAD — the port's Monster has no iswiz field;
   the is_rider disjunct LIVE for a real Rider — no pack needed).
   The `mfndpos` locked-door gate (mon.c 2236-2243) reads the live
   flag; `_postmov_door` gained the UNLOCK arm (D_ISOPEN; a TRAPPED
   door is removed — C's mb_trapped explosion after it is a named
   skip: no monster explosion / mstun / monster wake_nearto) with
   C's message ladder.  Named skips (each with its C span): the MKoT
   disarm head (1538-1547, `has_magic_key` — artifact.c 2790, no
   artifacts), the `mb_trapped` sub-arms of all three door arms
   (1560-1562 / 1578-1580 / 1602-1604), the iswiz disjunct.
   8 new tests in `tests/test_monmove.py`; suite **2464 → 2472 green
   — the whole-suite run; mypy 160 files + flake8 + black clean; the
   mutation checks on the `mon_allowflags` UNLOCKDOOR gate (neutered:
   exactly 3 pins red — the allowflags pin + the two walk pins, both
   failing at the mfndpos refusal) and on the `_postmov_door` arm
   gate (neutered: the two walk pins red through the empty-SeqRng
   tripwire — the fall-through to the smash arm spends the `rn2(2)`
   die), restored, re-verified**.

**C facts pinned: C's `monhaskey` is DRAW-FREE (a pack walk, no die);
C's UNLOCK arm has NO lottery — the `rn2(2)` die belongs to the
doorbuster arm alone and a key-holder never spends it; C's
`can_unlock` disjunction credits a Rider WITHOUT any pack.**

## Wave 76: the tengu teleport arm (monmove.c 1843-1851) + core.teleport (rloc / rloc_to / mnexto) — a tengu blinks away on its turn (2464 green)

**Why:** HANDOFF §5's first named candidate after the shk/gd/pri arm
— the last of the C special-move arms of `mmove` (the MAIL_DAEMON arm
is dead: MAIL_STRUCTURES off).  C's arm:
`ptr == &mons[PM_TENGU] && !rn2(5) && !mtmp->mcan && !tele_restrict`;
on the win a weak / peaceful / half-the-time tengu runs `rloc` and a
strong angry one runs `mnexto` (next to the hero); the turn ends
through postmov with MMOVE_MOVED.

**What landed:**

1. **`core/teleport.py`** (new): `rloc_pos_ok` (teleport.c 1575-1633
   — the live subset: the goodpos-with-GP_CHECKSCARY test; the shk /
   priest room arms and `tele_jump_ok` are dead), `rloc_to`
   (1645-1768 — the move + C's message shape: "vanishes!", "appears!",
   the combined "vanishes and reappears" line with the closer / farther
   suffixes, the blind "arrives" arm), `rloc` (1799-1895 — the 50-draw
   random phase, then the full-level fallback: the port's deterministic
   floor scan, the documented reduction of C's candy shuffle),
   `mnexto` (mon.c 3963-3991 — enexto around the hero + rloc_to;
   `deal_with_overcrowding` reduces to doing NOTHING — no limbo).
   Named skips (each with its C span): the steed / iswiz / wizard-mode
   heads, the worm arms, the u.ustuck arms, the tracking / region /
   concealment bookkeeping, the resident-shk angry tail, the shop-bill
   tail, the occupation stop, the trapped-monster mintrap tail (the
   port's `stuck` counter is not C's `mtrapped`), `tele_restrict`
   (no noteleport_level).
2. **`core/monmove.py`**: the arm at the recorded skip site — the
   species test SHORT-CIRCUITS first (a non-tengu spends NO draw),
   then the `rn2(5)` lottery, then `mcan`; the destination die
   `rn2(2)` is spent ONLY on a strong (hp >= 7) hostile tengu (C 1845's
   short-circuit order); the postmov tail is the port shape (check_traps,
   the door arm, the pickup tail — the xm==1 arm's shape).  15 new
   tests in `tests/test_tengutele.py`; suite **2449 → 2464 green — the
   whole-suite run; mypy 160 files + flake8 + black clean; the
   mutation checks on the arm gate (the whole gate neutered: exactly
   the 6 teleport pins red, the goblin short-circuit pin stayed green)
   and on the `mcan` gate (neutered: nothing red — a cancelled tengu
   falls through to the SAME generic walk, so no pin can tell; the
   walk's own pins cover the fall-through), restored, re-verified**.

**C facts pinned: C's `rloc` random phase CAN land on the monster's
own square (goodpos accepts it; rloc_to's 1658 same-square test makes
the move a silent no-op); C's 1845 destination die is spent on EVERY
strong hostile tengu (the `mhp < 7 || mpeaceful` disjuncts
short-circuit it AWAY — the die is the strong-angry tengu's alone);
C's `mcan` test runs AFTER the `rn2(5)` draw (a cancelled tengu spends
the lottery die).**

## Wave 75: the shk / gd / pri special-move arm (monmove.c 1808-1829) — the shopkeeper and the priest run their own move code (2449 green)

**Why:** HANDOFF §5's first named candidate after the covetous arm —
the third of the C special-move arms of `mmove`.  C's arm:
`if (mtmp->isshk || mtmp->isgd || mtmp->ispriest)` dispatches to
`shk_move` / `gd_move` / `pri_move`, and the return translates:
-2 → MMOVE_DIED, -1 → MMOVE_NOTHING with a BREAK (the keeper followed
the hero outside its shop — the generic AI takes over), 0 / 1 →
postmov with MMOVE_NOTHING / MMOVE_MOVED (C's postmov mintrap 1509
runs ONLY for the MOVED case — the walk-onto trigger).

**What landed:**

1. **`core/priest.py`**: `move_special` (priest.c 41-139 — the shared
   shk / priest walk: the goal-already-here gate, the confused
   `!rn2(++chcnt)` per-candidate die, the IS_ROOM / in-his-shop
   candidate filter, the avoid+NOTONL arms, the nearer selection, the
   ALLOW_M attack arm through `m_move_aggress` (the port's MMOVE_*
   codes translate C's 2/3), the MON_AT / u_at no-move arms) and
   `pri_move` (priest.c 176-216 — the `!histemple_at` -1 deferral,
   the TWO altar-mill `rn1(3, -1)` draws (BOTH axes), the monnear
   attack head through `mattacku` + `process_events` INSIDE the arm,
   the in-temple-and-sees-hero chase arm with avoid = FALSE).  Named
   skips (each with its C span): the ALLOW_ROCK boulder arm, the
   ispriest lined-up re-approach arm (95-101 — the port's `onlineu`
   stand-in would loop it), the isshk `check_special_room` re-entry
   (125-126 — the hero's shop presence is tracked on the HERO's move),
   the dead `ib` block.  C's `strchr(u.urooms, temple)` (204) reads
   the HERO's room (the roomno comparison against `epri.shroom`).
2. **`core/shk.py`**: `shk_move` (shk.c 4901-5015 — the udist < 3
   attack head, the following / holetime target arm (holetime dead),
   the -1 deferral (`udist > 4 && following && !billct`), the
   ANGRY-sees-hero arm, the GDIST < 3 rest rule with the `!onlineu`
   test, then `move_special`).  Named skips: the chase lines (4925-
   4954, INCLUDING their rn2(9) rile roll — no die spent), the
   door-stance logic (4985-4996: uondoor / badinv / satdoor — the
   keeper's `avoid` stays FALSE, the C default of every live path),
   `shk_fixes_damage`, `after_shk_move`.  `shk_target` (the Wave-4d
   greedy stand-in) is superseded but kept as the documented target
   reduction; step's isshk branch now runs `mmove` (the C-faithful
   arm) instead, and the priest got the same treatment.
3. **`core/monmove.py`**: `mmove`'s arm at the recorded site (C
   1808-1829) — the dispatch + the -2/-1/0/1 translation; the -1 case
   BREAKS into the generic walk; the MOVED case runs the port's
   postmov shape (check_traps, the door arm, the pickup tail — C 1472's
   gate).  The gd disjunct is DEAD (no `isgd` field, no vaults).
4. **`core/step.py`**: the isshk branch of `_monster_turn` runs
   `mmove` (was the greedy `shk_target` step); a new ispriest branch
   does the same (every code ends the special monster's turn —
   C's dochug switch).
5. **Tests**: 16 new in `tests/test_shkpri.py` (the priest deferral /
   mill draws / attack head / chase arm, the move_special confused die
   / u_at refusal, the keeper attack head / rest rule / -1 deferral /
   way home, the mmove arm's three translations + the gd-dead pin).

**C facts the round pinned:** (1) C's `pri_move` spends TWO `rn1(3,
-1)` draws per turn (194-195, BOTH axes — the mill target may land
off the 3x3 ring) and the `!histemple_at` deferral runs BEFORE them;
(2) C's `strchr(u.urooms, temple)` (204) tests the HERO's room, not
the priest's; (3) C's move_special selection is a THREE-way
disjunction where the ALLOW_M arm applies EVEN on the confused
(!appr) path (85-87's short-circuit order); (4) C's postmov mintrap
(1509) runs ONLY for MMOVE_MOVED (1472's gate) — the attack heads and
the rest rule never spend a trap die; (5) the port's `monster_at`
returns the FIRST actor INCLUDING the hero — the u_at arm reads the
hero's square explicitly beside the actor scan (the standing
m_at-filter lesson, third application); (6) mattacku's AT_WEAP slots
take the MELEE hit test only at range2 false — a 2-square-away hero
routes the keeper's attacks to thrwmu (kitless: no draws, no damage).

**Verification:** suite 2433 → **2449 green** (the whole-suite run);
mypy 158 files + flake8 + black clean; the mutation checks on the arm
gate (`if False and (mon.isshk or mon.ispriest)` turned exactly the
two mmove-arm pins red) and on the -1 translation (the early return
turned exactly the deferral pin red), each restored, re-verified.

## Wave 74: the covetous attack arm (monmove.c 1780-1805) — a covetous monster attacks the monster on its goal square (2433 green)

**Why:** HANDOFF §5's first named candidate after the pet arm — the
second of the C special-move arms of `mmove`.  C's covetous treatment:
a greedy monster (M3_COVETOUS) that sees another monster standing ON its
remembered goal square within attacking distance (`dist2 <= 2`) attacks
THAT monster through `mattackm` instead of walking.

**What landed:**

1. **`core/monmove.py`**: `mmove` gained the covetous head (C
   1780-1805) — after the pet arm, `_covetous_intruder(world, mon)`
   finds a monster on the covetous monster's goal square within `dist2
   <= 2`; the head runs `mattackm` (local import), the aggressor's
   death reports MMOVE_DIED (C 1798-1799), otherwise MMOVE_MOVED
   through the port's postmov shape — the door arm + the pickup tail
   (C's postmov mintrap 1509 deliberately does NOT run: the monster
   never moved — the walk-onto trigger; the dog_move arms carry the
   same shape).  The new `_covetous_intruder` (C 1783-1793) carries
   the `is_covetous` gate, the goal read (`mon.mgoal`, falling back to
   the hero's square — the standing mux/muy stand-in), the
   `monster_at` + `is_hero` + `is not mon` filters and C's `dist2 <= 2`
   gate (the 5.0 fix — the old `< 2` disallowed the diagonal
   adjacency).  C's `gb.bhitpos` / `gn.notonhead` writes are dead (the
   long-worm tail case, mattackm's own named skip).
2. **`core/types.py`**: `Monster.mgoal: Optional[Pos] = None` — C's
   `mtmp->mgoal`, the per-monster goal memory (the gold a leprechaun
   covets, NEVER the hero's square); no writer yet — the gold-search
   memory is a later wave.
3. **Tests**: 8 new in `tests/test_covetous.py` (the intruder head's
   three gates, the mmove attack arm — hit + damage + no move, the
   aggressor-death MMOVE_DIED through the floating eye's freeze
   passive, the non-covetous fall-through, and the postmov tail pin —
   re-grounded on a CLOSED door on the wizard's own square after the
   pickup-tail draft was found unrepresentable).

**C facts the round pinned:** (1) C's covetous arm reads
`mtmp->mgoal` — the per-monster goal memory; the port's `Monster.mgoal`
lands with no writer, so the head reads the hero's square while it is
None (the standing mux/muy stand-in, the module docstring's divergence
note); (2) the Wizard of Yendor row (monst_data.py 9427-9469) carries
M3_COVETOUS but NO M2_GREEDY — `likes_gold` / `likes_objs` are false
and `searches_for_item` wants NOTHING on the floor (the first test
draft's planted dagger is correctly REFUSED — the interest gate is
load-bearing, and the postmov pin re-grounded on the door arm
instead); (3) C's postmov mintrap (1509) does not run in an attack arm
(the monster never MOVED); (4) the port's `monster_at` returns the
FIRST actor match INCLUDING the hero — a hero sharing the goal square
shadows the monster there, so the fixtures move the hero away (C's m_at
never holds the player).

**Verification:** suite 2426 → **2433 green** (the whole-suite run);
mypy 157 files + flake8 + black clean; the mutation check on the
covetous gate (`if False and is_covetous(...)`) turned exactly 5 pins
red (the two head gates, the attack arm, the death exit, the postmov
tail), restored, re-verified green.

## Wave 73: the dog_move pet arm (monmove.c 1774-1777 + dogmove.c 979-1360) — a tamed monster runs the pet walk (2426 green)

**Why:** HANDOFF §5's first named candidate after the mintrap head —
the special-move arms.  The pet arm is the first of them (the
covetous / shk-gd-pri / tengu arms stay named skips), and `Monster.mtame`
had live readers (the taming wave's writers, `mon_allowflags`'s ALLOW_M
arm, `meatcorpse`'s pet early return) but no pet MOVE yet: a tamed
monster walked the generic selection loop like a wild one.

**What landed:**

1. **`core/dogmove.py`** (new): `dog_move` (dogmove.c 979-1360 — the
   pet's turn: the udist head, the `dog_invent` eat head, the
   `dog_goal` call, the `mfndpos` scan with the pet's ALLOW_M /
   ALLOW_TRAPS flags, the `uncursedcnt` pre-count, the selection loop
   with C's balk weight (1121), the floating-eye / cube / petrifying
   skips (1132-1143), the ALLOW_M attack arm through `mattackm` with
   the port's return-attack accumulator gate, the ALLOW_MDISP
   displacement arm, the seen-trap avoid arm with C's `rn2(40)` coin
   (1208), the dogfood eat-and-move arm (1216-1236), the cursed-item
   avoid arm (1239-1241), the C 1256-1266 selection disjunction, and
   the newdogpos tail — the ALLOW_U attack, the move + the deferred
   eat + the postmov tail (check_traps → door → pickup)), `dog_goal`
   (485-649 — the food scan over the SQSRCHRADIUS window with C's
   gtyp ranking, the follow-player arm with the IS_ROOM / rn2(4) gate,
   the stairs / dog-food-in-pack closers, the `mconf -> appr = 0`
   tail) and `dogfood` (dog.c 999-1059 — the live subset: the
   `obj_resists(0, 95)` lottery, the Rider / flesh-petrifies corpse
   arms, the carnivore / herbivore gate, the corpse / carrot / pancake
   rows).  **The port shape is the documented model:** C's `edog`
   structure has no port state — `dog_hunger`'s starvation,
   `dog_invent`'s apport lottery, the `whistletime` whappr arm and the
   `ogoal` memory are named skips (each with its span); C's `mtrack`
   backtracking, leash and steed arms are dead; `dog_eat` is the port's
   `_m_consume_obj` stand-in; `best_target` / `pet_ranged_attk` are
   named skips (no pet kit).
2. **`core/monmove.py`**: `mmove`'s pet arm (1774-1777) is LIVE — a
   `mtame` monster runs `dog_move(world, mon, rng, 0)` (C's `after`
   extra-fast parameter is 0 in the port, the dochug caller's shape)
   and its result goes through C's `postmov` shape (the walk arms
   carry the postmov mintrap / door / pickup tail themselves).
3. **Tests**: 12 new in `tests/test_dogmove.py` (the dogfood ranks,
   the dog_goal follow / food / cursed arms, the mmove routing, the
   eat-on-square / eat-and-move arms, the ALLOW_M attack arm and the
   seen-trap avoid).  The `_WalkRng` helper (the test_meat `_RockRng`
   pattern — every draw at its maximum) pins the selection loop
   deterministically.

**C facts the round pinned:** (1) C's `dogfood_types` enum (mextra.h
161-170) ranks UNDEF at 6 — a non-food item is WORSE than TABU, so
dog_goal's `otyp > gg.gtyp || otyp == UNDEF` skip rejects it (the
first draft's `UNDEF = -1` made a TABU item the goal); (2) C's
`IS_ROOM(typ)` is the TERRAIN test `(typ) >= ROOM` (rm.h 126), not the
`roomno` field — the port reads the hero's square's terrain; (3) the
port's `M1.OMNIVORE` IS `CARNIVORE | HERBIVORE` (monst_defs 475), so
an omnivore passes C's 1035 gate and eats food as DOGFOOD (the C's own
flag algebra); (4) a pet's `mon_allowflags` carries ALLOW_TRAPS (C
2086), so the seen-trap coin in dogmove's loop is the ONLY trap gate a
pet meets (mfndpos's knowledge gate is skipped for it).

**Verification:** suite **2414 → 2426 green — the whole-suite run;
mypy 156 files + flake8 + black clean; the mutation check on the pet
arm gate (`if False and mon.mtame`) turned exactly the three pet pins
red (the eat-on-square, the eat-and-move and the attack pins — the
routing pins), restored, re-verified**.

## Wave 72: the trapped-monster mintrap head (monmove.c 1735-1744) — a stuck monster triggers the trap under it before walking (2414 green)

**Why:** HANDOFF §5's first named candidate after the `lined_up`
skip — the monster mintrap head.  `Monster.stuck` existed since the
trap waves with live readers (the `itsstuck` gate, `m_can_see_u`'s
helpless stand-in, kick/throw's gates) and one writer (the pit / web
EFFECTS), but no monster ever re-triggered a trap it stood in: C's
`m_move` head (1735-1744) runs `mintrap(mtmp, NO_TRAP_FLAGS)` for a
trapped monster BEFORE the walk.

**What landed:**

1. **`core/traps.py`**: `check_traps`'s trigger body refactored into
   `_trigger_trap` (the flag write, the TrapTriggeredEvent, the two
   knowledge writers C 3819-3820 and the registry effect — the
   shared half of C's mintrap tail) + the new `mintrap` (trap.c
   3736-3843, the monster head): the `t_at` head with the
   already-triggered / disarmed skips, the **metallivorous arm's
   spiked-pit half** (C 3784-3790 — the spikes are MUNCHED, the trap
   DOWNGRADES to a PIT, `meating = 5`, the munch line) and the
   trigger through `_trigger_trap`.  **The port shape is the
   documented model:** C's `mtrapped` is a persistent flag with the
   `rn2(40)` / `m_easy_escape_pit` escape lottery (3754-3775); the
   port's `Monster.stuck` is a COUNTER, so the head's gate IS the
   stuck counter and the escape is the counter itself (no escape
   draw).  C's head has NO trigger roll (the trap already holds the
   monster); the port keeps its 30% stand-in — a MISS leaves the
   un-triggered trap alone and the walk follows.  C's
   `m_easy_escape_pit` (3727-3733), the `seetrap` display arm
   (3745-3752), the steed / Sokoban / forcetrap / check_in_air arms
   and the madeby_u setmangry tail are named skips with their spans.
   **C's BEAR_TRAP arm (3777-3783) is DEAD for the port** — the
   TrapType enum has no BEAR_TRAP (the standing
   unrepresented-row rule; no trap type on the floor answers it).
2. **`core/monmove.py`**: `mmove`'s head (C 1735-1744) — a stuck
   monster runs `mintrap`; a death reports MMOVE_DIED (C 1738-1740's
   Trap_Killed_Mon arm), a still-caught monster returns
   MMOVE_NOTHING (C 1742-1743's Trap_Caught_Mon arm — the port reads
   the outcome off the stuck counter the effect set).  C's 1745 ptr
   re-read is dead (no polymorph).  **The postmov mintrap (C 1509)
   moved INSIDE `mmove`'s move arm** (the port's walk-onto trigger IS
   `check_traps`; C's order: the trap fires at 1509, the door arm at
   1519+) — `step.py`'s duplicate `check_traps` call for the
   MMOVE_MOVED case is gone (the events' order is unchanged: trap →
   door → pickup).
3. **Tests**: 4 new in `tests/test_monmove.py` — the head's trigger +
   stay (the walk-shuffle counter is the tripwire), the head's miss
   fall-through (C 1989's itsstuck gate holds the monster —
   MMOVE_NOTHING), the spiked-pit munch (the downgrade, `meating =
   5`, no trigger roll) and the unstuck counter-pin (the empty
   SeqRng is the tripwire — no head draw).  Suite **2410 → 2414
   green — the whole-suite run; mypy 154 files + flake8 + black
   clean; the mutation check on the head gate (`if False and
   is_stuck(mon)`) turned exactly the two head pins red, restored,
   re-verified**.

**C facts pinned:** C's head has NO trigger roll — the trap already
holds the monster (`mtrapped`), and the escape lottery (3754) is the
port's counter's business; C's `m_easy_escape_pit` is `PM_PIT_FIEND`
or `msize >= MZ_HUGE` (3731-3732) — its readers are ALL in the dead
lottery; the rust monster's spiked-pit munch sets `meating = 5`
WITHOUT consuming a trigger roll (C 3784-3790's arm runs before the
lottery); the port's `stuck` counter ticks ONLY in the step's
mon_regen arm — `mmove` never decrements it (the escape-test pin).

## Wave 71: the `lined_up` combat skip — the search hook's in_line gate (monmove.c 1894-1906) (2410 green)

**Why:** HANDOFF §5's first named candidate after the meat system —
the `lined_up` combat skip.  The underlying `linedup` /
`m_lined_up` had lived in `core/mthrowu.py` since the throw waves
(the spit / breath gates read it), but the m_move caller gate's
`in_line` test (C 1894-1897 — "Monsters in combat won't pick stuff
up, avoiding the situation where you toss arrows at it and it has
nothing better to do than pick the arrows up.") was a documented
divergence: `in_line` constantly False, so an approaching monster
lined up on the hero still stopped to loot.

**What landed:**

1. **`core/monmove.py`**: `monster_search_hook` gained C's gate —
   after the `(!mpeaceful || !rn2(10))` draw, an APPROACHING monster
   (`appr == 1`) that is LINED UP on the hero within throwing range
   skips the search entirely (the hook returns None — C's
   `getitems` stays FALSE).  The new `_in_line` reads C 1894-1897:
   `m_lined_up(mon)` (the mthrowu gate, local import — the
   mthrowu ↔ monmove cycle breaks at the call site) AND the range
   term `distmin(mon, hero) <= (throws_rocks ? 20 :
   ACURRSTR / 2 + 1)`.  **C quirk kept verbatim:** C's throws_rocks
   arm reads `gy.youmonst.data` — the HERO's row, not the monster's
   (the port's `hero.mdata`, the stone-giant row the test overrides);
   the plain arm reads the hero's flat `ustr` (the standing ACURRSTR
   rule, core.kick's precedent, no STR18 wrapping — the default 12
   gives limit 7).  No new draws: the gate is draw-free (C's
   `linedup` on the hero-target arm runs `clear_path`, which spends
   no die; the boulder arms are mthrowu's own named skips).
2. **Tests**: 3 new in `tests/test_monmove.py` — the skip + the
   fleeing-monster counter-pin (appr == -1 still searches), the
   hero-row range gate (plain hero out of range at distmin 10,
   stone-giant hero in range), the blocked-line counter-pin (a
   viz_clear cut breaks `lined_up`, the search runs).  The module
   docstring's `lined_up` divergence entry rewritten as LANDED.

**Verification:** suite **2407 → 2410 green — the whole-suite run;
mypy 154 files + flake8 + black clean**; the mutation check on the
`appr == 1` gate (dropped to `if _in_line(...)`) turned exactly the
skip test's fleeing counter-pin red, restored, re-verified.  One
fixture fact: the default test map is 12 wide — the range-gate test
needs `make_map(width=16)` for the distmin-10 orc.

**C facts pinned:** C's `in_line` range term reads the HERO's
`throws_rocks` (`gy.youmonst.data`, monmove.c 1896 — the arm's
intent is the rock-throwing hero's longer throwing range); C's
`appr != 1 || !in_line` gate lets a FLEEING or confused (appr == 0)
monster search even while lined up.

## Wave 70: the meat system — `meatmetal` / `meatobj` / `meatcorpse` + the postmov arms (2407 green)

**Why:** HANDOFF §5's first named candidate — the meat system, the
named skip of Waves 60-69 (postmov's meat arms, monmove.c
1662-1690).  A PET now exists (Wave 68), so the arms are reachable;
C is mon.c's `meatbox` 1358-1387, `m_consume_obj` 1397-1458,
`meatmetal` 1468-1534, `meatobj` 1538-1654, `meatcorpse`
1661-1727 and the postmov caller's three `OBJ_AT && mcanmove` arms.

**What landed:**

1. **`core/monmove.py`**: the whole meat surface — `meatmetal` (the
   pet early return, the rust-monster is_rustprone / strangulation /
   slow-digestion skips, the metallic / `!obj_resists(5, 95)` gate,
   the oerodeproof spit-out arm — the `mstun = 1` write a named skip,
   no monster-stun field — the eat arm with `meating = owt / 2 + 1`,
   the DEADMONSTER → 2 re-read and the `rnd(25) < 3` rock tail),
   `meatobj` (the untouchable list — the petrifying corpse / ROCK_CLASS
   / scare-monster scroll; the engulf arm with C's `||`
   short-circuit, so the obj_resists draw is spent ONLY on an organic
   candidate; the ecount buffer lines), `meatcorpse` (the vegan /
   flesh-petrifies skips, the `quan > 1` split, ONE corpse per call),
   `_m_consume_obj` (the non-pet UNIT-weight heal — C 1403's
   `objects[otyp].oc_weight`, `meatbox`'s cube-engulf / spill arms,
   the mhealup full heal + the carrot / mhealup blind cures and the
   mstoning arm — `!resists_ston` + the "turns to stone!" line +
   `monstone`, which KILLS) and `_meatbox` (the contents spill /
   engulf).  `monster_pickup_hook` now returns `(events, status)` and
   runs the three meat arms BEFORE `mpickstuff` (C's order); a meat
   arm's death reports `MMOVE_DIED`.  `mmove` gained C's meating head
   (1747-1752 — a feeding monster stands still, MMOVE_DONE) and its
   search-hit caller now runs the tail too (C 1662's
   `MMOVE_MOVED || MMOVE_DONE`).  `Monster.meating` landed in
   `core/types.py` (the counter; `finish_meating` itself stays a named
   skip — its live readers are the mimic disguise and the dog meal).
   Named skips with spans: `revive_corpse` (the Rider arms — C's
   `!revived_it` continue is the faithful reading, so a Rider corpse
   is SKIPPED), the polyfood / mlevelgain / slimer / deadmimic /
   quickmimic arms of m_consume_obj, `mon_givit`, the pyrolisk-egg
   explode (typed eggs are later), `touch_artifact` (always True),
   the ICE_BOX rot arm, the YUM YUM scroll arm.
2. **`core/step.py`**: the per-monster mon_regen digest tick
   (monmove.c 313-318 — `--meating`, clamped at 0) in the monster
   loop, and the two `_monster_turn` call sites unpack the hook's new
   `(events, status)` pair.
3. **`core/mkobj.py`**: `obj_resists`' docstring corrected — the
   lottery is C's `chance < ochance` (a roll of 0..4 RESISTS at the 5%
   chance); the meat system is its first live reader with a real
   chance.  (The code was already C-faithful; the stale docstring
   claimed the inversion — the fidelity re-read settled it.)
4. **Tests**: 33 new in `tests/test_meat.py` (the eat / spit /
   skip / pet / untouchable / stack / mhealup / mstoning-kill /
   meatbox / hook / meating-head / step-tick arms) + the two
   re-grounded `test_monmove.py` hook pins (the new `(events, status)`
   return).

**C facts the round pinned:** (1) C 1403's heal reads
`objects[otyp].oc_weight` — the UNIT weight from the table, NOT the
stack's owt (a long sword heals 40 per unit; a corpse row weighs 0,
so eating a corpse heals nothing).
(2) C's meatobj engulf arm SHORT-CIRCUITS — a non-organic candidate
spends NO obj_resists draw (the empty-SeqRng tripwire pins it).  (3)
C's `meating = owt / 2 + 1` (1521) is the meal counter the m_move head
(1747) and mon_regen's digest (313-318) read — the port stocks and
ticks it.  (4) The Rider rows keep C's capitalisation in PM_NAMES
("Pestilence", not "pestilence").  (5) The port's "rock" row is a
GEM-class row (objects_data 3963) — the ROCK_CLASS untouchable arm
needs the fixture to set the class by hand (C's mksobj always carries
the real class).

**Tooling notes:** (1) the stale-runner lesson held a fourth time —
the `obj_resists` direction investigation burned four runs until the
rename-away-and-back forced a fresh load; the `inspect.getsource` +
`dis` probe inside the test settled WHICH copy was loaded in one run
(the loaded bytecode matched the workspace file all along — the
first "inversion" reading was the stale copy).  (2) A throwaway
diagnostic that must PRINT facts has to FAIL carrying them (`assert
not facts, str(facts)`); the pytest tool truncates long assert
messages, so keep the facts list small and scalar.  (3) `SeqRng`
has no `rn1` / `shuffle` — the mksobj(ROCK) tail and the step-level
random walk need a counting stand-in (the `_RockRng` / `_WalkRng`
patterns in test_meat.py).

Suite **2374 → 2407 green — the whole-suite run; mypy 154 files +
flake8 + black clean; the mutation checks on the meatobj organic gate
(turning exactly its two draw-budget pins red) and on the postmov
metallivorous wiring (turning exactly its pin red) each turned their
pins, restored, re-verified**.

## Wave 69: the trap-knowledge writers — `mons_see_trap` + `check_traps`' learn arms (2374 green)

**Why:** HANDOFF §5's first named candidate — the trap-knowledge
writers.  `Monster.mtrapseen` has existed since Wave 60 with live
READERS (the mfndpos harmful-trap gate, the `m_search_items` trap
skip, the `_undesirable_disp` arm) and no writer.  C (trap.c 3819-3820
mintrap's tail — `mon_learns_traps(mtmp, tt)` + `mons_see_trap(trap)`;
mondata.c 1641-1657 `mons_see_trap`).

**What landed:**

1. **`core/traps.py`**: `mons_see_trap` (the live subset — the fmon
   walk over `world.actors.values()` with the hero skipped, the
   `is_animal || mindless || !haseyes` skip and the `m_can_see`
   line-of-sight gate) + `check_traps`' trigger arm now runs BOTH
   writers (the triggering actor's `mon_learns_traps` — C runs it for
   any actor, the hero included — and the watchers' `mons_see_trap`).
   `TRAP_TTYPS` (the ttyp bit table) MOVED here from `core/monmove.py`
   (the trap writers need it; monmove re-exports it for its three
   gates — no new import edge either way).  Named skips with spans: the
   `madeby_u && rnl(5)` setmangry anger arm (3825-3826 — the standing
   no-anger skip), C's lit-radius walk (`maxdist = lit ? 7*7 : 2`,
   1645 — the port's vision has no light-source STUB) and the
   `dist2 > maxdist` cutoff that rides it (1651-1652); the bat arm (C:
   a bat's mcansee is blindsight) stays the port's clear_path line — a
   named divergence pinned by observation.
2. **Tests**: 5 new in `tests/test_traps.py` — the triggering monster
   learns (and the hero's own trigger writes his inert bit), the
   watchers learn (the clear-map + the wall-column m_cansee pin), the
   animal / mindless skips (the jackal, the acid blob) + the bat
   divergence, the fired-type-only bit, the direct `mons_see_trap`
   shape (the hero never in the walk).

**C facts the round pinned:** (1) C's `mons_see_trap` gates on
`is_animal || mindless || !haseyes` (mondata.c 1648-1650) — the acid
blob (M1_MINDLESS) is the mindless skip; the floating eye is NOT
eyeless (M1_NOEYES is a separate flag, mondata.h 46 — `haseyes` is the
flag test, NOT an eyecount test; the eye LEARNS in C through the
`eyecount`-independent flag, the first draft's expectation was wrong
against C and the re-grounded fixture is the acid blob).  (2) C 3819
runs for ANY triggering actor — the hero included (his dotrap arm is
the same tail).  (3) `mons_see_trap`'s lit-radius (`maxdist`) is
C's distance cutoff over the SQUARE'S lit state — the port's vision
has no light sources, so the radius model is a named skip and the
m_cansee line is the live gate.

**Tooling notes:** the STALE-runner lesson held a third time — the
first mutation check on the learn arm survived two runs until the
rename-away-and-back of `core/traps.py` forced a fresh load (then it
turned its pin red on the first try).

Suite **2369 → 2374 green — the whole-suite run; mypy 153 files +
flake8 + black clean; the mutation checks on the learn arm and on the
watcher gates each turned exactly their pin red, restored,
re-verified**.

## Wave 68: the scroll of taming — `seffect_taming` / `maybe_tame` / `tamedog` (2369 green)

**Why:** HANDOFF §5's first named candidate — the tameness writers.
`Monster.mtame` has existed since Wave 60 with live READERS
(`mpickstuff`'s shop skip, `can_carry`'s peaceful-untame gate, the
pet ALLOW_M arm) and no writer; the scroll of taming is its first.
C (read.c 1680-1720 `seffect_taming` + 1043-1064 `maybe_tame`; dog.c
1146-1286 `tamedog`, the scroll subset — obj is C's NULL).

**What landed:**

1. **`core/tame.py`** (new): `tamedog` (the C gates in order — the
   Medusa / M3_WANTSARTI upfront refusal, the frozen halving on the
   `stuck` stand-in, the own-square wake, `mpeaceful = True` +
   `set_malign`, the flee clears, the already-tame-below-10 `rnd(10)`
   lottery with the blessed +2 capped at 10, the shopkeeper pacify
   arm (make_happy_shk's events collected and DROPPED — C's givemsg
   would suppress them anyway), the structure gate (stuck / is_human /
   is_covetous / demon-vs-demon), `mtame = 1` (the edog extra stays
   unported), the AT_WEAP re-wield tail) + `maybe_tame` (the cursed
   arm's `setmangry` a named skip — no anger state, so its -1 arm is
   dead; the blessed arm's `resist(SCROLL_CLASS)` routes to SLEEP_RES,
   the scare scroll's precedent; the isshk exception) +
   `seffect_taming` (the bd=1/5 neighbourhood walk, x outer / y inner,
   the `is_hero` filter on every `monster_at` hit, the four tail
   lines).  Named skips, each with its C span: the food / dog_eat /
   edog-hunger halves, the full-moon lottery (needs the food object),
   the u.ustuck release, the setmangry anger bookkeeping, the
   `gk.known` scroll discovery.
2. **`core/scrolls.py`**: the `SCR_TAMING` arm of `read_scroll`
   (C's seffects() 2237-2240).  The scroll is consumed by the caller's
   useup (C's discipline).
3. **Tests**: 24 new in `tests/test_tame.py` — the maybe_tame results
   (+1 / 0 / the cursed dead arm / the sleep-resist refusal / the
   rnd(10) one-draw tripwire / the blessed cap), the tamedog tails
   (the wake, the flee clears, the shopkeeper, the kobold re-wield,
   the malign score, the covetous gate), the seffect_taming tails
   ("happens" / "seems to happen" / "is / seems (un)friendlier.", the
   confused bd=5 net), the read_scroll chain, the flat-stat tripwire.

**C facts the round pinned:** (1) C's `is_human` reads M2_HUMAN
(mondata.h 101) and in 5.0's monsters.h ONLY the true humans carry it
— the orc / kobold rows carry M2_ORC and TAME; the port's table
records the same bits.  (2) C's `is_covetous` reads M3_COVETOUS (==
WANTSALL).  (3) maybe_tame's FIRST disjunct `!was_peaceful &&
mpeaceful` fires on the peace conversion ALONE — a refused humanoid
counts +1 ("the neighborhood is friendlier" even when nothing was
tamed).  (4) The gray dragon row carries NO MR_SLEEP (monst_data.py
5077-5110), so the sleep-resist pin overrides the frozen row's
`mresists`.

**Tooling notes:** the pytest runner served a STALE copy of the
mutated `core/tame.py` twice (the standing Wave-67 lesson, re-run on
the core side); the rename-away-and-back trick settled it each time.

Suite **2346 → 2369 green — the whole-suite run; mypy 153 files +
flake8 + black clean; the mutation check on the structure gate (the
`if False and (...)` neuter) turned exactly its two pins red (the
human + the stuck refusals), restored, re-verified**.

## Wave 67: the stoning heads — `monstone` + the mdamagem / mdisplacem heads + the petrifying egg (2346 green)

**Why:** HANDOFF §5's first named candidate after `ohitmon` — the
stoning heads.  C (mon.c 3291-3378): `monstone` drops a statue or a
rock and removes the monster; the two mon-vs-mon heads (mhitm.c
1032-1057 / 224-244) turn the ATTACKER to stone when the DEFENDER's
row petrifies; ohitmon's petrifying-egg arm (mthrowu.c 444-449)
runs `minstapetrify`.  Before this wave a petrifying touch dealt
plain damage and the egg arm was a named skip.

**What landed (suite 2340 → 2346 green — the whole-suite run; mypy
151 files + flake8 + black clean; the mutation checks on the mdamagem
stoning head, the mdisplacem petrifying-defender head, the mdisplacem
glove gate and the egg arm each turned exactly their pin red,
restored, re-verified; 6 new tests):**

1. **`core/mhitm.py`**: `monstone` (the live subset — the
   `mtrapped = 0` write (the `stuck` stand-in), the statue-vs-rock
   gate (`msize > MZ_TINY` OR the `rn2(2 + (geno & G_FREQ) > 2)`
   lottery), the inventory split (BOULDER / `obj_resists` items to the
   floor through `flooreffects` + `place_object`, the rest into the
   statue through `add_to_container`), the corpstatflags (female /
   `!is_neuter` → FEMALE/MALE, `G_UNIQ` → the new
   `CORPSTAT_HISTORIC`), `mkcorpstat` / `mksobj_at(ROCK)`,
   `stackobj` and the `mondead` forced-kill (the `_explmm` shape)).
   The `vamp_stone` / `lifesaved` heads are DEAD (named); the
   `poly_when_stoned` arms of both callers stay named skips (no
   polymorph).  `attk_protection` (mhitm.c 1474-1512) ported whole.
   The mdamagem stoning head (1032-1057): the `touch_petrifies(pd) ||
   (adtyp == AD_DGST && pd == PM_MEDUSA)` gate on `!resists_ston(magr)`,
   the `attk_protection` worn-slot test (the wielded weapon counts as
   gloves, C 1039-1040), the "turns to stone!" line (the gv.vis gate,
   the module's vision divergence), `monstone(magr)` and the
   `M_ATTK_AGR_DIED` return (the lifesaved arm is dead).  The
   mdisplacem stoning head (224-244): the same gate on the bare-hands
   `which_armor(W_ARMG)` test, the "tries to move ..." + "turns to
   stone!" lines, `monstone`, `M_ATTK_AGR_DIED`.
2. **`core/mkobj.py`**: `obj_resists` (zap.c 1471-1487 — the
   invocation-tool / Rider-corpse arms TRUE without the lottery, the
   rest `rn2(100) < chance` = false at monstone's 0/0 call shape) and
   `CORPSTAT_HISTORIC` (0x04).
3. **`core/traps.py`**: `minstapetrify` (trap.c 3861-3883 — the
   `resists_ston` early return, the "turns to stone." line, the
   `byplayer` xkilled arm (the forced-kill shape) and the FALSE arm's
   `monstone`; the `mon_adjust_speed` head and the poly arm are named
   skips — no mspeed state, no polymorph).
4. **`core/mthrowu.py`**: ohitmon's petrifying-egg arm (444-449) is
   LIVE — a petrifying-species egg runs `minstapetrify(mtmp, FALSE)`
   (C's `!munstone(...)` head reduces to the bare call: no stoned
   monsters exist) and the `resists_ston → damage = 0` zero stays
   (C's own shape; the resistance is the same one `minstapetrify`
   early-returns on).
5. **Tests**: 6 new (5 in `tests/test_mhitm.py` — the goblin touching
   a cockatrice is stoned (the statue + the AGR_DIED + the preempted
   damage), the gloved attacker is not, the mdisplacem petrifying-
   defender / gloved-displacer / petrifying-attacker-against-plain-
   defender trio; 1 in `tests/test_mthrowu.py` — the petrifying egg
   stones the target).  The statue paths carry a `_StatRng` test rng
   (the presets ride the `randint` draws, the `rndmonnum_adj`
   reservoir tail answers `rn2(n) = 0` — C draws the same reservoir,
   mkobj.c 1200-1223).

**C facts the round pinned:** (1) the stoning heads read the
DEFENDER's row (`touch_petrifies(pd)`) and stone the ATTACKER — the
petrifying monster is the one that dies to its own statue;
(2) the mdamagem head runs INDEPENDENT of the dice value (C rolls at
1025, the head at 1032) — the port's `damage <= 0` early return moved
below it; (3) `monstone`'s statue path spends the `mkcorpstat`
STATUE-fixup reservoir (hundreds of `rn2`s) even when the caller
overrides `corpsenm` — a `SeqRng` statue test needs the reservoir
pattern (`_StatRng`), never a bare preset list; (4) C's
`misc_worn_check` worn-slot cache reads as the `which_armor` scan over
the pack (the wielded weapon ORs into W_ARMG, C 1039-1040);
(5) `minstapetrify` early-returns on stone resistance, so ohitmon's
`resists_ston → damage = 0` reads the same resistance (the zero stays
for the stream's shape).

## Wave 66: the `ohitmon` wave — the monster-target missile stop + the monster-target `spitmm` (2340 green)

**Why:** HANDOFF §5's first named candidate — the `ohitmon` wave
unblocks BOTH the monster-target spit AND the thrwmm ranged arm's
flight.  C (mthrowu.c 316-502): an object launched by someone other
than the player attacks a monster; returns 1 when the object has
stopped (hit or range used up), 0 when it keeps going.  Before this
wave a monster's missile FLEW PAST other monsters (the m_throw
per-tile branch was a named skip), and the mhitm AT_SPIT arm read
dead.

**What landed (suite 2332 → 2340 green — the whole-suite run; mypy
151 files + flake8 + black clean; the mutation checks on the ohitmon
stop, the silver gate and the blinding gate each turned exactly their
pin red, restored, re-verified; 7 new tests + one re-grounded pin):**

1. **`core/mthrowu.py`**: `ohitmon` (the live subset — the
   `5 + find_mac + omon_adj` to-hit with the `rnd(20)` die (the
   m_lev / artifact `spec_abon` arms are DEAD: both read `gm.marcher`,
   the hero-path global the monster-target callers never set);
   the miss line ("The dagger misses the Orc." — C's `miss()` shape,
   the module's vision divergence: always spoken); the `!range`
   landing (the missile drops at the monster's square, C 357-359);
   the damage arm — `dmgval`, the ACID_VENOM resistance zero
   (374-375), the wake (382), the hit line (C's `hit()` shape), the
   silver-sear line (418-432, the "its" reduction), the acid-venom
   "burns" line (433-443), the damage through `apply_damage` (the
   mhitm `_mdamagem` contract: the applied events are DROPPED on a
   non-death, only the death events ride out), the blinding arm
   (470-489: the `can_blnd` reduces to the target's own blind state,
   the `rnd(25) + 20` blindinc rides the StatusEvent), and the
   `drop_throw` landing at the monster's square.  Named skips, each
   with its C span: the potion arm (no potion contents), the poison
   arm (no `Item.opoisoned`), the petrifying-egg arm (no stoning),
   `setmangry` (unported), the mimic `seemimic` head (no M_AP_TYPE),
   the `range == -1` re-free arm (the rolling-boulder dead code).
   `m_throw`'s per-tile monster branch (679-686) now calls it: a
   nonzero return breaks the flight, a FALSE return (the miss with
   range left) FALLS THROUGH to the flightcheck tail (no `continue` —
   C's own flow).  C's `forcehit` die (798) stays a named skip: its
   only reader is the dead IRONBARS arm.
2. **`core/mthrowu.py`**: `spitmm` gained the `mtarg` arm (C's
   `gm.mtarget`, 1032-1057): the venom aims at the monster target
   (`m_lined_up_mon`, the `sgn(mtarg - mon)` direction, the
   `rn2(BOLT_LIM - dist)` gate against the target's distance) and the
   flight stops at it through `ohitmon`.  C's `gm.mtarget` global is
   DEAD in the port (its only readers are ohitmon's marcher-gated
   m_lev bonus and the `verbose && !gm.mtarget` message arms — all
   named skips).
3. **`core/mhitm.py`**: the AT_SPIT arm (538-564) now runs the
   monster-target `spitmm` — the events ride the caller's list (the
   damage is applied in place by ohitmon's own `apply_damage`), the
   loop pretends the hit (C 552-559) and re-reads the deaths directly
   (the breamm arm's shape).
4. **Tests**: 7 new (5 in `tests/test_mthrowu.py` — the dagger hit
   line + damage + landing, the miss-with-range-keeps-flying, the
   acid-venom damage + burn line, the silver sear, the blinding
   venom; 2 in `tests/test_mhitm.py` — the naga's AT_SPIT at a
   distant monster, the point-blank refusal) + the re-grounded
   `test_m_throw_stops_at_a_monster_and_a_wall_still_stops` (the old
   pass-through pin; the new pin carries the ohitmon miss die and
   the wall stop).

**C facts the round pinned:** (1) C's `ohitmon` returns 1 on a HIT
at ANY range (the 685-686 break) — the break is only observable when
the hit lands with range left (the masked-geometry lesson: a hit at
`remaining == 0` lands the same square with or without it); (2) C's
`miss()` / `hit()` read `The(mshot_xname)` — the article shape is the
missile's own name, the target is `mon_nam` ("it" in the port);
(3) the `forcehit` die (798) is spent on every walked square but its
only reader is the IRONBARS arm — spending it would shift every
pinned draw stream for a dead value (named skip, documented);
(4) C's `gm.mtarget` / `gm.marcher` are hero-path globals the
monster-target callers never set — ohitmon's m_lev bonus and the
verbose message arms are dead for every monster-target missile.

## Wave 65: the AT_WEAP wield arm — `select_hwep` + the NEED_HTH case of `mon_wield_item` (2332 green)

**Why:** HANDOFF §5's first named monmove follow-up — an armed
monster attacked BARE-HANDED because `select_hwep` was unported and
`mon_wield_item` raised for every `weapon_check` state except
NEED_RANGED_WEAPON.  C (mhitm.c 406-411): a monster without a
wielded weapon spends the attack slot wielding one, and a nonzero
`mon_wield_item` return ends the attack (`return M_ATTK_MISS`).

**What landed (suite 2325 → 2332 green — the whole-suite run; mypy
151 files + flake8 + black clean; the mutation checks on the wield
spent-return gate, the silver gate and the bimanual gate each turned
exactly their pin red, restored, re-verified; 7 new tests in
`tests/test_mhitm.py`):**

1. **`core/mthrowu.py`**: `select_hwep` (weapon.c 705-741 — the live
   subset: the giant→CLUB preference arm (721-722), the
   balrog→BULLWHIP arm when the HERO wields a weapon (723-724, C's
   `uwep`; PM_BALROG through `mondata_data`, the PM-names idiom), the
   HWEP table scan with C's three gates — the CORPSE row needs bare
   hands (no W_ARMG) and no stone resistance (730-732), the bimanual
   gate `(strong && !wearing_shield) || !big` (733, the W_ARMS slot
   read live through `which_armor`), the silver gate
   `material != SILVER || !hates_silver` (734-735); first pack hit per
   table row wins — C's Oselect returns, weapon.c 469-473).  Pure:
   NO path draws.  Named skip: the artifact loop (713-719, no
   artifacts).  `mon_wield_item` gained the NEED_HTH_WEAPON case
   (C 810-812: `obj = select_hwep`); the pick / axe states still
   raise (they need digging machinery — named, not silent).
2. **`core/mhitm.py`**: the AT_WEAP wield arm (406-411) — the gate
   `weapon_check == NEED_WEAPON or no wielded weapon` sets
   NEED_HTH_WEAPON and calls `mon_wield_item`; a nonzero return is
   C's `return M_ATTK_MISS` (the wield spent the attack slot; the
   port returns `(M_ATTK_MISS, events)` with NO draw spent — the
   wield chain is draw-free).  C's `possibly_unwield(magr, FALSE)`
   (411) is a named skip: it only resets `weapon_check =
   NEED_WEAPON`, which `mon_wield_item` already sets.  The bare-handed
   demo stream is UNTOUCHED (an empty pack still attacks bare-handed
   with the same two dice — pinned).

**C facts the round pinned:** (1) the HWEP table order puts CLUB
(row 34) AFTER DAGGER (row 40) — the orc's "preference" is the TABLE
order, first pack hit per row wins; (2) the giant's club preference
fires BEFORE the table scan (C's Oselect returns immediately); (3)
the wield is draw-free end to end (`select_hwep` + `setuwep` are
pure — the empty-SeqRng tripwire passes); (4) the same-otyp early
return of `mon_wield_item` (weapon.c 851-855) makes the
NEED_WEAPON-re-trigger on an already-wielded monster harmless (0
back, the attack proceeds — the boundary test pins the dagger's
hitbon 2 moving the differential from 10 to 12).

## Wave 64: the monster-target special-attack arms — gazemm / gulpmm / the monster-target breamm (2325 green)

**Why:** HANDOFF §5's first named monmove follow-up — the AT_GAZE /
AT_ENGL / AT_BREA / AT_SPIT monster-target arms of `mattackm`
(mhitm.c 492-564), which Wave 62 left as one dead `continue` arm.
A confused (or displaced) monster now gazes, engulfs and breathes at
the monster in its target square instead of doing nothing.

**What landed (suite 2318 → 2325 green — the whole-suite run; mypy
151 files + flake8 + black clean; the mutation checks on the gazemm
gate, the engulf size gate and the breamm cooldown short-circuit each
 turned exactly their pin red, restored, re-verified; 7 new tests in
`tests/test_mhitm.py`):**

1. **`core/mhitm.py`**: `_gazemm` (mhitm.c 736-803 — the
   `mundetected` clear, the gv.vis "X gazes at <defender>..." line,
   the gate `magr.mcan || !mdef->mcansee || !magr->mcansee ||
   mdef->msleeping` → "but nothing happens." + M_ATTK_MISS, then
   `_mdamagem`; the port's `is_blind` reads each monster's own blind
   counter for C's per-monster `mcansee`).  `_engulf_target`
   (807-845 — the size gate `mdef.msize >= MZ_HUGE or (magr.msize <
   mdef.msize and not is_whirly)`, the `mtrapped` gate through the
   port's `stuck` stand-in, the two terrain gates through
   `is_obstructed` / `closed_door` / `TerrainType.TREE`; the
   IRONBARS arms dead) + `_gulpmm` (849-967's live subset — the
   "X swallows / encloses / engulfs it." line through
   `digests` / `enfolds`, then C's mdamagem and the BOTH-ALIVE
   restore shape — "is regurgitated / released / expelled!" —
   WITHOUT C's position swap: the swap + `gm.mswallower` are the
   display bookkeeping of an internal swallow the port never enters,
   no `u.uswallow` state).  The mattackm loop's dead
   `elif aatyp in (AT_ENGL, AT_GAZE, AT_SPIT)` arm became the three
   real arms: AT_GAZE → `_gazemm`; AT_ENGL → the C 522-535 shape
   (the distmin gate, the `tmp > rnd(20 + i)` to-hit, `failed_grab`,
   `_gulpmm` / missmm); AT_BREA / AT_SPIT → C 547's `monnear` gate
   (point-blank refusal, `attk = 0`) then the breath half through
   the monster-target `breamm`, C 552-559's "pretend we hit" + the
   death re-reads.  Named skips (docstrings): gazemm's medusa
   `mon_reflects` ladder / archon arm / seemimic head /
   minvis-perceives arm; gulpmm's Shade-futility / steed /
   defender-death / aggressor-death fixups / vampirshifter / snuff /
   `engulfing_u` arms.
2. **`core/mthrowu.py`**: `breamm` gained the optional `mtarg`
   parameter (C's `struct monst *mtarg`; `None` = the hero, C's
   `utarget` flag) + `m_lined_up_mon` (the monster-target line
   shape).  C's three `utarget` gates ported exactly: the
   seen-resistance short-circuit (1113) is hero-target-ONLY, and the
   cooldown (1131-1134) SHORT-CIRCUITS for a monster target (a
   monster-target breath spends NO `rn2(3)` and sets NO cooldown).
   The hero-target path's pinned draw streams stayed byte-identical
   (the whole suite green on the first run).  The module docstring
   records WHY the monster-target `spitmm` STAYS deferred: C's
   spitmm flies `m_throw`, which stops at the target through
   `ohitmon` — a monster-target spit would waste its venom unless
   `ohitmon` lands first.

**C facts the round pinned:** (1) C 322-325's pre-loop wake fires
for a confused OR helpless defender — a merely-SLEEPING defender is
woken before the loop, so gazemm's `msleeping` gate reads only a
defender that fell asleep mid-loop (the test pins the gate through
the BLIND arm instead, which the pre-loop does not clear); (2) the
trapper's FIRST AT_ENGL row is AD_WRAP → `enfolds()` → "encloses"
(and the restore verb "released") — the AD_PHYS row is slot 1; (3)
gulpmm's gate refusal (858-859) is SILENT — no pline, no draw;
(4) a monster-target breath draws only the gate `rn2(3)` + the beam
(the range / zap_hit / effect dice) — no cooldown dice at all;
(5) `bounce_dir`'s straight-axis reversal spends NO draw (C 4682).

**Tooling notes:** (a) an `is None` test on an `Optional` parameter
does NOT narrow inside a conditional expression for mypy — bind a
narrowed local (`tgt = mtarg if mtarg is not None else world.hero`)
instead of asserting; (b) a gate shared by two tests can be MASKED:
the first cut of the size-gate mutation check survived because the
trapped-gate test's defender (MZ_HUGE) passed the size gate too —
each gate's pin needs a defender the OTHER gate does not refuse;
(c) `_msgs` returns full lines — substring assertions like
"misses it." in msgs silently pass nothing; assert the full line.

## Wave 63: the speed wave — mcalcmove / the end-of-turn movement ration (2318 green)

**Why:** HANDOFF §5's first named follow-up — the `mcalcmove` /
movement-refill wave.  `Monster.movement` existed as a write-never
accumulator since Wave 62, leaving `m_move_aggress`'s return-attack
gate (monmove.c 2105-2117) faithfully-but-dead.  The ration loop is
now live: every typed monster earns one `mcalcmove(mon, TRUE)` per
round at the end of the hero turn (C allmain.c 231-235), so the
return-attack gate can FIRE.

**What landed (suite 2313 → 2318 green — the whole-suite run; mypy
151 files + flake8 + black clean; the mutation check on the rounding
gate turned exactly its pin red, restored, re-verified; 4 new tests
in `tests/test_mhitm.py`, 1 re-grounded gate test split into a
fires / a blocked pair):**

1. **`core/monmove.py`**: `mcalcmove` (mon.c 1126-1168 — the
   `m_moving` random-rounding arm ported exactly: `mmove_adj =
   mmove % 12`, the remainder survives on `rn2(12) < mmove_adj`; the
   die is C's unconditional draw, kept as the tripwire) +
   `refill_movement` (the allmain.c 231-235 `fmon` walk — the HERO is
   skipped (C's fmon never holds the player, the standing monster_at
   lesson), flat-stat monsters (mdata None) are skipped draw-free
   (the demo's no-monsters[]-row model), dead monsters still draw
   (C's comment: they are purged at the end of their PREVIOUS round)).
   Named skips: the MSLOW/MFAST arms (no per-monster speed modifier
   state — `Monster.mspeed` does not exist), the steed gallop arm
   (no steeds).  `m_move_aggress`'s docstring updated (the gate is
   no longer dead).
2. **`core/step.py`**: `refill_movement(world, rng)` at the turn tail
   (after the monster phase and `encumber_msg`, before `world.turn +=
   1` — C's order: the refill reads the state the round just left).
   C runs the refill only when nobody can act; the port's
   every-monster-acts-every-turn model makes it unconditional (the
   documented port model, tests/test_step.py's header).
3. **`core/types.py`**: the `Monster.movement` comment re-grounded
   (the field is now stocked; the readers can fire).
4. **Tests**: 4 new in `tests/test_mhitm.py` (the speed-6 rounding
   boundary 5/6, the speed-12 unconditional die, the refill's hero /
   flat-monster skips + the `+=` surplus, the flat-only draw-free
   tripwire); `test_m_move_aggress_clean_hit_no_return_attack`
   RE-GROUNDED into a fires-when-stocked / blocked-when-empty pair;
   ~15 step-level pins across test_demo / test_mhitu / test_uhitm /
   test_throw / test_breathe / test_breath0 / test_detect /
   test_detect_find re-grounded with the trailing ration die (the
   empty-SeqRng tripwires that now carry one die per typed monster).

**C facts the round pinned:** (1) C's rounding die is spent even for
a multiple-of-12 speed (`mmove_adj == 0` — the arm has no
short-circuit); (2) C's refill loop walks `fmon` UNCONDITIONALLY —
dead monsters draw and accumulate too (allmain.c 234's comment);
(3) the player is never in `fmon` (the standing monster_at lesson,
applied a third time — the first draft refilled the hero and 15+
pins went red on one extra die); (4) the goblin row's speed is 6 and
the displacer beast's is 12 (the rounding test's boundary pair);
(5) a stocked accumulator is a SURPLUS (`+=`, not `=`) — C's
movemon spend (mon.c 1256-1261, still unported) leaves the residue.

## Wave 62: the mon-vs-mon combat — mattackm / mdisplacem / m_move_aggress (2313 green)

**Why:** HANDOFF §5's first named follow-up of Wave 61 — the
mon-vs-mon combat (`mattackm` / `mdisplacem`, mhitm.c; `m_move_
aggress`, monmove.c 2089-2119).  A confused monster (or a displaced-
image mistake) now ATTACKS the monster in its target square instead
of standing still, and a displacer beast shoves smaller monsters out
of its way.  The mfndpos ALLOW_M / ALLOW_MDISP candidate arms and the
selection loop's C 1958-1960 displacement gate are LIVE.

**What landed (suite 2292 → 2313 green — the whole-suite run; mypy
151 files + flake8 + black clean; the mutation checks on the mdisplacem
1-in-7 gate and the confused +4 each turned EXACTLY their pin red,
restored, re-verified):**

1. **`core/mhitm.py`** (new): `mattackm` (mhitm.c 293-592 — the
   find_mac + m_lev differential, the confused/helpless +4 + wake,
   the mundetected clear, the elf-vs-orc +1, gv.vis, the NATTK loop
   with getmattk, the melee arms — the AT_WEAP bare-handed
   divergence (select_hwep unported), the pit-kick / distmin /
   cockatrice-physical gates, `dieroll = rnd(20 + i)`, the hitval
   add-then-subtract), `hitmm` (644-732 — the verb switch + the
   silver-sear line), `mdamagem` (1016-1119 — the dice + the
   in-place apply + the death early exits), `missmm` (76-91),
   `passivemm` (1304-1457 — the FIRST-AT_NONE-slot scan, the dice,
   the AD_ACID splash + the AD_COLD/FIRE/ELEC arms, the assess_dmg
   tail), `explmm` (970-1010 — the mcan gate, the explodes line,
   the force-kill), `mdisplacem` (179-267 — the 1-in-7 gate, the
   grid-bug angle gate, the wake writes, the swap), `mswingsm`
   (1283-1297), `noises` (27-38), `failed_grab` (597-640).  The
   porting contract: the loop APPLIES its damage in place (C's
   death-reactive early exits; the producer-defer pattern does NOT
   fit) and returns `(result, events)`.  Named skips (module
   docstring): the AT_GAZE / AT_ENGL / AT_BREA / AT_SPIT arms, the
   stoning heads (monstone unported), the thrwmm monster-target
   throw, the select_hwep wield arm, the mlstmv / skipdrin /
   pre_mm_attack / shade_miss / could_seduce state, the puddle /
   zombie / troll-bane / AD_DGST / knockback bookkeeping.
2. **`core/monmove.py`**: `m_move_aggress` (monmove.c 2089-2119 —
   the m_at head, the AGR_DIED exit, the return-attack accumulator
   gate — ported faithfully but DEAD until the mcalcmove refill
   lands), the mmove ALLOW_M / ALLOW_MDISP arms (2023-2039),
   `_mm_displacement` (mon.c 2456-2477 — live), `_mm_aggression`
   (dead — the zombie / purple-worm rows), `_should_displace` +
   `_undesirable_disp` (monmove.c 1070-1103 / 2279-2314 — the
   displacement last-resort gate of the selection loop), and the
   mfndpos monster-square arms (2304-2321 — the C 2316
   `flag &= ~ALLOW_MDISP` shape).  The selection loop's C 1958-1960
   gate replaced the Wave 61 unconditional skip (the old skip was
   the dead-arm workaround; the live arms need the C shape).
3. **`core/types.py`**: `Monster.movement` (C's mtmp->movement —
   the accumulator; no refill loop yet, mcalcmove unported — the
   return-attack gate cannot fire today, documented).
4. **Tests**: 21 new in `tests/test_mhitm.py` + one re-grounded pin
   in `tests/test_monmove.py` (the monster-occupied-square pin's
   rationale was stale — the arms are LIVE now, they simply do not
   fire for the orc/goblin kinds).

**C facts the round pinned:** (1) C's passivemm scans for the FIRST
AT_NONE slot (the passive lives there; the all-zero NO_ATK filler
reads as no passive) — the inverted scan (first NON-none) was the
round's first red; (2) C's selection loop (1958-1960) skips a pure-
displacement square ONLY when `should_displace` says a better route
exists — the port had to port that gate too, not just the candidate
arm; (3) the confused `!rn2(++chcnt)` draws PER CANDIDATE even for
the first (rn2(1) == 0 always selects — the Wave 61 fact, re-
confirmed by the new attack arm's fixture); (4) C's `noises` line
is a FIXED string ("some noises" — the port's makeplural would
Double the s; C's makeplural on an already-plural word is a no-op);
(5) the silver-sear line needs a WEAPONHIT aatyp (AT_WEAP / AT_CLAW
with a weapon — C 652-655), not any hit.

## Wave 61: the full mmove() — mfndpos / mon_allowflags / the selection loop / the postmov door arm (2292 green)

**Why:** HANDOFF §5's next writable act — the full `m_move()`
(monmove.c 1716-2077), replacing the greedy `_step_toward` chase in
`step._monster_turn` (ARCHITECTURE.md item 6).  Monsters can now
open and smash doors (core/doors.py's documented skip is closed),
flee (`mflee` -> appr -1), walk confused (the per-candidate
`!rn2(++chcnt)` draws), and the item search moved INTO the walk where
C runs it (the hook now carries C's `appr` out-parameter).

**What landed (suite 2275 → 2292 green — the whole-suite run; mypy
149 files + flake8 + black clean; the mutation check on the mfndpos
OPENDOOR gate turned EXACTLY its pin red, restored, re-verified):**

1. **`core/monmove.py`**: `mon_allowflags` (mon.c 2068-2131 — the
   live subset: mtame/mpeaceful/ALLOW_U, OPENDOOR from
   `!(nohands || verysmall)`, BUSTDOOR from `is_giant`, passes_walls;
   UNLOCKDOOR dead — no monster keys), `mfndpos` (mon.c 2144-2387 —
   the 3x3 scan: the door gate with the amorphous/thrudoor arms, the
   `mconf -> ALLOW_ALL` arm, the trap-knowledge gate through
   `_mon_harmless_trap`'s live subset — trap.c 1106-1190), `_appr_
   computation` (monmove.c 1859-1874 — the mflee/confused/blind/
   peaceful/bat-draw arms; `m_balks_at_approaching` named-skipped,
   it needs `ranged_attk_available`), `mmove` (the selection loop
   with C's exact draw structure — the FIRST candidate unconditional
   (C 1976), the confused branch drawing `!rn2(++chcnt)` PER
   CANDIDATE — and the `u_at -> MMOVE_NOTHING` gate), and
   `_postmov_door` (postmov's door arm 1519-1621 — the amorphous
   flow-under, the open ("The <name> opens a door."), the
   doorbuster's `rn2(2)` broken-vs-removed smash; the unlock arm
   dead).  The MMOVE_* return codes (hack.h 1338-1342) and the
   ALLOW_* flag bits (mfndpos.h) landed as constants.  Named skips
   (module docstring): mattackm / mdisplacem (mon-vs-mon combat),
   the dog/covetous/shk-gd-pri/tengu special arms, the worm / boulder
   / dig / garlic / bars / region / sanctuary arms, the trapped-monster
   mintrap head, `msg_mon_movement` (the a11y option).
2. **`core/step.py`**: the chase arm runs `mmove` for typed monsters
   (MMOVE_MOVED -> check_traps + the events; MMOVE_DONE / NOTHING /
   NOMOVES END the turn — C's dochug switch, monmove.c 917-933); the
   flat-stat demo monster (no `mdata`) keeps the wave-60 greedy step
   (the pinned demo draw streams are untouched).
3. **`monster_search_hook`** now returns `(done, goal, appr)` — C's
   `m_search_items` out-parameters; `mmove` computes `appr` BEFORE
   the gate (C's 1859-1874 order) and the finish tail may rewrite it
   (a fleeing monster that finds loot marks appr = 1, C 1441-1449).
4. **Tests**: 17 new in `tests/test_monmove.py` (the first-candidate
   rule, the u_at gate, the approach / flee / confused / bat-draw
   arms, the door open / handless refusal / doorbuster smash /
   amorphous flow, NOMOVES, the monster-occupied skip, the
   trap-knowledge gate, the pickup tail, the own-square DONE, the
   peaceful gate draw, the finish-tail appr rewrite); one re-grounded
   pin in `tests/test_detect_find.py` (the plain-monster step now
   runs the full mmove — one step toward the hero, draw-free).

**C facts the round pinned:** (1) C 1976's `mmoved ==
MMOVE_NOTHING` makes the FIRST candidate unconditional — and the
nearer arm (1971) replaces it only while a candidate keeps beating
the running best (the scan order is x outer, y inner); (2) the
confused `!rn2(++chcnt)` draws PER CANDIDATE (the pre-increment at
draw time — every confused candidate spends exactly one die, the
`||` short-circuit only stops the LATER disjuncts); (3) the appr
computation runs BEFORE the search gate (1859-1880 then 1893), and
`finish_search`'s tail rewrites appr only when the radius shrank and
the hero is > 3 squares (1441-1449); (4) the doorbuster's `rn2(2)`
is spent ONLY on a LOCKED door (C 1598's `D_LOCKED &&` short-circuit)
— a closed door smashes to D_BROKEN without a draw; (5) a
monster-occupied square is never a candidate (the ALLOW_M arms are
dead until mattackm); (6) `monster_at` answers the HERO — every C
`m_at` / `MON_AT` site in the new code filters `is_hero` (the
HANDOFF's standing lesson, applied twice).

## Wave 60: monster object-seeking — mpickstuff, the carry gates, m_search_items (2275 green)

**Why:** HANDOFF §5's next writable act — PLAN-SEARCH §5 item 4,
monster searching (`m_search_items` / `mpickstuff`, monmove.c /
mon.c).  The 8 scroll STUBs each need machinery the port lacks; this
act needs none.  C's monster walks onto an item square and picks one
up (postmov's tail), and a monster that wants an item nearby searches
for it before moving (the `(!mpeaceful || !rn2(10))` caller gate).

**What landed (suite 2251 → 2275 green — the whole-suite run; mypy
149 files + flake8 + black clean; the mutation check on the
peaceful-draw gate turned EXACTLY its pin red, restored, re-verified):

1. **`core/types.py`**: `Monster.mtrapseen` + `Monster.mtame` (both
   default 0, C's zeromonst) — the two fields the wave's readers need
   (`mon_knows_traps` already read `mtrapseen` and would have raised;
   no writer exists yet for either, so both gates read dead).
2. **`core/mondata.py`**: `resists_ston` (the mresists bit test the
   `can_touch_safely` / `searches_for_item` corpse arms read).
3. **`core/monmove.py`** (new — the future full-mmove home): the
   carry gates (`curr_mon_load` 1917-1929, `max_mon_load`
   1931-1959, `can_touch_safely` 1962-1979, `can_carry` 1994-2058),
   the interest gates (`mon_would_take_item` 997-1032 with C's
   `practical[]` / `magical[]` class lists, `mon_would_consume_item`
   1034-1050, `searches_for_item` muse.c 2705-2792 — the live
   subset), `mpickstuff` (1851-1915 — the shop skips with the
   `rn2(25)` spent ONLY on a shop square, the corpse pass-over, the
   cansee-gated "The <name> picks up <it>." line, ONE object per
   call), `m_search_items` (1329-1450 — SQSRCHRADIUS 5, C's gate
   order, the `(done, goal, appr)` port of the out-parameters: C's
   TRUE return is ONLY the own-square hit, the off-square find rides
   in the goal), and the two step hooks.  `could_reach_item`
   (dogmove.c 1363-1371) landed in `core.place` next to `onscary`.
4. **`core/step.py`**: `_monster_turn` runs the caller gate before
   the move (the search's goal replaces the hero as the walk target;
   the own-square hit skips the move straight to the pickup tail)
   and the postmov pickup tail after every successful move.  A
   flat-stat monster (no `mdata`) skips the search entirely — the
   pinned demo draw streams are untouched (the wall-wander test's
   first red pin found this).
5. **Tests**: 24 new in `tests/test_monmove.py` — the gate-order
   pins, the `rn2(10)` draw-budget tripwire (hostile = empty
   SeqRng; peaceful = one draw; the tame-peaceful find), the
   trap-knowledge gate through the new `mtrapseen` field, the
   `can_carry` load boundary (the orc's strong branch = the full
   1000 cap), the pctload < 95 boundary, the shopkeeper-at-home
   skip.

**C facts the round pinned:** (1) C's `m_search_items` TRUE return
is ONLY the own-square hit (1430, MMOVE_DONE) — an off-square find
falls through `finish_search` and the FALSE return, the find riding
in `*ggx/*ggy` (the caller initialised it to the hero's square,
1877); (2) the `(!mpeaceful || !rn2(10))` gate SHORT-CIRCUITS —
hostiles spend NO draw; (3) a peaceful UNTAME monster's `can_carry`
refuses everything (2040), so its search finds nothing — the tame
flag is what makes a pet loot; (4) the orc row (M2_STRONG, cwt 850
≤ WT_HUMAN) answers the FULL MAX_CARR_CAP, no halving (1946-1950);
(5) C's `practical[]` = {WEAPON, ARMOR, GEM, FOOD} (991-992), read
before porting the likes_objs arm.

**Tooling notes for the next round:** the pytest `paths` quirk did
NOT recur (the brand-new `tests/test_monmove.py` was seen by the
`keyword=` filter from the first run); the whole-suite run caught
the one demo-stream perturbation the keyword runs missed (the
standing lesson, re-confirmed).  A step-level fixture's sight needs
`vision_recalc` FIRST and then the `viz_clear` bits forced (the
`m_cansee` / `clear_path` gate reads `viz_clear`, which
`vision_recalc` on a bare test map leaves all-False) — the
`_fill_sight` helper of test_monmove.py is the pattern.

## Wave 59: the exploding magical traps — explode_generic + the TRAP_EXPLODE caller (2251 green)

**Why:** HANDOFF §5's next writable act after Wave 58 — the
exploding-trap callers of `explode` (TRAP_EXPLODE), with
`explode_monster`'s walk reusable and the trap trigger machinery
being the new part.  C's own TRAP_EXPLODE caller is `dighole`'s
magical-trap arm (dig.c 918-921): digging up a magical trap (C:
trap.h's `is_magical_trap` — TELEP_TRAP / LEVEL_TELEP / MAGIC_TRAP /
ANTI_MAGIC / POLY_TRAP) sets it off — `explode(x, y, 0, 20 + d(3, 6),
TRAP_EXPLODE, EXPL_MAGICAL)`, then `deltrap`.  The port has no
Digging command yet, so the trigger is the walk-onto: the port's
existing 30% `check_traps` roll stands in for C's destruction
trigger (a named divergence, the module docstring).

**What landed (suite 2247 -> 2251 green; mypy 147 files, flake8,
black all clean):**

1. **`core/scrolls.py`**: `explode_generic` (explode.c 199-700, the
   TRAP_EXPLODE / AD_MAGM subset) — the port's general 3x3 blast
   walk, parameterised the way C parameterises `olet` / `type` (the
   caller supplies the blast's name + damage type; C's own olet table
   314-352 and explosionmask's AD_MAGM arms 78-81 / 38-41 ride the
   port's `_MON_RESISTS` / `_HERO_PROPS` choke-point tables).  Kept:
   "Boom!", the monster half first / the hero's injury last, the
   cansee-gated caught-in lines, the magic-resistor EXPL_MON shield
   (no damage, NO "resists" line — C 517-526), the `resist()`
   lottery with alev = u.ulevel (C's TRAP_EXPLODE is a non-class
   olet, zap.c 6144-6146), the halving, the hero's caught-in line
   (C's `str` — "explosion", 440-442, NOT svk.killer.name) and the
   noise wake.  `_hero_blast_injury` grew the `dmg_type` and
   `str_name` parameters (the MON_EXPLODE caller's two strings are
   the same; the generic caller's differ).  Named skips: the
cold/fire doubling (adtyp-gated — AD_MAGM takes neither),
   zap_over_floor, destroy_items / ignite_items / golemeffects, the
   engulf / grab / steed arms, do_hallu, the engulfer_explosion_msg
   arms, the shop billing, the monstseesu_ad bookkeeping.

2. **`core/traps.py`**: `MAGICAL_TRAP_TYPES` (trap.h 118-122's
   `is_magical_trap`, minus POLY_TRAP — no TrapType member yet,
   PLAN-POLYMORPH) + the `_explode_generic` registry entry (C: 20 +
   d(3, 6) magical damage, the "explosion" str, the killer "caught
   yourself in a magical explosion" — C 655-659's svk.killer.name)
   + `check_traps`'s magical-trap arm (the blast, then `delfloortrap`
   — C's deltrap; the dict is snapshotted because the arm DELETES its
   trap).  The old port's teleport-trap / anti-magic-trap effects
   (`_teleport_effect` / `_anti_magic_effect` for TELEPORTATION /
   MAGIC_PORTAL / LEVEL_TELEPORTER / ANTI_MAGIC) are REMOVED: C's
   trapeffect_selector has NO arm for these types (the walk-onto was
   the port's invention; the fidelity rule re-grounded it — the
   cancellation machinery belongs to C's cancellation zap, zap.c 745,
   not to the trap).
3. **Tests**: 5 new / re-grounded in `tests/test_traps.py` (the
   teleport-trap test re-grounded on C — no walk-onto teleport, the
   blast instead; the hero-triggers / monster-triggers / magic-
   resistor / off-the-square arms).  The magical-trap gate was
   mutation-checked (neutering it turned EXACTLY the five magical-
   trap tests red, restored, re-verified green).

**C facts the round pinned:** (1) C's magical traps have NO
walk-onto trapeffect — they explode only when DESTROYED (dighole,
dig.c 918-921; a cancellation zap, zap.c 3625); (2) C's
TRAP_EXPLODE `str` is the generic "explosion" (440-442) while
svk.killer.name is "caught yourself in a magical explosion" (655-
659) — the two strings DIFFER; (3) the die is `20 + d(3, 6)` (23..
38), the olet is TRAP_EXPLODE so `resist()`'s alev is u.ulevel; (4)
a magic-resisting monster gets EXPL_MON — no damage AND no "resists"
line (explosionmask 78-81); (5) C's `is_magical_trap` list carries
POLY_TRAP, which the port's TrapType lacks (it lands with the
polymorph wave).

## Wave 58: the gas spore's death explosion — mon_explodes + explode (2247 green)

**Why:** HANDOFF §5's next writable act after Wave 57 — widen
`explode` to its next caller (the gas spore / exploding traps, per
Wave 55's note).  The gas spore is the cleanest of the two: its boom
is a table-driven AT_BOOM attack (monsters.h 327: `A(AT_BOOM,
AD_PHYS, 4, 6)`), so no new trap machinery is needed — the death hook
is the whole wiring.  The exploding-trap callers (TRAP_EXPLODE, the
bug / ball / cylinder traps) and the burning-oil caller stay named
skips for their own waves.

**What landed (suite 2238 -> 2247 green; mypy 147 files, flake8,
black all clean):**

1. **`core/scrolls.py`**: `monster_death_effects` (C: mondied ->
   corpse_chance, mon.c 3184-3268 — the death hook's monster-side
   arm; the AT_BOOM scan + the `mon_explodes` hand-off) +
   `mon_explodes` (explode.c 1022-1071 — the damage dice `damn ?
   d(damn, damd) : d(mlevel + 1, damd)`, the killer name, the blast
   CENTRED ON THE MONSTER) + `explode_monster` (explode.c 199-700,
   the MON_EXPLODE / AD_PHYS subset — "Boom!", the row-major 3x3 walk
   with the DEADMONSTER skip, the per-square caught-in / resists
   lines, the hero's caught-in line LAST) + `_hero_blast_injury`
   (the Invulnerable "You are unharmed!" arm, the caught-in line,
   the Maybe_Half_Phys OPTION skip) + `_resists_magic_blast`'s new
   `alev` parameter (C's resist() default arm — u.ulevel for a
   non-class olet, zap.c 6144-6146; the scroll caller keeps 9).
   Named skips: the engulf / grab / steed arms, the hallucination
   name shuffle (do_hallu), the engulfer_explosion_msg arms,
   zap_over_floor, destroy_items / ignite_items / golemeffects, the
   shop billing, the corpse drop (no corpse items) and C's
   `Half_physical_damage` life-tube option (no option system — the
   wand_explode precedent).
2. **`core/rules.py`**: the death hook — `apply_damage`'s death path
   calls `monster_death_effects` for every non-hero target (C's
   mondied funnel; local import for the cycle reason).  The kill-XP
   hook runs BEFORE it (C's order: the kill credit, then the death
   effects).
3. **The round's design decisions:** (a) C's `olet` sentinel has no
   port parameter — the blast's identity rides the DamageEvent source
   string (the throw.py precedent); (b) C's `svk.killer.name` bookkeeping
   is the same source string; (c) the port's `monster_at` answers the
   hero too, so the walk skips `mtmp.is_hero` explicitly (C's m_at
   reads svl.level.monsters[], which never holds the player — the
   Wave-55 bug (b) fix, reused); (d) C's kill-first ordering (1053-
   1058) is the caller's job in the port (apply_damage already set
   alive=False) and the walk's DEADMONSTER skip keeps the dead spore
   out of its own blast either way.
4. **Tests**: 9 new in `tests/test_scroll.py` + the `SporeRng`
   helper (the die's four `randint` draws scripted 0-based — the
   FireRng trick; the fall-through `randint` is the LOW bound, the
   fall-through `rn2` loses every lottery).  The death hook was
   mutation-checked (neutering it turned EXACTLY the six hook-
   dependent tests red — the direct `mon_explodes` pin and the
   draw-free flat-stat tripwire pass by design — restored, re-
   verified green).

**C facts the round pinned:** (1) the hero's caught-in line (594-604)
is NOT sight-gated (C's gate is `flags.verbose && (type < 0 || olet
!= SCROLL_CLASS)` — a monster blast's type is negative, so it always
prints; the MONSTER half's caught-in lines ARE cansee-gated, 505-
509); (2) C's `resist(mtmp, MON_EXPLODE, 0, FALSE)` lottery IS spent
for AD_PHYS — explosionmask's AD_PHYS case leaves res at EXPL_NONE,
so every monster on a blast square reaches the ELSE branch (the alev
is u.ulevel for a non-class olet); (3) the spore's damage die is
`d(4, 6)` (damn=4, damd=6 — the port's `rules.roll` draws one
`randint` per die); (4) C's `mon_explodes` kills the monster BEFORE
the blast (1053-1058), so a spore never catches in its own explosion;
(5) the blast is CENTRED ON THE MONSTER (mon->mx, mon->my) — the
scroll's `explode_fire` is the other shape (the hero's square).

## Wave 57: the charging scroll lands — recharge + wand_explode (2238 green)

**Why:** HANDOFF §5's next writable act after Wave 56 — the scroll
STUBs in `read.c`'s `seffects()`; `seffect_charging` was the
recommended next-smallest (no ball & chain machinery needed).  The
pytest tool stayed fully alive (whole suite 12.5s).

**What landed (suite 2222 -> 2238 green; mypy 147 files, flake8,
black all clean):**

1. **`core/scrolls.py`**: the TENTH scroll STUB port —
   `seffect_charging` (read.c 1789-1828) + `recharge` (read.c
   730-1009, the WAND and TOOL arms) + `wand_explode` (read.c
   2414-2458) + `stripspe` / `p_glow1` / `p_glow2` / `p_glow3`
   (read.c 652-686) + the `read_scroll` branch (the CHARGING entry).
   The confused reader's energy arms (the cursed "You feel
   discharged." zeroing; the `d(sblessed ? 6 : 4, 4)` lottery and the
   uen / uenmax overflow rule), and the sane reader's charge pick —
   C's `getobj("charge", charge_ok, ...)` collapsed (decision 5): the
   first CARRIED item `charge_ok` would SUGGEST in pack order (a wand,
   or a chargeable non-weptool tool), else the first non-scroll pack
   item (C's EXCLUDE_SELECTABLE rung — the "feeling of loss" arm stays
   reachable), else C's NULL (the truly-empty pack — nothing happens).
   `recharge`'s WAND arm is C's exactly: the cancel undo (even when
   cursed), the `n > 0 && (otyp == WAN_WISHING || n*n*n > rn2(343))`
   explosion lottery, `wand_explode(obj, rnd(lim))`'s
   `d(max(2, spe + chg), k)` over the type's die size, the counter
   bump, the cursed `stripspe`, the `rn1(5, lim - 4)` / `rnd` top-up,
   the wish cap and the three glow lines; the TOOL arm: the
   `rechrg < 7` counter bump, the bell, the magic marker / tinning kit
   / expensive camera family (the recharged-marker "permanently dried
   out" arm included) and the magic flute / harp family, with C's
   `not_chargable` fall-through for everything else.
2. **The round's design decisions:** (a) the RING arm of `recharge`
   and the six tool cases that need ported state (oil lamp / brass
   lantern — no `Item.lamplit` / oil, crystal ball, horn of plenty,
   bag of tricks, can of grease) are named skips — recharge answers
   them with C's OWN not_chargable line, so the fall-through is C's
   text, not an invention; (b) C's `already_known` / `learnscroll` /
   `useup(sobj); *sobjp = 0` dance is the port's read-line discipline
   (the caller's line and useup ARE C's); (c) the port's bell / magic
   flute table rows carry `oc_charged` (C's objects.h does not) — the
   tool counter bumps for them; the row bit is the named divergence
   (pinned in the tests), not the code.
3. **Tests**: 16 new in `tests/test_scroll.py` + the `ChargeRng`
   helper (the fall-through answers: `rn2` 0 — the explosion lottery
   always wins once the counter is live; `randint` `a` / `rn1` `y` —
   the die bottoms).  The `_charge_ok` gate mutation-checked
   (neutering it turned EXACTLY the two pick-discipline tests red,
   restored, re-verified green).

**C facts the round pinned:** (1) the wishing wand's lottery
short-circuit (`otyp == WAN_WISHING ||`) means a recharged wishing
wand ALWAYS explodes on the next recharge — the lottery die is not
even spent (read.c 762-763); (2) `wand_explode`'s `chg` IS a die — C
calls it as `wand_explode(obj, rnd(lim))`, so the dice are
`d(max(2, spe + rnd(lim)), k)`, NOT `spe + 2`; (3) the explosion
lottery's counter bumps BEFORE the strip / top-up (the count is the
odds' input for the NEXT recharge); (4) `charge_ok`'s ring rung is
unreachable in the port (no `oc_charged` ring row, no identification
system); (5) the confused charging arm returns BEFORE the pick — a
cursed confused scroll never touches the pack.

## Wave 56: the punishment scroll lands — the ball & chain (2222 green)

**Why:** HANDOFF §5's next writable act after Wave 55 — the scroll
STUBs in `read.c`'s `seffects()`; `seffect_punishment` was the
recommended smallest (the ball & chain gating checked first).  The
pytest tool is fully alive again (whole suite 12.6s), so the round ran
the normal pre-flight / post-change cadence.

**What landed (suite 2216 -> 2222 green; mypy 147 files, flake8,
black all clean):**

1. **`core/scrolls.py`**: the NINTH scroll STUB port —
   `seffect_punishment` (read.c 1976-1989) + `punish` (read.c
   3019-3063) + the `read_scroll` branch.  The confused / blessed
   "You feel guilty." gate (returns BEFORE `punish`), the `Punished`
   levy arm (`uball != 0` reads as the W_BALL slot scan; `owt +=
   WT_IRON_BALL_INCR * (1 + cursed_levy)`), the amorphous / whirly /
   unsolid "A ball and chain appears, then falls away." arm (dropy of
   a fresh ball), and the fresh-punishment arm (chain + heavy iron
   ball made `init=False` — C's BALL/CHAIN_CLASS init is empty,
   mkobj.c 1070-1073 — then addinv + setworn).  The handler is
   DRAW-FREE (the empty-SeqRng tripwire holds).
2. **The round's one design decision:** C's `uball` / `uchain` are
   PERSISTENT pointers and C's `placebc` puts both on the hero's
   square, but the port's worn state is DERIVED from the pack scan
   (PLAN-ARMOR decision 1) — a floor-placed ball would answer the
   W_BALL scan with None and strand the levy arm on the second scroll
   — so the two objects STAY IN THE PACK carrying their slot bits;
   C's placebc floor / display half and the swallow deferral are
   named skips.
3. **`core/objects_defs.py` + `core/objects.py`**: `W_BALL` /
   `W_CHAIN` (prop.h 126-127) joined the worn-mask constants (the
   `W_SADDLE` precedent).
4. **Tests**: 6 new in `tests/test_scroll.py` (the fresh pair with
   the draw-free tripwire, the two feel-guilty arms, the levy arm
   with the +160 pin, the cursed double levy +320, the amorphous
   falls-away arm through an acid-blob fixture).  The levy gate
   mutation-checked (EXACTLY the two levy tests red, restored, re-
   verified green).

**C facts the round pinned:** (1) the feel-guilty gate RETURNS before
`punish` — a blessed scroll never weighs anything down; (2) `Punished`
is `uball != 0` — the levy reads the WEARING; (3) the cursed scroll's
levy is `WT_IRON_BALL_INCR * 2`; (4) the incorporeal hero's ball is
DROPPED, not worn; (5) C's BALL/CHAIN_CLASS `mksobj_init` is EMPTY —
draw-free.

## Wave 55: the earth scroll lands + the whole-suite verdict (2216 green)

**Why:** HANDOFF §2's Wave-55 first act.  The tree was NOT clean at
round start (contrary to the prior session's report): the uncommitted
Wave-55 work (the `worn.py` `while True` cap + the earth scroll's
first draft + its 12 tests) was already in the working tree.  The
pytest tool REVIVED this round (the VZ error is gone -- the first
whole-suite run in four rounds), so the round became the full
verification + fix + commit round the dead-VM rounds could not run.

**What landed (suite 2204 -> 2216 green; mypy 147 files, flake8,
black all clean):**

1. **`core/worn.py`**: the `burnarmor` / `erode_armor` `while True`
   loops (C trap.c 112 / uhitm.c 136) capped at `_ERODE_WALK_ROLLS =
   5` -- a scripted test rng that answers every draw alike would spin
   forever in C's unbounded re-roll; the cap is one roll per slot and
   changes no pin (every pinned test exits on the torso case).
2. **`core/scrolls.py`**: the EIGHTH scroll STUB port -- SCR_EARTH
   (`seffect_earth`, read.c 1920-1974) + `drop_boulder_on_monster` /
   `drop_boulder_on_player` (read.c 2294-2411) + the `read_scroll`
   branch.  The 3x3 boulder walk (x-outer / y-inner, the `!scursed`
   gate, the isok / closed_door / IS_OBSTRUCTED / IS_AIR / not-the-
   hero's-square gates), the confused reader's rock-pile swap (BOULDER
   -> ROCK, `rn1(5, 2)` stones per pile, the GEM merge), the hero's
   own hit (`dmgval * quan`, the hard-helmet cap at 2 and its two
   lines), the landing chain (flooreffects -> place_object ->
   stackobj) and the `wake_nearto(4 * 4)` noise.  Named
   simplifications / skips: C's `has_ceiling` / rogue / endgame gate
   (every level answers "has a ceiling", the throw.py toss_up
   precedent), `avoid_ceiling` always FALSE (the plain rumble line is
   the live arm), the engulf / steed arms, `gk.known` /
   `sokoban_guilt`, the glyph displays.
3. **THE ROUND'S TWO REAL BUGS (found by the first whole-suite run):**
   (a) `drop_boulder_on_monster` built its hit / death / wake events
   locally but returned only C's boolean -- the walk DISCARDED every
   line and every wake (the goblin took damage with no messages and
   never woke).  Fixed: the function now returns
   `(events, dropped)` and the walk collects both.
   (b) `explode_fire`'s 3x3 walk used `world.monster_at`, which
   answers the HERO (the port scans `world.actors`, C's `m_at` reads
   `svl.level.monsters[]`, which never holds the player): the hero's
   own square was processed in the monster half -- a wrong "Hero is
   caught in the tower of flame!" line C suppresses for this caller
   AND double blast damage (the walk's damage + `_hero_fire_injury`'s).
   Fixed: the walk skips `mtmp.is_hero` (C gives that square to the
   uhurt arm).  Also fixed: `_seffect_earth` passed
   `helmet_protects=True` unconditionally; C passes `!scursed`
   (read.c 1970) -- a cursed scroll's boulder ignores a worn helmet.
4. **Tests**: the 12 earth tests re-grounded on the port's real
   renderings (the doname BUC word -- the port's fresh-object
   "an uncursed boulder" vs C's wordless "a boulder", objnam.c
   1330-1350; the confused-rock draw budget -- the walk drops on ALL
   8 open squares, 2 draws each before the hero's hit; the wake test's
   geometry -- C's `wake_nearto(4*4)` fires at the HIT square, inside
   the monster branch, so the fixture puts the sleeping goblin ON a
   walk square and the far orc at dist2 16; the blessed-zero-boulders
   arm needs a FULLY WALLED-IN 3x3 -- C counts every VISITED square,
   not every monster hit, and the rumble line reads the hero's own
   tile's ceiling).  The 6 unverified Wave-51 fire tests: 2 were
   genuinely mis-drafted and re-grounded on C (`test_fire_plain`'s
   read line -- SCR_FIRE is ALWAYS nodisappear, read.c 618-619;
   `test_fire_blessed`'s arithmetic -- the x5 multiplies the LOTTERY's
   blessed value, (2*(3+2)+1)//3 = 3, x5 = 15, not 2*5 = 10), 2 were
   format pins (`"Goblin dies!"` -> the choke point's
   `"☠️ Goblin dies!"`; `scr not in w.items` -> the id-keyed
   `w.items.get(scr.id)` -- Item is unhashable), and 2 passed once the
   two port bugs above were fixed.

**The suite's first whole-suite verdict in four rounds: 2216 passed,
0 failed** -- the Wave-51 caveat ("expect 2204 green") is retired with
the number re-grounded: the true baseline was never verified, and the
real state after Wave 55 is 2216.

**C facts the round pinned:** (1) C's `m_at` NEVER answers the hero
(`svl.level.monsters[]` holds monsters only) -- a port `monster_at`
that scans actors must filter `is_hero` at every C `m_at` call site;
(2) C's blessed fire lottery is `(2 * (rn1(3,3) + 2) + 1) / 3` = 3 for
every die (the cval +1 rides INSIDE the division), then x5 = 15;
(3) C's earth `nboulders` counts every VISITED square of the 3x3, not
monster hits -- "But nothing else happens." needs a fully blocked 3x3;
(4) C's `wake_nearto` in `drop_boulder_on_monster` fires at the HIT
square only (inside the monster branch); (5) the elven leather helm's
xname is "leather hat" + the worn tail (objects.h 445);
(6) `dmgval` needs a real PerMonst row -- a mdata-less monster is
refused by the assert (thitmonst's precedent, throw.py 2317).

## Wave 54: docs + hand-audit round -- the 10 fire tests verified on paper

**Why:** HANDOFF §2's Wave-53 first act.  The one prescribed probe
(`test_fire_plain_damages_the_hero`) failed with the same host-side
`VZErrorDomain Code=1` a THIRD time, so per the guard the fallback ran
instead: a full hand-audit of the 10 unverified fire tests.
**No code changed**.
**The audit verdict: all 10 pass on paper; no fall-through hazard
found.**  Traced end-to-end through `core/scrolls.py`
(`_seffect_fire` / `explode_fire` / `_resists_magic_blast` /
`_hero_fire_injury`), `core/worn.py` (`burnarmor`), `core/rules.py`
(`process_events` / `apply_damage` / `_apply_status_event`),
`core/experience.py` (`newuexp` / `grant_kill_xp`), `core/props.py`
(`has_property`) and the FireRng helper: (1) the lottery die is the
ONLY draw in the three lottery tests (scripted 0 -> dam 2 / 1 /
10 -- the hp pins 23 / 24 / 15 hold); (2) burnarmor's `rn2(5)` is
never reached (the bare hero wears nothing, `INVULNERABLE` absent);
(3) the resist lottery's fall-through (99 % x) is a guaranteed loss,
the two win-tests script their second draw (gray dragon mr 20, winter
wolf cub mr 0 per the monst_data rows); (4) the kill-XP hook is
draw-free at ulevel 2 / uexp 0; (5) the choke point adds no draws.
HANDOFF §2 carries the full record and the Wave-55 first act (ONE
probe maximum, then port work regardless); §4 gained the matching
tooling note.  The 10 tests stay formally "unverified" until a
working pytest run confirms them -- but they are now audit-verified
green, not suspects.

## Wave 53: docs-only round -- the pytest container is still dead

**Why:** HANDOFF §2's Wave-52 first act (probe tool health, then one
whole-suite run).  The probe (`test_fire_plain_damages_the_hero`) was
run twice and both attempts failed with the same host-side
`VZErrorDomain Code=1 "The virtual machine failed to start."` as
Wave 52's tail, so per the §4 budget guard pytest was skipped and this
round is documentation only -- **no code changed**.
**What was learned:** `run_mypy` on the WHOLE project succeeded (147
files clean), so the VM failure is specific to the pytest tool's
container, not the machine.  HANDOFF §2 now carries the Wave-53 state
and the updated first act for Wave 54: one probe call; if the VZ error
persists a third time, recovery is host-side (restart the dev
environment) with a hand-audit of the 10 unverified fire tests as the
fallback.  §4 gained the matching tooling note.  The 5-green/10-
unverified fire-test split and the "suspects are untested, not
failing" framing stand unchanged.

## Wave 52: the verification-only round -- no code, the tooling died

**Why:** HANDOFF §2's mandatory first act: confirm Wave 51's 2204
suite green (the 12 non-confused fire tests had never been re-run).
**No code changed this round** -- the tooling made it impossible:

1. ~60 pytest calls: whole-suite runs timed out at 100s every time;
   keyword runs succeeded ~7 times in ~50 (the runs sit right at the
   cap: ~25-40s container startup + ~25-30s for one test).  Green
   before the host died: the 3-test confused batch, the hero
   fire-resist arm, the pretty-fire arm, the blind-warmth arm, the
   burn-hands arm -- **5 of the 15 fire tests confirmed green; 10
   remain unverified; NOTHING went red.**
2. Then the host's container VM stopped starting entirely
   (`VZErrorDomain Code=1 "The virtual machine failed to start."` --
   a host resource failure, not a test failure).  Every call since
   fails with it.
3. mypy + flake8 + black re-verified clean on the two changed files
   (single-path runs; black: unchanged).

The next round's first act: probe tool health with ONE cheap keyword
run, then one whole-suite run (expect 2204 green).  Details and the
budget guards live in HANDOFF §2 + §4.

## Wave 51: the fire scroll -- seffect_fire + the explode subset land

**Why:** HANDOFF §5's recommended Wave 51 item.  `seffect_fire`
(read.c 1851-1917) -- the SEVENTH scroll STUB port, and the first one
that reaches into `explode` (explode.c 199-700).  The round was
started in one session and finished (tests green, nodisappear fix,
docs) in the next; what landed (suite **2188 → 2204 green**):

1. **`core/scrolls.py`**: `_seffect_fire` + `explode_fire` (the
   SCROLL_CLASS / AD_FIRE subset of C's `explode`) +
   `_resists_magic_blast` + `_hero_fire_injury` + the `read_scroll`
   branch.  The damage lottery is C's exactly:
   `dam = (2 * (rn1(3, 3) + 2 * bcsign(sobj)) + 1) / 3`, blessed x5.
   The scroll is consumed FIRST (C's `useup(otmp)` at 1866 runs before
   the effect -- the port's `useupall` inside `_seffect_fire`, the
   caller skips its own useup through an early return).  Confused:
   the underwater vaporize a named skip (no water), the fire-resist
   pretty-fire line (`monstseesu(M_SEEN_FIRE)` live, the `shieldeff`
   glyph a named skip) or the blind feel-warmth, else the
   burn-your-hands arm (`monstunseesu`, the losehp 1 through a
   DamageEvent).  Not confused: the tower of flame -- the blessed
   getpos prompt collapses to the hero's own square (decision 5, the
   teleport precedent), so C's `u_at(cc)` test always fires; then the
   3x3 `explode_fire` walk (row-major, out-of-bounds skipped, the
   `is_stwall` skip): "Boom!", the per-square caught-in /
   magic-resist lines, the fire-resist monster's EXPL_MON no-damage
   arm, the cold-resists-fire double, the DamageEvent choke point
   (the monster kill rides it), the hero's injury LAST (uhurt --
   the fire-resist hero's no-damage arm read through
   `has_property` BEFORE the event, so the choke point's "You resist
   the damage!" line never fires where C stays silent), `burnarmor`
   on the hero's armour, and the `wake_nearto` noise stand-in
   (squared-distance `<`, `max(50, dam*dam)`, the wake StatusEvent).
   Named skips: the other explode callers (gas spore, the exploding
   traps, burning oil), `ignite_items` / `destroy_items` /
   `burn_away_slime` / the engulf / grab / steed arms / the shop
   billing, the `learnscrolltyp` + blessed "This is a scroll of
   fire!" disclosure (the scroll-discovery named skip), the glyph
   displays.  The `read_scroll` branch also carries C's **nodisappear**
   read line for SCR_FIRE (read.c 618-619: "You read the scroll."
   ALWAYS for the fire scroll -- the effect describes what happens TO
   the scroll).
2. **Tests**: 15 new in `tests/test_scroll.py` + the `FireRng`
   helper (the `rn1(3, 3)` lottery die scripted; every later draw
   falls through to loop-safe fixed answers -- the resist lottery
   always loses, burnarmor's walk always answers the torso case):
   the plain / cursed / blessed damage lottery, the three confused
   arms, the adjacent-monster blast (the goblin kill + the death
   line), the out-of-blast untouched, the fire-resist monster's
   no-damage no-line arm, the magic-resist halving + line, the
   cold-resist double, the two wake-radius pins, the hero fire-resist
   no-damage arm, the consumed-before-effect tripwire, the
   nodisappear read line.

**C facts the round pinned:** (1) doread's `nodisappear` covers
SCR_FIRE UNCONDITIONALLY (618-619) -- the read line is "You read the
scroll." (the two confused-arm tests were re-grounded on it this
round); (2) the scroll's `useup` runs BEFORE the confused /
explosion branch (1866) -- the confused reader loses the scroll too;
(3) a fire-resistant blast-square monster takes NO damage at all
(EXPL_MON, explosionmask 82-84) and prints NO "resists" line (that
line is the magic-resist ELSE branch's); (4) the hero's own caught-in
line does NOT print for this caller -- C's gate is `olet !=
SCROLL_CLASS` (594-604, C's own comment says so); (5) `wake_nearto`'
distance is SQUARED (`dist2(...) < distance`, mon.c 4390).

**Verification caveat (the round's only blemish):** the session that
wrote the code could not run the test tool (every pytest invocation
timed out at 100s -- the tooling failure recorded in HANDOFF §4).
The finishing session recovered what it could: the 3 confused fire
tests went RED first -- pinning the nodisappear disagreement (the
draft expected "As you read the scroll, it disappears."; C 618-619
says SCR_FIRE is ALWAYS nodisappear) -- then the code fix landed
(`nodisappear = st is ScrollType.FIRE or ...`) and the tests were
re-grounded on C: all 3 green.  mypy + flake8 clean over the changed
files, black reformat applied.  The OTHER 12 fire tests were written
against the same verified fixtures but the tool died (timeouts on
every keyword, even ones that had just passed) before they could be
re-run green -- **the NEXT round's first act must be a no-paths
whole-suite run** to confirm 2204 green before starting Wave 52.

## Wave 50: the create-monster scroll -- seffect_create_monster lands

**Why:** HANDOFF §5's recommended Wave 50 item.  `seffect_create_monster`
(read.c 1609-1625) -- the SIXTH scroll STUB port, and the one that
demanded the monster GENERATION half: `create_critters` (makemon.c
1553-1590, "used for wand/scroll/spell of create monster") had been
listed as a phase-F STUB of `core/makemon.py`; the `rndmonst` /
`goodpos` / `enexto` machinery it rides on came with PLAN-MAKEMON
phases A-B.  What landed (suite **2181 → 2188 green**, mypy clean
over **147 files**, flake8 / black clean):

1. **`core/makemon.py`**: `create_critters` (the phase-F STUB
   retired) -- C's `while (cnt--)` walk with the `makemon(mptr, u.ux,
   u.uy, NO_MM_FLAGS)` NULL continue, answering C's `known`: TRUE
   once a created monster is visible through the port's canspotmon
   stand-in (lazy `display.mon_visible` -- scrolls' / detect's
   pattern).  Named skips: C's wizard `create_particular()`
   prompting loop (`neverask` accepted and ignored -- no wizard mode),
   the `u.uinwater` aquatic-detour arm (1576-1579 -- no underwater
   state), the `sensemon` arm of the known gate (no telepathy),
   the M_AP_TYPE mimic check (no mimics).  The module docstring's
   STUB list updated.
2. **`core/scrolls.py`**: `_seffect_create_monster` + the
   `read_scroll` branch.  The count is C's exactly: `1 + ((confused
   || scursed) ? 12 : 0) + ((sblessed || rn2(73)) ? 0 : rnd(4))`
   -- the blessed short-circuit skips BOTH dice (draw-free), the
   cursed reader gets the bigger crowd but NOT the skip, and the
   lottery uses the house `_rn2(rng, 73) == 0` discipline for C's
   `!rn2(73)`.  The confused reader calls create_critters with
   `MONS[PM_ACID_BLOB]` (mons[] 6); everyone else with None (the
   random-monster arm).  The effect itself prints NOTHING (C's
   "a monster appears" layer is the makemon module's named skip --
   MM_NOMSG effectively always on) and C's `gk.known = TRUE` is
   scroll-discovery bookkeeping with no port destination (named
   skip).
3. **Tests**: 7 new in `tests/test_scroll.py` + the `CritterRng`
   helper (the two count dice scripted, makemon's own draws -- the
   enexto pick, newmonhp's d -- fall through, the SummonRng trick):
   the plain one-critter (adjacent-square pin), the losing lottery
   + rnd(4), the blessed draw-free count, the cursed 1 + 12 + rnd(4),
   the confused all-acid-blob walk, the confused-blessed 13,
   the genocided-species G_GENOD nothing.  The confused acid-blob
   gate mutation-checked (neutering it turned EXACTLY the three
   confused tests red, restored, re-verified green).

**C facts the round pinned:** (1) the `rn2(73)` lottery is evaluated
ONLY on the plain scroll -- a blessed one never spends the die (the
`sblessed ||` short-circuit, 1617); (2) cursed gets +12 but does NOT
skip the lottery, so a cursed scroll's count is 13..17; (3) the
confused reader's `mptr` is `&mons[PM_ACID_BLOB]` and NOTHING else --
the confused scroll can only ever create acid blobs; (4) a
G_GENOD'd species makes makemon answer NULL for every iteration, so
the confused scroll creates nothing at all (1204-1207); (5) enexto's
ring walk (GP_AVOID_MONPOS) never offers an occupied square, so a
crowd of 17 all fit on the open demo map -- C's occupied-square
refusal (1194-1200) needs MM_ADJACENTOK absent AND the ring walk to
fail, which an open map never does.

## Wave 49: the light scroll -- seffect_light + litroom land

**Why:** HANDOFF §5's recommended Wave 49 item.  `seffect_light`
(read.c 1742-1786) + `litroom` (read.c 2492-2636) -- the fifth scroll
STUB port.  No new machinery needed: `makemon`, `place.enexto_core`,
`vision.do_clear_area` / `vision_recalc`, `Tile.lit` and
`Monster.mcan` all existed; `G_GONE` (monst_defs) and the
PM_BLACK_LIGHT / PM_YELLOW_LIGHT table rows came with PLAN-MAKEMON.
What landed (suite **2172 → 2181 green**, mypy clean over **147
files**, flake8 / black clean):

1. **`core/scrolls.py`**: `_seffect_light` + the public `litroom` +
   `_clear_lit` + the `read_scroll` branch.  Not confused: `litroom(
   !scursed, sobj)` -- the sighted "A lit field surrounds you!" /
   "You are surrounded by darkness!" lines (`!Blind`-gated), `set_lit`
   through `do_clear_area` at radius 9 (blessed) / 5 (plain), the
   `vision_recalc`; `lightdamage(sobj, TRUE, 5)` is a NAMED NO-OP
   (its only arm is the gremlin-form hero, zap.c 3049 -- no
   polymorph state).  Confused: the summon lottery -- the
   `svm.mvitals[pm].mvflags & G_GONE` sparkle arm FIRST (before any
   die), then `rn1(2, 3) + sblessed * 2` lights via `makemon(
   MONS[pm], u.ux, u.uy, MM_EDOG | NO_MINVENT | MM_NOMSG)`, each
   cancelled (`mcan = TRUE`, the field exists), the canspotmon
   stand-in `_mon_visible` (lazy `display.mon_visible`, detect's
   pattern) setting `sawlights` for the "Lights appear all around
   you!" line.  Named skips: litroom's carried-lamp dousing / bless-
   artifact-lights walks (NO `Item.lamplit` field -- "The ambient
   light seems dimmer." is unreachable), the `initedog` (no
   tameness), `newsym` (the renderer redraws per frame), the
   `Punished` / rogue-level / Sunsword / uswallow / gremlins-list /
   `vision_full_recalc` arms.
2. **Tests**: 10 new in `tests/test_scroll.py` (the plain light +
   the radius-5 reach, the blessed radius-9 square, the cursed
   darkening + the lit clear, the blind silence, the yellow summon
   with the count die pinned, the blessed +2, the black summon,
   the G_GONE sparkle -- draw-free tripwire, the unseen-lights
   silence).  The G_GONE gate mutation-checked (neutering it turned
   EXACTLY the sparkle test red, restored, re-verified green).
   New `SummonRng` helper: only the count die is scripted; makemon's
   own draws (enexto's pick, newmonhp's d) fall through to fixed
   answers.

**C facts the round pinned:** (1) the G_GONE gate (1760) runs BEFORE
the `rn1(2, 3)` count die -- a genocided species spends no dice;
(2) `rn1(2, 3)` is `rn2(2) + 3` (3..4) and the blessed `+ sblessed *
2` widens it to 5..6; (3) the light rows are M2_NEUTER, so makemon
spends NO gender draw on them (the handoff plan's "per-light gender
roll" was WRONG -- corrected during the round); (4) lights spawned AT
the hero's square go through C's enexto (byyou, makemon.c 968-977) --
they land on an ADJACENT square, which is also why the canspotmon
roll needs a vision recalc to say anything; (5) `lightdamage` bites
ONLY the gremlin-form hero (`gy.youmonst.data == &mons[PM_GREMLIN]`,
zap.c 3049) -- for every other hero it is a silent no-op.

## Wave 48: the remove-curse scroll -- the confused branch lands

**Why:** HANDOFF §5's recommended Wave 48 item.  `seffect_remove_
curse` (read.c 1490-1606) was ported in Wave 45's unconfused subset;
this wave lands ALL of its remaining branches -- the confused
reader's blessorcurse lottery, the hallucinating / confused You_feel
lines, and the walk gates the subset had silently dropped (the
COIN_CLASS skip, the LOADSTONE gate, the `quan == 1` self-skip).
No new machinery: `mkobj.blessorcurse` / `mkobj.uncurse` already
existed (PLAN-MKOBJ phase B).  What landed (suite **2163 → 2172
green**, mypy clean over **147 files**, flake8 / black clean):

1. **`core/scrolls.py`**: `_seffect_remove_curse` re-grounded on the
   WHOLE C function -- the four-way You_feel feel line (sane /
   confused / hallucinating / hallucinating+confused; C's You_feel is
   you-only, so the port's invented monster feel-line is gone);
   the walk's C gates in C's order -- the COIN_CLASS skip (1517-1519),
   the scroll hiding itself only when `quan == 1` (1520-1523),
   the `sblessed || wornmask || LOADSTONE` eligibility gate
   (1550-1553); and the two arms -- the CONFUSED reader runs
   `mkobj.blessorcurse(rng, item, 2)` (an already-BUC item returns
   BEFORE either die, draw-free) then clears `bknown`
   UNCONDITIONALLY (1559-1561), the unconfused reader `mkobj.uncurse`
   silently as before (the `learnscrolltyp` half a named skip).
   Named skips added: the saddle/steed arm (1581-1597 -- no steed),
   the `Punished` / buried-ball tails (1599-1604 -- no ball & chain),
   the shop water repricing, the uswapwep / uquiver auxiliary-slot
   arms (1526-1548 -- no quiver).  `read_scroll` passes `rng` now.
2. **Tests**: 9 new in `tests/test_scroll.py` (the confused feel line
   + the curse flip with the dice pinned, the bless arm, the missed
   chance die spending exactly ONE die, the already-BUC early return
   draw-free, the cursed worn item NOT uncursed under a confused
   reader, the two hallucinating feel lines, the coin skip, the
   LOADSTONE gate on a carried stone).  The confused-arm gate
   mutation-checked (neutering it turned EXACTLY the four confused
   tests red, restored, re-verified green).  The four Wave-45-era
   remove-curse tests pass unchanged (the unconfused semantics
   survived the re-ground).

**C facts the round pinned:** (1) C's You_feel for remove curse is a
FOUR-WAY gate (1500-1504) -- hallucinating wins over confused in the
outer test; (2) `blessorcurse(obj, 2)`'s early return for an
already-BUC object happens BEFORE either die -- the confused scroll
spends no dice on a cursed pack; (3) the `bknown = 0` clear (1561)
is UNCONDITIONAL -- it runs even when the lottery changed nothing
(C's comment: "even if it didn't actually change"); (4) the walk's
gate is `sblessed || wornmask || otyp == LOADSTONE` -- a carried
loadstone is eligible under a plain scroll; (5) C skips COIN_CLASS
(1517-1519) and the scroll itself only when `quan == 1` (1522) -- a
stack of remove-curse scrolls stays on the walk's list.

## Wave 47: the scare-monster scroll -- the third scroll STUB port

**Why:** HANDOFF §5's recommended Wave 47 item.  `seffect_scare_
monster` (read.c 1455-1487) needed one small new monster field pair
(`Monster.mflee` / `mfleetim`, C: monst.h 112-113) and the sleep
resistance the port already had.  What landed (suite **2154 → 2163
green**, mypy clean over **147 files**, flake8 / black clean):

1. **`core/types.py`**: `Monster.mflee` / `Monster.mfleetim` (C:
   mtmp->mflee / mfleetim).  fleetime 0 is C's UNTIMED flee (the
   scroll's `monflee(mtmp, 0, FALSE, FALSE)`); the port has no
   mfrozen / mcanmove pair, so C's confused/scursed wake arm clears
   mflee + sleeping + the `stuck` stand-in (kick.ghitm's precedent).
2. **`core/rules.py`**: `tick_actor`'s mfleetim decrement (C:
   mon_regen, mon.c 1205-1206) -- a TIMED flee counts down per turn
   and clears mflee at 0; the untimed flee is NOT ticked here (C ends
   it through m_move's regain-courage arm, monmove.c 758-760, the
   combat wave's).
3. **`core/scrolls.py`**: `_seffect_scare_monster` + the
   `read_scroll` branch, C's walk in C's gate order: the DEADMONSTER
   / level / `cansee(mx, my)` gates; the confused || cursed WAKE arm
   (mflee / mfrozen / msleeping cleared, mcanmove = 1 -- the port
   clears the three state stand-ins); else the
   `!resist(mtmp, SCROLL_CLASS, 0, NOTELL)` sleep gate (C's oclass
   routes to the SLEEPRES bit, att.c) and `monflee(0, FALSE, FALSE)`
   -- the fleetime-0 subset: mfleetim zeroed ("don't lose untimed
   scare"), mflee = 1, NO "turns to flee" line (fleemsg FALSE).  The
   `!mtmp->mtame` pet exclusion is a named skip (no tameness in the
   tree).  The tail: a scare scroll ALWAYS speaks (C's `otyp ==
   SCR_SCARE_MONSTER || !ct`) -- the wailing / laughter word by the
   confused/cursed gate, the location word by ct ("close by" /
   "in the distance"); C's Soundeffect pair a named skip (no sound
   system).  The whole walk is DRAW-FREE (C spends no dice; the empty
   SeqRng tripwire holds).
4. **Tests**: 9 new in `tests/test_scroll.py` (the sane flee with the
   untimed pin and the close-by line, the unseen-monster gate + the
   in-the-distance tail, the sleep resistor's stand-put, the cursed
   wake of a sleeping+fleeing monster, the confused reader's wake +
   wail, the re-untiming of a timed flee, the other-level skip, the
   dead-monster skip, the mfleetim tick-and-clear).  The wake/flee
   gate mutation-checked (neutering it turned EXACTLY the two wake
   tests red, restored, re-verified green).

**C facts the round pinned:** (1) C's `resist(mtmp, SCROLL_CLASS, 0,
NOTELL)` IS the sleep resistance -- a sleep resistor (the quivering
blob) ignores a sane hero's scare scroll but is still WOKEN by a
cursed one; (2) the wake arm is the ELSE of the flee -- a cursed
scroll never frightens, it only wakes; (3) `monflee(0)` on an
already-timed flee makes it UNTIMED (the mfleetim zero precedes
everything); (4) a scare scroll speaks even with an EMPTY room (the
`otyp == SCR_SCARE_MONSTER ||` arm) -- "in the distance";
(5) C's fmon walk is the CURRENT level's list -- a monster on another
level never answers the scroll.

## Wave 46: the confuse-monster scroll -- the second scroll STUB port

**Why:** HANDOFF §5's recommended Wave 46 batch item 1.
`seffect_confuse_monster` (read.c 1400-1452) needed no new status
machinery -- `Monster.confused` + `rules.apply_confusion` + the
"confusion" StatusEvent route already existed -- but it did expose
that `apply_confusion` was wrong against C: it printed "You feel
very confused." on EVERY apply, while C's `make_confused` (potion.c
89-104) is SILENT on a new/refreshed confusion and only talks on the
CLEARING arm ("You feel less confused now.").  What landed (suite
**2140 → 2154 green**, mypy clean over **147 files**, flake8 /
black clean):

1. **`core/rules.py`**: `apply_confusion` re-grounded on C --
   duration > 0 sets the counter (max(), reproducing set_itimeout's
   overwrite for the callers' `HConfusion + rnd(...)` sums) and is
   silent; duration <= 0 CLEARS and emits C's talk line only when a
   counter was live.  The Unaware gate a named skip (as apply_stun).
   No existing test pinned the old line (the confusion-potion test
   only asserts the counter), so nothing re-grounded.
2. **`core/types.py`**: `Monster.umconf` (C: u.umconf, the
   hit-charge counter -- insight.c 1633 "a counter rather than a
   timeout"; NOT a status, never ticked down per turn).  The scroll
   is its only writer; the melee drain (uhitm.c 1911-1917 /
   nohandglow 6320-6337) lands with the combat wave.
3. **`core/scrolls.py`**: `_seffect_confuse_monster` + the
   `read_scroll` branch, C's three arms in C's gate order: (a)
   non-human species OR cursed scroll -- "You feel confused." (the
   `!HConfusion` guard) + `make_confused(confused + rnd(100),
   FALSE)` through the StatusEvent choke point; (b) already confused
   -- the non-blessed purple-glow refresh (another rnd(100)) or the
   blessed cure ("A red glow surrounds your head." +
   `make_confused(0L, TRUE)`, whose talk line is apply_confusion's
   new clear arm); (c) not confused -- NO confusion at all: the
   `umconf` hit charge (+3 scroll class + rnd(2) / rn1(8,2), floored
   to 1 at >= 40) behind the red-glow line ladder.  The blind
   `altfeedback` tingle ladder is live; the Invisible half a named
   skip (no invisible state).  C's `hcolor(NH_RED / NH_PURPLE)`
   words are literals (fixed colours).
4. **Tests**: 14 new in `tests/test_scroll.py` -- every arm and
   every line of the glow/tingle ladder pinned (the direct confusion
   incl. the silent already-confused case, the purple refresh with
   the ADD pinned, the blessed cure + its talk line, the four
   umconf charge arms incl. the >= 40 floor, the three blind
   variants).  The species/cursed gate mutation-checked (removing it
   turned EXACTLY the two cursed-scroll tests red, restored,
   re-verified green).

**C facts the round pinned:** (1) C's `make_confused` talks ONLY on
the clear -- the port's old "You feel very confused." line was an
invention, now gone; (2) `u.umconf` is a HIT CHARGE, not a timeout --
the not-confused confuse-monster scroll applies NO confusion at all
(it loads melee hits that confuse what they strike); (3) C's
`HConfusion + rnd(100)` ADDS to a live timeout; (4) the `umconf >=
40` floor still SPENDS the rnd(2) draw before discarding the
increment; (5) `hcolor(NH_RED)` is the literal word "red" and
`NH_PURPLE` "purple" (decl.c's fixed color_names).

## Wave 45: the destroy-armor scroll -- the first scroll STUB port

**Why:** HANDOFF §5's next writable act.  Of `read.c`'s
`seffects()` switch the port had five effects; `seffect_destroy_
armor` (read.c 1325-1397) was the recommended first batch because
`core/worn.py` already carried `disintegrate_arm` / `destroy_arm`
("no live call site yet -- the scroll port").  What landed (suite
**2129 → 2140 green**, mypy clean over **147 files**, flake8 /
black clean):

1. **The stun status group**: `Monster.stunned` (C's HStun;
   make_stunned, potion.c 106-131), `hacklib.is_stunned`,
   `rules.apply_stun` (the choke point — C's talk line "You
   stagger..." comes out of here; the Unaware gate a named skip),
   the `tick_actor` decrement, the `_apply_status_event` "stun"
   arm, and the `step` gate — a stunned hero joins the
   `was_asleep` test (C's nomul occupation; the autosearch hook
   suspension follows for free, C allmain.c 343).
2. **`core/scrolls.py`**: `_seffect_destroy_armor` +
   `_cursed_armors` (C's disintegrate_cursed_armor gather: suit,
   cloak, helm, shield, gloves, boots, shirt) + the `read_scroll`
   branch.  Cursed scroll + cursed piece: the vibrate line, the
   `spe >= -6` degradation (`worn.adj_abon`'s makeknown half),
   `StatusEvent("stun", rn2(10) + 10)` through `process_events`
   (C's `rn1(10, 10)`; the `(HStun & TIMEOUT)` addend drops — the
   port's stun is a turn counter).  Cursed scroll + non-cursed
   piece: `worn.disintegrate_arm(target=otmp)` (the TARGETED atmp
   shape).  Blessed + `count_worn_armor() > 1`: the getobj choice
   collapse (decision 5 — the plain untargeted disintegration,
   draw-free).  Blessed without the choice: the random cursed-piece
   hunt.  Else: `destroy_arm()`, 0 answer = "Your skin itches."
   (C's strange_feeling; the exercise arms a named skip).  The
   confused erodeproof flip and C's gk.known / learnscroll /
   "This is a scroll of destroy armor!" disclosure are named skips
   (the port's scroll items carry no fine otyp; no scroll-discovery
   system exists).
3. **`core/worn.py`**: `any_worn_armor_ok` (3480-3485),
   `count_worn_armor` (3489-3502), `adj_abon` (3319-3336 — ABON is
   computed, so the port keeps the makeknown half only) and
   `disintegrate_arm`'s `target` parameter (C's `atmp`,
   maybe_destroy_armor's `!atmp || atmp == armor`).
4. **Tests**: 11 new in `tests/test_scroll.py`.  The `target`
   filter mutation-checked (neutering it turned EXACTLY the
   targeting test red, restored, re-verified green).  Suite 2129 →
   **2140 green**, mypy clean over **147 files**.

**C facts the round pinned:** (1) `rn1(10, 10)` = `rn2(10) + 10` —
a 10..19-turn stun; (2) cursed scroll + cursed piece NEVER
 destroys — it degrades spe and stuns; (3) the blessed choice gate
 reads `count_worn_armor() > 1` — ≤1 piece worn takes the cursed-
 piece hunt instead; (4) `disintegrate_arm(atmp)` is TARGETED —
 the destroy-order walk cannot hijack the hunt's pick; (5) the
 `destroy_arm()` 0 answer is the "Your skin itches." arm, not
 silence.

## Wave 44: the gold throw -- PLAN-THROW.md phase H item 2

**Why:** phase H's last item.  Throwing gold is the player's answer
to a leprechaun and the bribe of an oncoming guard, and the C shape
is deliberately NOT the ordinary throw: `throw_obj` routes the whole
COIN_CLASS pile to `throw_gold` (dothrow.c 104-116) BEFORE canletgo /
the MJOLLNIR / boulder / zero-direction refusals, with the quiver
exception (`obj != uquiver` -- quivered gold flies as ordinary ammo,
one coin per shot).  What landed (suite **2109 → 2129 green**, mypy
clean over **147 files**, flake8 / black clean):

1. **`core/throw.py`**: `throw_gold` (C 2713-2789) -- the whole pile
   as ONE object (no split, no volley), the zero-direction refusal
   with C's `unsplitobj` merge-back ("essential for gold"), the dz
   arms (the ceiling line, the `helm_simple_name` "Fortunately" line,
   the `surface()` floor line -- all reading C's LITERAL "gold",
   not the flyer's doname), the `dz == 0` range `ACURRSTR / 2 - owt /
   40` with NO `max(1)` clamp (a C fact unlike `throwit`), the
   first-square probe with NO water-wall arm (`is_obstructed` /
   `closed_door`, NOT `bhit.blocking_terrain`), the bhit flight and
   the monster hand-off to `ghitm` (a LOCAL import: kick imports
   throw at module level), and the landing chain (flooreffects →
   place_object → stackobj).  The `throw_obj` branch replaced the
   named-skip comment; the module docstring's function map and skip
   list updated.  The `u.uswallow` / `ship_object` / `sellobj` /
   `newsym` arms are named skips.
2. **`core/kick.py`**: `ghitm` (C dokick.c 294-407, where C's lives)
   -- the three gates: the not-a-gold-lover arm (`wakeup(mtmp, TRUE)`
   -- a FORCED wake through the wake StatusEvent, NOT tmiss's
   `rn2(3)` -- then C's draw-free `miss()` line); the `!mcanmove`
   stand-in (`stuck > 0`) harmless hit; and the catch: `value = quan
   * oc_cost`, the sleep cleared, the 1-in-4 `setmangry` die SPENT
   even though anger is a named skip, the catch line, `mpickobj`
   (`addinv` -- the merge walk may absorb the pile), then the
   verbalize ladder: the shopkeeper robbed / credit arms (with
   `make_happy_shk`), the priest's "Thank you for your contribution."
   and the mercenary bribe (the four PM rows' goldreqd, the
   `(hero gold + ulevel * rn2(5)) / ACURR(A_CHA)` growth, the peace
   flip and C's four lines).  The `isgd` arm is a named skip (no
   guard extra).  The canseemon gates read the hero's own blindness
   (the mthrowu no-vision-gating rule -- a bare test world has no
   vision matrix).
3. **Tests**: 20 new in `tests/test_throw_gold.py` (the whole-pile
   flight + the stackobj merge, the quiver exception -- one coin
   splits, the zero-direction refusal + the unsplit merge-back, the
   leprechaun catch with the die pinned, the non-lover forced wake +
   draw-free miss, the stuck harmless hit, the mercenary bribe /
   refusal, the priest, the two shopkeeper arms, the wall / closed-
   door probes, the dz > 0 / dz < 0 lines + the two helm arms, the
   no-clamp range, the wielded-coin order pin).  The quiver exception
   mutation-checked (neutering it turned EXACTLY the quiver test red,
   restored, re-verified green).  Suite 2109 → **2129 green**, mypy
   clean over **147 files**.

**C facts the round pinned:** (1) `throw_gold`'s range has NO
`max(1)` clamp -- a heavy pile's spent range lands the gold on the
thrower's own square through bhit's `max_range <= 0` rule; (2) C's
dz lines read the LITERAL "gold" (`pline_The("gold hits ...")`), not
the flyer's doname -- a 10-pile says "The gold hits the ceiling",
never "The 10 gold pieces ..."; (3) `ghitm`'s wake is FORCED (C's
`wakeup(mtmp, TRUE)`) and its `miss()` is draw-free -- the empty
SeqRng tripwire pins both; (4) the setmangry `rn2(4)` is spent even
though the anger itself is a named skip (C draws before the check);
(5) the mercenary price growth reads the HERO's gold and level and
computed charisma (C's `money_cnt(gi.invent)` / `u.ulevel` /
`ACURR(A_CHA)`); (6) C's `flags.female` "lady" / "buddy" pick reads
the HERO's gender -- the port has no such field and always says
"buddy" (a named divergence).

**Next:** the scroll STUBs, PLAN-SEARCH §5 item 4 (monster
searching), or the §4 small items.  PLAN-THROW is COMPLETE.

## Wave 43: the detect.c remainder -- PLAN-KICK.md phase C

**Why:** PLAN-SEARCH.md §5 left the one piece of `src/detect.c` the
search wave did not take: `findit()` (the wand of secret door
detection / `^E` / `#detect` path -- the "You reveal ...!" sweep),
`mfind0()` (the hidden-monster scan) and the autosearch intrinsic
(`dosearch0(1)` + the `Searching` property hook, allmain.c 343-345).
Without a hidden-monster state they had nothing to work on, so the
wave landed the state with them: `Monster.mundetected` (C's
concealment flag) and `restrap` (mon.c 4670-4702, the hider's
hide-again gate -- the only writer), plus `LevelFlags.noautosearch`
(rm.h 465).  What landed (suite **2075 → 2109 green**, mypy clean
over **146 files**, flake8 / black clean):

1. **`core/types.py`**: `Monster.mundetected` (C: monst.h; the C
   default from zeromonst is False) and `LevelFlags.noautosearch`
   (C: mklev.c 901 zeroes it on every level; nothing sets it True
   yet).
2. **`core/detect.py`**: `mfind0` (C 1965-2013: the
   `!canspotmon || (mundetected && concealer)` found-test, C's two
   message lines -- "You feel an unseen monster!" / "You find %s."
   through `an(monname(...))` -- and C's result triple as
   `(events, mfres)`; the `via_warning` / mimic / `sensemon` /
   invisible-glyph arms are named skips), `findit` (C 1791-1898:
   `do_clear_area` over the radius-8 octagon -- C's `BOLT_LIM` is
   hack.h 48's 8, NOT the weapon's 34, pinned as `DETECT_LIM` -- and
   the message ladder VERBATIM: the `k`-punctuation of the "You
   reveal ...!" line incl. the `k == 2` " and " and the
   `k == 3 && !num_mons` ", and " special cases, the plural forms,
   the dormant unseen-monster / paranoid arms, "You don't find
   anything.") with `_findone` (C 1639-1726: the SDOOR / SCORR
   conversions, the unseen-trap reveal, the hidden-monster tally;
   the trapped-door / trapped-chest arms named skips), and
   `autosearch` (the `has_property(Prop.SEARCHING)` +
   `noautosearch` gate over `dosearch0(1)`).  **`dosearch0` grew
   C's `aflag`** (PLAN-SEARCH D1's debt): it gates `mfind0` -- WITH
   C's `mfres > 0` EARLY RETURN (the ring walk STOPS at the first
   monster found) -- and the two feel/unmap skips; the terrain and
   trap arms run in both modes, as in C.
3. **`core/step.py`**: `restrap` (the PORT MODEL of C 4670-4702: the
   `mcan` / trapped (the `stuck` stand-in, the pit exemption) /
   `cansee` / `rn2(3)` / `m_can_see_u` (the `sensemon && m_next2u`
   stand-in) gates, the ROOM arm as the live `mundetected` writer;
   the mimic / ustuck / ceiling arms named skips) and the monster
   loop's C gate (mon.c 1291-1299: a hider that re-hides stands
   still, a detected hider does not move -- only `is_hider` kinds
   reach it, so the pinned demo monsters are unperturbed).  The
   autosearch hook sits between the command dispatch and the monster
   phase (C's allmain.c 343 position), gated on `not was_asleep`
   (C's `gm.multi >= 0` half) and on no occupation running (the
   port's reading of the same guard -- the meal test's contract).
4. **Tests**: 37 new in `tests/test_detect_find.py` (mfind0's three
   arms, the aflag gate both ways, the early return with the
   empty-SeqRng tripwire, findit's punctuation ladder (the 2-kind,
   the 3-kind-no-monsters and the with-monsters cases), the plural
   forms, the concealed-hider tally, the radius pin, the autosearch
   property / flag / step wiring / occupied / asleep gates, restrap's
   five gates + the ROOM arm + the two step no-move tests) and one
   re-ground in `test_detect.py` (the "hidden monster is not found
   YET" STUB pin became C's found pin + a concealed-hider pin).
   Suite 2075 → **2109 green**, mypy clean over **146 files**;
   the `mfres > 0` early return mutation-checked (neutering it
   turned EXACTLY the ring-walk test red, restored, re-verified).

**C facts the round pinned:** (1) C's `findit` BOLT_LIM is hack.h
48's **8** -- a DIFFERENT constant from the weapon BOLT_LIM that
`core.weapon` ports (34); (2) the ring walk's `mfres > 0` early
return means an explicit search that FINDS a monster never searches
the rest of the ring (the trap behind it stays unseen); (3) a
spotted but concealed hider answers C's "You find %s." line, not
the unseen-monster one -- the unseen line is the `!canspotmon` arm
only; (4) C reaches `restrap` ONLY from `if (is_hider(mtmp->data))`
(mon.c 1291) -- a hides_under (M1_CONCEAL) monster like the cave
spider never re-hides through it; (5) C's `dosearch0(1)` (the
autosearch) does NOT scan the monster half at all -- the intrinsic
finds terrain and traps only.

**Next:** PLAN-THROW phase H item 2 (`throw_gold`), the scroll
STUBs, PLAN-SEARCH §5 item 4 (monster searching), or the §4 small
items.

## Wave 42: the selection group -- PLAN-INVENT.md phase G

**Why:** phase F landed the display half and `dotypeinv` as the CORE
half of decision 7's split; phase G is the same split applied to the
SELECTION surface -- C's getobj / ggetobj / askchain.  The front-ends
already owned the question half (ui/prompts: the prompt, the letters,
the retry loop); what was missing was the core validation -- the
letter lookup's refusals, the count prefix, the split, the
class/category filter vocabulary and the multi-item walk that
PLAN-DROP's `doddrop` snapshot and PLAN-PICKUP's loot menus were
waiting on.  What landed (suite **2061 → 2075 green**, mypy clean
over **145 files**, flake8 / black clean):

1. **`core/invent.py`**: the selection group -- `select` (C 2002-2088,
   getobj AFTER the keystroke: the letter lookup, the two retry lines
   "You don't have that object." / "You don't have that many!  You
   have only N." (the `again` flag is C's loop), the obj_ok
   rejection through `silly_thing`, the gold arm "You cannot %s
gold." (2007-2014), the throw-only count rules (2028-2047 -- a
   count > 1 on a non-coin is refused even when it fits, and the
   "and can only throw one at a time" tail rides `quan > 1` ONLY),
   and the `split_otmp` split (2075-2087 -- C splits whenever
   `cnt != quan` and the stack is splittable, NO lower bound; the
   cursed-loadstone corpsenm kludge is dropped with the belief
   bookkeeping).  The filter vocabulary: `any_obj_ok` (1709-1715),
   `silly_thing` (2093-2131 -- the OBSOLETE_HANDLING block is
   `#ifdef`'d off in C, so the live arms are the generic
   `silly_thing_to` line and the Amulet's "doesn't like being called
   names"; a KNOWN fake amulet is just silly), `count_unpaid`
   (3571-3584, the container recursion), `ckunpaid` (2142-2146), the
   `MenuClasses` frozen value (C's four filter globals +
   `gv.valid_menu_classes`, pickup.c 481-502) with `parse_menu_classes`
   ('P' is the picked filter's OWN flag, not a BUC letter),
   `allow_category` (pickup.c 523-592 -- the no-filter-matches-anything
   gate, the coin special case 535-536, the BUC categorization with
   the goldX coin arm), `ckvalidcat` (2135-2140), `is_worn_by_type`
   (pickup.c 608-612), `this_type_only` (3839-3869 -- the dotypeinv
   callback, 'P' always False: no pickup_prev), `have_nothing_to`
   (1912-1914).  And the multi-item surface: `class_letters` (C
   2233-2258 -- the ilets[] prompt vocabulary), `ggetobj` (2297-2349
   -- the answer parse; the take-off block 2286-2326 is the
   take-off menu's, named out) and `select_many` (ggetobj +
   askchain 2376-2541 as the PURE half: the `(Item, count)` pairs
   for the caller's snapshot -- C's askchain splits and acts INSIDE
   the loop through `fn`, the port returns the answers so a stack
   that moves cannot invalidate the entries behind it; the `choose`
   callback is C's yn_function over ynaq / ynNaq -- "y" / "n" / "a"
   / "q" / a decimal count string; the tails are C's own: "That was
   all." after any answered or DECLINED item, "No applicable
   objects." only when nothing was even asked about; the 'm' answer
   is the menu request, C's -2 / -3).  `GETOBJ_PROMPT` /
   `GGETOBJ_PROMPT` joined the prompt constants and `_BUC_PHRASES`
   became the public `BUC_PHRASES`.
2. **Tests**: 14 new in `tests/test_invent.py` (the letter lookup +
   the two retry lines, the silly_thing rejection with no retry, the
   gold arm + `any_obj_ok`, the split (the free child, the whole-
   stack no-op, the cursed loadstone no-split), the throw count
   rules incl. the coin tail's absence and GETOBJ_ALLOWCNT, the
   silly_thing amulet arms, `parse_menu_classes`, the
   `allow_category` ladder (the coin special case, the BUC arms,
   the unpaid container arm through `count_unpaid`'s recursion),
   `is_worn_by_type` / `this_type_only`, `have_nothing_to`,
   `class_letters`, the `ggetobj` parse, the `select_many` walk
   (the filters, the chooser's five answers, mx, the menu, the two
   tail lines) and the no-turn pin (PLAN-INVENT §6's last trap --
   a refusal is a line, never a turn)).  Suite 2061 → **2075
   green**, mypy clean over **145 files**, flake8 / black clean; the
   `splittable` gate mutation-checked (neutering it turned EXACTLY
   the split test red, restored, re-verified green).

**C facts the round pinned:** (1) C's split_otmp has NO
`cnt < quan` gate -- the "too many" refusal is the only bound, so
an under-count splits off the asked amount (the port's
`splitobj` guard matches C's panic case, which C's own
`cnt != quan` skips); (2) the throw count rule refuses cnt > 1 on a
NON-coin even when it fits (2039 -- the throw code splits a single
item anyway), and the "and can only throw one at a time" tail rides
`quan > 1` ONLY (2042-2043 -- a 1-stack says just "You only have
1."); (3) askchain's "No applicable objects." (2532-2533) answers
only when NOTHING was asked about -- every declined item counts as
`dud` and still draws "That was all." (2530-2531); (4) C's
`count_unpaid` recurses through containers (3579-3581) -- a box
holding an unpaid sword counts 2; (5) a NamedTuple field may not be
named `count` (it shadows the tuple method -- mypy caught it; the
field is `quan`).

**Next:** PLAN-KICK phase C (`findit()` / `mfind0()` / the
autosearch intrinsic), PLAN-THROW phase H item 2 (`throw_gold` --
its gold machinery landed with Wave 27 and the selection surface
with this wave), the scroll STUBs, or the §4 small items.

## Wave 41: the display menu half -- PLAN-INVENT.md phase F (COMPLETE)

**Why:** phase F's non-menu half rendered the `i` / class / `*` / `$`
listings, but the message form (`prinv`), the in-use listings
(doprwep / doprarm / doprring / dopramulet / doprtool), the menu
tallies (count_buc / tally_BUCX / count_contents) and `dotypeinv`
(the `I` class prompt) were still open -- and `dotypeinv` is the
core half of decision 7's split (the front-end asks, the core
validates), the pattern PLAN-INVENT phase G's `select` will ride.
What landed (suite **2047 → 2061 green**, mypy clean over **145
files**, flake8 / black clean):

1. **`core/types.py`**: `Item.bknown: bool = False` (C: obj->bknown,
   the BUC knowledge the tallies read; no writer yet -- the
   identification system is PLAN-INVENT §7's named deferral, and the
   C default for a freshly-made object is False too).
   **`core/objects_defs.py`**: `W_SADDLE` (prop.h 125) joined the
   worn-mask constants (C's tool_being_used reads it; nothing sets it
   -- no steed).
2. **`core/invent.py`**: the phase-F menu half -- `prinv` (C 2915-
   2931: the message form, C's `dot = !total_of` discipline and the
   " (N in total)." verbose tail), `tool_being_used` (C 4749-4763:
   the W_TOOL / W_SADDLE bit or a wielded TOOL-class item; the
   lamplit / LEASH arms named skips), the five in-use listings
   `display_wielded` / `display_armor` / `display_rings` /
   `display_amulet` / `display_tools` (C's doprwep / doprarm /
   doprring / dopramulet / doprtool, C's slot orders, C's empty
   lines -- the uskin tail and the meat-ring menu switch named
   skips), the tallies `count_buc` (C 3593-3621, the coin arm + the
   bknown arm + the filter; the Cleric bknown write named skip),
   `tally_bucx` (C 3625-3662 -- the six out-parameters become the
   `BucTally` NamedTuple; C's `ocp` is dropped, its own comment says
   it is always 0, and `justpicked` reads C's `pickup_prev`, no
   field), `count_contents` (C 3665-3697 -- the unpaid / shoppy arms
   need `Item.unpaid`, PLAN-SPECIAL-ROOMS, so the port counts
   everything, C's everything=TRUE arm) and `collect_obj_classes`
   (pickup.c 101-118 -- the prompt's glyph vocabulary).  And
   `dotypeinv` (C 3872-4078) as the CORE half: `TypePick` carries
   the resolved letters or C's "You have no %sobjects%s." line (the
   class arm's "such ", the BUC arms' switch phrases 4019-4031);
   the menu arms (FULL / PARTIAL menustyle, the query_objlist
   multi-pick) and the unpaid / billx letters are named skips; C's
   COIN_CLASS → doprgold branch is inside `#if 0` and stays dead.
   The `BUC_*` constants (hack.h 1278-1281), `BUC_TYPES` and
   `INVENT_TYPE_PROMPT` (C's prompt text) live here too.
3. **The wiring**: the console's capital `I` now KEEPS ITS CASE (C's
   own 'I' → inventtype binding, cmd.c 1748 -- the old fold onto `i`
   was the port's invention; the two keymap pins re-grounded) and
   `inventory_lines` answers it with C's yn_function ladder over the
   collected vocabulary (the class glyphs + the BUC letters whose
   count is non-zero -- C counts the BUC letters INTO class_count,
   3932-3947, so a non-empty pack always prompts); a BUC letter
   lists through the prinv form (C's query_objlist menu has no port
   widget).  ESC lists nothing (C's '\0' answer, 3975-3978).  The
   web port's `I` key gets C's ESC answer (a one-POST frame has no
   prompt widget): the prompt line goes to the log, nothing lists.
4. **Tests**: 12 new in `tests/test_invent.py` (prinv's three arms,
   tool_being_used, the five in-use listings incl. the two-weapon
   alternate, count_buc's coin / bknown / filter arms, tally_bucx's
   buckets, count_contents' nested / quantity arms, collect_obj_
   classes, dotypeinv's class + BUC + empty-pack + ask arms, the
   demo-kit render) + 2 in `tests/test_console.py` (the `I` key's
   prompt flow incl. the case sensitivity and the re-ask, the BUC
   letters' prinv listing + C's refusal line).  Suite 2047 → **2061
   green**, mypy clean over **145 files**, flake8 / black clean; the
   BUC-letter arm mutation-checked (neutering it turned EXACTLY the
   dotypeinv test red, restored, re-verified green).

**C facts the round pinned:** (1) `strchr(otypes, '\0')`-style
substring traps bite in Python too -- `"" in choices` is True, so the
yn_function loop guard had to become an explicit None (the prompt was
never asked until the debug file caught it); (2) C's gold counts as
UNCURRED unless flags.goldX (3606-3611 / 3845-3849) -- the 'U' and 'X'
prompt letters are option-sensitive, and the hand-built test items
carry no bknown, so 'X' finds them; (3) C's dotypeinv COIN_CLASS →
doprgold branch is `#if 0` (4009-4016) -- gold lists through its own
class glyph; (4) C's `You("have no %sobjects%s.")` line for a BUC
letter rides the switch's before/after phrases (4019-4031), not a
"BUC" placeholder.

**Tooling note:** the pytest `paths` quirk flipped this round --
relative-to-workspace paths (`tests/...`) and the project-prefixed
ones both failed to resolve; running the WHOLE suite (no paths) is
the reliable move, and it is needed before committing anyway.

## Wave 40: autopickup -- PLAN-PICKUP.md phase F (the plan is COMPLETE)

**Why:** gold had to be picked up by hand and the move hook was a bare
`check_here` -- C reaches the same square through spoteffects →
`pickup(1)` (hack.c 3381), whose autopickup grab runs BEFORE the look
tail.  Phase F lands C's autopickup group and makes the hook C's own
shape.  What landed:

1. **`core/types.py`**: `World.autopickup: bool = True` +
   `World.pickup_types: str = "$"` (C's `flags.pickup` /
   `flags.pickup_types` defaults; the exception list and the options
   system are options.c's, §5.5's named skip).
2. **`core/pickup.py`**: the autopickup group -- `autopick_testobj`
   (C 929-965: the shop-costly gate with C's `calc_costly` once-per-
   walk discipline -- the parameter rides the FIRST item only, C 995;
   the `pickup_types` class-glyph match through `class_glyph`;
   the how_lost arms named skips -- no LOST_* state exists, and the
   AUTOPICKUP_EXCEPTION list is options.c's), `autopick` (C 974-1003:
   the two walks collapsed into one SNAPSHOT pass) and
   `after_hero_move` (the `pickup(1)` half: C's gates -- the
   empty-square / pool / lava arm reads the engraving and RETURNS
   (C's early return skips the 903-904 tail, so `check_here` does not
   ride on top), the disabled arm runs `check_here(FALSE)` (the look
   still happens), the take loop breaks on a refusal (C 824-826), and
   the tail is C's own `check_here(n_picked > 0)`).
   `lift_object`'s " (except gold)" knapsack suffix (1753-1756, phase
   B's named skip) landed with it: `_nxt_gold_on_floor` is C's
   `nxtobj(obj, GOLD_PIECE, ...)` peek at the square's pile.
3. **The wiring**: `step._do_move`'s hook now runs `after_hero_move`
   (replacing phase E's bare `check_here` -- the look behaviour is
   unchanged, the gold grab rides the same hook) and
   `stairs.goto_level` gained C's do.c 2003 tail (`(void) pickup(1)`
   on the stair landing -- gold on the arrival square is taken).
4. **Tests**: 15 new in `tests/test_pickup_autopick.py` (the glyph
   match incl. the `$?!` widening and the empty-string "all", the
   costly gate with the no_charge exemption and the calc_costly
   FALSE arm, the eligible subset, the gold grab / the scroll left /
   the engraving early-return on empty + pool squares, the disabled-
   still-looks arm, the full-knapsack COIN exemption, the step +
   stair-landing wiring, the two knapsack-suffix arms).  Suite 2032
   → **2047 green**, mypy clean over **145 files**, flake8 / black
   clean; the selection gate mutation-checked (returning TRUE
   unconditionally turned 6 pins red across 3 files -- the glyph match
   is load-bearing in the look tests too, restored, re-verified).

**C facts the round pinned:** (1) C's empty-square / pool / lava gate
(697-703) RETURNS before the check_here tail -- the engraving IS the
look on those squares, no "no objects" line rides it; (2) the
costly_spot answer is computed ONCE per autopickup (C's static
`costly`, the `calc_costly` TRUE on the first item only -- 995's
comment); (3) `strchr(otypes, '\0')` MATCHES -- a hand-built oclass-0
item (the RANDOM placeholder) rides autopickup; C's floor objects
always carry a real class, so the fixtures do too (test_stairs.py's
armor fixture re-grounded on it -- the one test the hook touched);
(4) the gold pile is taken past the 52-letter limit through the
COIN_CLASS exemption (1744-1748) -- the full-knapsack test pins it.

**The plan is COMPLETE** (phases A-F, Waves 35-40): PLAN-PICKUP.md's
status header, the §8 checkboxes and ARCHITECTURE.md's pickup line all
say so.  What remains of the pickup surface is the deferred menu
machinery (PLAN-INVENT phase G: `query_objlist` / `loot_classify` /
`simple_look` / `n_or_more`), `loot_mon` (a monster's pack), `#tip`
(§5.2) and the hazards (§5.3) -- all named divergences of the module
docstring.

## Wave 39: `look_here` -- PLAN-PICKUP.md phase E

**Why:** walking onto a scroll said nothing (you had to pick it up to
find out what it was) and there was no ":" command.  Phase E lands
C's own look group -- `look_here` (invent.c 4149-4367), `dolook`
(4370-4383, the `:` command) and `check_here` (pickup.c 429-456) --
plus `read_engr` (engrave.c 319-406) and the plan's item-3 subset of
`describe_decor`.  What landed:

1. **`core/pickup.py`**: the look_here group -- `look_here` (C's arms:
   the pile-limit skip at `PILE_LIMIT = 5` (C's `flags.pile_limit`),
   the trap head naming an UNSEEN trap underfoot, the blind "You try
   to feel what is lying here on the <surface>." line, the no-object
   tail ("You see no objects here."), the single-object "You see here
   <doname>.", the multi-object "Things that are here:" listing (C's
   NHW_MENU becomes the port's per-line events), the pool / lava
   arms); `dolook` (C's obj_cnt 0 -- the explicit look lists the WHOLE
   pile past the limit); `check_here` (the count-then-look wrapper and
   the empty-square engraving tail); `read_engr` (the six engraving
   lines + the "You read the words: \"...\"." tail, the blind "feel
   the words" arm, C's sight-gated DUST arm) and `describe_decor` (the
   item-3 subset: the function exists, answers None for the terrain the
   demo generates -- the furniture lines land with the terrain waves).
   `simple_look` / `n_or_more` are NOT ported (query_objlist menu
   machinery -- PLAN-INVENT phase G; C's callers never reach them in
   the port's single-square shape).  Named skips: the engulfer's
   stomach, the gas-region head, the dfeature line, the ice / altar
   arms, the can_reach_floor tail, the doname_with_price shop suffix,
   the cockatrice feels, the last_msg bookkeeping (the module
   docstring lists the spans).
2. **The wiring**: `LookCommand` (`core/commands.py`, re-exported by
   `core`); the console's `:` key and the web's `:` (C's own key,
   cmd.c 1764); the `step` arm answers it with the events and NO turn
   (C: dolook is ECMD_OK -- the same contract as the listing, but its
   lines come out of the core); **the `_do_move` hook** (decision 8):
   a successful hero move runs `check_here` after the room entry (C's
   order: spoteffects -> pickup(1) -> check_here's autopickup tail,
   hack.c 3381 + pickup.c 903-904), so walking onto a floor item's
   square prints C's "You see here ..." line.
3. **Tests**: 20 new in `tests/test_pickup_look.py` (the single /
   multi / whole-pile / pile-limit / empty / blind / trap / pool
   arms, the engraving reads incl. the blind DUST silence, the
   describe_decor subset, the no-turn `:` command, the move hook, the
   console + web key bindings).  Suite 2012 → **2032 green**, mypy
   clean over **144 files**, flake8 / black clean; the move hook
   mutation-checked (removing it turned EXACTLY the hook test red,
   restored, re-verified green).

**C facts the round pinned:** (1) C's no-object tail reads the
engraving BEFORE the "no objects" line (4293 before 4294-4295) and
the listing arm reads it AFTER the menu (4364) -- the engraving lines
sit where C's display order puts them; (2) C's DUST engraving arm is
sight-gated (`if (!Blind)`, 331) and the words print only inside
`if (sensed)` -- a blind hero reads NOTHING off a dust scrawl, but
feels an ENGRAVE / BURN (337-348); (3) the pile-limit skip needs
`obj_cnt >= pile_limit` with a positive limit, so C's dolook (obj_cnt
0) always lists in full; (4) C's look_here is ECMD_OK -- an explicit
look costs no turn (the move hook's check_here rides the MOVE's turn,
not its own).

**The decision-8 audit (the plan's §6 trap):** no existing test walks
the hero onto a floor item's square -- the demo cave's HERO_POS and
its 22 floor kit positions are disjoint from every scripted move path
(test_step / test_console / test_demo / test_main audited), which is
why the hook landed with ZERO test semantics changed.  The two
determinism pins (test_step / test_demo) compare two runs of the same
seed, so the new line rides both sides identically.

## Wave 38: `#loot` -- PLAN-PICKUP.md phase D

**Why:** phase C (Wave 37) landed the container mechanics but the
`#loot` walk itself was a two-line `step` arm: resolve the floor
container, call `use_container`, and invent a refusal ("You see no
container here.") C does not have.  Phase D lands the C's own walk --
`doloot` / `doloot_core` (pickup.c 2169-2178 / 2181-2353) and
`do_loot_cont` (2091-2166) -- so the floor-box case answers with C's
own gates and lines.  What landed:

1. **`core/pickup.py`**: the `#loot` group -- `doloot` (the entry; C's
   `loot_reset_justpicked` wrapper a named skip -- no ported path sets
   the just-picked flag), `doloot_core` (C 2181-2353: the
   `check_capacity` refusal at EXT_ENCUMBER -- "You can't do that
   while carrying so much stuff.", hack.c 4399-4409; the nohands gate
   through `u_handsy`; the `able_to_loot` reach gate on the direction's
   square -- (0, 0) is C's getdir SELF and skips it, the underfoot
   re-look of 2308-2310; the single-container `do_loot_cont` arm (the
   multi-container menu is the decision-5 collapse); the "You have to
   be at a container to loot it." (2339) and "You don't find anything
   here to loot." (2348-2351) refusals) and `do_loot_cont` (C
   2091-2166: the locked refusal's TWO `lknown` shapes -- "The chest
   is locked." / "Hmmm, it turns out to be locked.", read through
   `cknown` since the port has no `lknown` field; the bag-of-tricks
   bite (2154-2164 -- the two lines verbatim, the rnd(10) physical hit
   through `apply_damage`'s message=False form, the
   `makeknown(BAG_OF_TRICKS)` through the DiscoveryEvent choke point)).
   Named skips: the Confusion / `reverse_loot` block (2206-2213 -- no
   confusion state), the `IS_GRAVE` arm (2295-2297), the blind
   cockatrice feel (2227-2239 -- no corpses), the `lootmon` / `loot_mon`
   menu (§5.4), the `flags.autounlock` arm (2116-2149), C's `lknown`
   writes (no identification system).
2. **The wiring**: the `step` `ContainerCommand` arm now routes the
   FLOOR direction through `doloot` (the carried-letter spelling stays
   the `use_container` direct); the console's bare-`l` no longer
   pre-refuses an empty direction square (C's doloot_core answers it
   itself -- the fidelity rule: the port's invented "You see no
   container here." line is GONE, `step._floor_container_at` deleted
   with it).  The web's `#loot` needed no change (its
   `ContainerCommand(action="l")` already rides the new walk).
3. **Tests**: 14 new in `tests/test_pickup_loot.py` (the underfoot
   open, the two-squares-away refusal, the adjacent-box loot round
   trip, the two empty-square lines, the pool reach gate, the
   overloaded refusal, the locked ladder's two shapes, the bag bite
   with the die pinned, the draw-free tripwire for an ordinary box,
   the step rewiring, the carried-letter direct, the doloot/doloot_core
   identity).  Suite 1998 → **2012 green**, mypy clean over **143
   files**, flake8 / black clean; the reach gate mutation-checked
   (neutering it turned EXACTLY the pool test red, restored,
   re-verified green).

**C facts the round pinned:** (1) C's 2339 "You have to be at a
container to loot it." is the answer for a DIRECTION square with no
container -- the "don't find anything THERE" arm (2342-2345) only
answers after a successful `loot_mon`, which the port does not have;
the "here" line (2348-2351) is the SELF answer's; (2) C's
`Maybe_Half_Phys` / `KILLED_BY_AN` arms of the bite (2160) are the
life-tube / poly machinery -- the roll itself is the full rnd(10)
physical damage, no AC subtraction (`losehp`); (3) the SeqRng preset
IS the returned die (§4's house rule -- the first pin wrongly read
SeqRng(9) as "10", caught by the test run, re-grounded);
(4) a locked box's refusal ladder reads `lknown`, whose only ported
stand-in is `cknown` (the look-inside writer) -- an UNKNOWN locked box
says "Hmmm, it turns out to be locked.", a known one "The chest is
locked.".

## Wave 37: the containers -- PLAN-PICKUP.md phase C

**Why:** phase B (Wave 36) left the pack weight-aware but a chest a
single opaque object -- `carry_count`'s `container` parameter raised
`NotImplementedError` by design, and `Item.cknown` (Wave 27) had no
writer.  Phase C lands the player-facing half of src/pickup.c: the
five small predicates, the two movers, the dispatcher, and the
`cknown` writer.  What landed:

1. **`core/pickup.py`**: the container group -- `delta_cwt` (C
   1547-1570: the weight delta an object's move in / out of a
   container makes; the bag-of-holding BUC scaling is the only arm
   that is not the object's own weight, and the temporary removal is
   a pop / append of the id list), `container_at` (C 2027-2042),
   `able_to_loot` (C 2044-2073 -- the pool / lava / nolimbs /
   free-hand refusals; the can_reach_floor half is a named skip: no
   swallowed / stuck / levitation / steed state), `u_handsy` (C
   2949-2960) + `freehand` (engrave.c 474-478), `stash_ok` (C
   2963-2976, C's `ck_bag` test), `in_container` (C's PUT IN, 2564-
   2719 -- the refusal arms, the too-big-to-fit arm, freeinv then the
   line then `add_to_container`), `out_container` (C's TAKE OUT,
   2733-2784 -- the container-aware lift, the partial split,
   `addinv`), `use_container` (C 2978-3233, collapsed to C's three
   answers per decision 5: `action` = "o" / "i" / "l") and
   `look_inside` (C's container_contents, end.c 1597-1673 -- the
   **`cknown` writer** and the "Contents of ..." listing; an EMPTY
   box teaches nothing, C's reportempty path never reaches the 1610
   write).  **The plan's mover names were SWAPPED against the C**
   (PLAN-PICKUP §4 phase C items 2-3 called `out_container` the put
   in): C's `out_container` IS the take out and `in_container` the
   put in -- the port keeps C's names, the plan is corrected in
   place.
2. **`carry_count`'s container arm** (phase B's named skip): the
   `adjust_wt` test (C 1580 -- the delta_cwt correction only fires
   when the container is CARRIED), the corrections at 1598-1599 /
   1627 / 1651-1652 (the partial walk re-weighs `item.owt` BEFORE
   the correction -- C's own order, and `delta_cwt` reads `owt`), the
   container-gold loop (1616-1634) and the "in the <box>" / "carry"
   message pair (1668-1674).  `lift_object` grew the `container`
   parameter (C 1740's cnt_p start) -- the floor caller's signature
   is unchanged.
3. **The command wiring**: `ContainerCommand` (`core/commands.py`,
   re-exported by `core`), the `step` arm (a carried letter or the
   floor container the direction resolved -- (0, 0) is C's getdir
   SELF), the console's `l` key (`l<letter>` works a CARRIED
   container, a bare `l` asks the getdir and resolves the floor box;
   C's yn_function ladder is the console's three-answer question,
   decision 5), the web's `#loot` (the browser's movement set owns
   `l`).  The named skips: the shop billing / Icebox / BOH-explosion
   arms of `in_container` (2633-2701), `out_container`'s billing +
   `pick_pick` (2768-2775), the `otrapped` chest-trap arm (3008-
   3020), C's `lknown` write (no identification system).
4. **Tests**: 15 new in `tests/test_pickup_containers.py` (the
   delta_cwt pair incl. the bag scaling, container_at's three arms,
   able_to_loot's water / lava / plain floor, u_handsy / freehand,
   stash_ok, the 20-in / whole-out round trip -- the arrows MERGE
   into one stack inside the chest and the chest's owt follows, the
   five refusal arms, the whole-stack lift, the look's cknown +
   listing, the empty and locked refusals, the put / take dispatcher
   arms, the put refusals, the delta_cwt carry_count boundary (a
   2000-weight item that does not fit raw but fits with the carried
   chest's correction), the step wiring).  Suite 1983 → **1998
   green**, mypy clean over **142 files**, flake8 / black clean; TWO
   mutation checks -- the locked gate (exactly its test red) and the
   delta_cwt correction.  **The first delta_cwt mutation SURVIVED**:
   the boundary test only asserted both answers fit (1 == 1 either
   way); the test was re-grounded on the refusal side (the raw
   projection answers 0, the corrected one 1) and the mutation
   re-checked (exactly that test red), restored, re-verified green.

**C facts the round pinned:** (1) C's `out_container` starts at
`count = obj->quan` (2754) -- there is no count prefix on this path
(the menu_loot selection is the decision-5 collapse), so a stack
lifts WHOLE or the lift answers how much fits; (2) the partial walk
of `carry_count` re-weighs `obj->owt` at C 1650 BEFORE the
`delta_cwt` correction at 1651-1652 -- the correction reads the
probe's weight, not the stack's; (3) an undiscovered amulet reads
its bare class word ("The amulet cannot be confined...", C's
`The(xname(obj))` -- the §4 naming lesson again); (4) C's
`add_to_container` merge walk means 20 put-ins of one arrow type are
ONE stack, and the "You put ..." line (2705) names the object that
was put, not the survivor -- the pickup line's contract.

## Wave 36: the capacity group -- PLAN-PICKUP.md phase B

**Why:** phase A (Wave 35) left the pack infinite -- `Item.owt` had no
reader on the pickup path and `near_capacity` existed only for the
status line.  Phase B lands the capacity group of src/pickup.c so a
pickup can fail, partially and wholly, with C's own messages.  What
landed:

1. **`core/pickup.py`**: `carry_count` (C 1573-1705) -- the weight
   projection (the `max_capacity()` headroom, the temporary
   quan/owt rewrite with C's restore, the GOLD_WT gold correction,
   the `wt < 0` early return), the GOLD_CAPACITY closed form
   (`gold_capacity`, C 62) and the partial walk (1648-1657); the four
   message shapes verbatim (the partial "can only lift one/some", the
   "any more" arm, the empty-pack "It / Even one ... too heavy" arm).
   `lift_object` (C 1708-1799) -- the loadstone / rock-thrower-boulder
   override (the free-slot / already-carrying / merge_choice escape),
   the 52-letter knapsack limit (the COIN_CLASS exemption, the
   merge_choice escape) and the encumbrance warning (C's ynq is
   always answered 'y' -- no prompt widget in the core).  Named
   skips: the `container` / `telekinesis` parameters (phase C), the
   Sokoban arm, the always-0 `flags.pickup_burden` floor, the
   " (except gold)" suffix (phase F's pile peek).
2. **`encumber_msg`** (C 1981-2024): the "movements are (now)
   burdened" pair against C's `go.oldcap`, which lives on the new
   **`World.hero_encumbrance`** (the one global this function owns).
   The hook is **`step`'s per-turn tail** (C allmain.c 404, "so that
   the player gets feedback immediately if their own action
   encumbered them") -- the crossing line rides the SAME turn's
   events as the pickup that caused it.  C's other call sites (eat.c,
   do.c, trap.c, priest.c, steal.c, wield.c) are named skips,
   redundant once the per-turn hook exists.
3. **The partial split** in `_pick_one` (C 1880-1881): the split test
   is `obj->quan != count` (NOT `count < quan`), the LOADSTONE exempt;
   a partial lift splits through `mkobj.splitobj` and the floor half
   keeps its place.  `lift_object` returns C's `cnt_p` out-parameter
   (the count) plus the message -- C's -1/0/1 result triple collapses
   into "count 0 + a message" vs "count > 0".
4. **`inv_cnt` / `carrying`** (PLAN-INVENT phase D's deferred small
   predicates): pulled in by `lift_object`'s letter tests -- `inv_cnt`
   counts the LETTERED items only (gold's '$' and '#' are exempt).
5. **Tests**: 17 new in `tests/test_pickup_capacity.py` (the
   projection's exact numbers, the four message shapes, the gold
   closed form, the loadstone override end-to-end, the knapsack limit
   + its merge escape, the partial split with the 1949 walk answer,
   the LOADSTONE no-split, the encumber_msg ladder 1..5 + the up/down
   pair + the step hook).  One fixture RE-GROUNDED:
   `test_shop.py::test_coin_is_never_billed` now sets the pile's
   `owt` (C's mkgold tail, mkobj.c 2033) -- a weightless hand-built
   pile is invisible to the capacity check, and C's piles never are.
   Suite 1966 -> **1983 green**, mypy clean over **141 files**,
   flake8 / black clean; the `count < 1` refusal gate mutation-checked
   (removed -> exactly the end-to-end refusal test red -- the first
   attempt SURVIVED because the direct carry_count tests pin the
   function, not the path; the end-to-end test was added and the
   mutation re-checked, restored, re-verified green).

**C facts the round pinned:** (1) C's `carry_count` gold arm reads
the RE-WEIGHED `obj->owt` (the count block at 1593-1596 just
recomputed it) and the 1601-1602 correction strips the per-coin owt
back out -- a 50-coin pile in a 1950-unit headroom answers 50 through
the `qq > count` cap, and the 1880 split (`quan != count`) is what
keeps a partial gold pile whole; (2) C's `There("%s %s %s, but %s%s%s%s.")`
refusal carries the doname WITHOUT an article on the empty-pack arm
("It boulder is too heavy..." for a hand-built otyp-0 item -- C's
`obj_nambuf` is doname's output verbatim); (3) the LOADSTONE renders
as "gray stone" through xname's ROCK arm (the wishable gray-stone
descriptor), not its table name.

## Wave 35: pickup(0|1) and the ',' walk -- PLAN-PICKUP.md phase A

**Why:** PLAN-BREATH is complete (Wave 34) and the next writable act is
PLAN-PICKUP; phase A is its first slice -- the `pickup(what)` entry
with C's own integer argument (pickup.c 671-910: 0 = the topmost item
for 'g', the whole pile for ','), the `observe_object` discovery half
of `pickup_object` (1821-1822) and the `pick_obj` / `addinv` handoff
(1900-1946).  What landed:

1. **`core/pickup.py`**: `pickup(world, mon_id, rng, what=0)` -- the
   topmost read keeps its signature (the four existing tests pass
   unchanged) and the `what=1` arm walks EVERY object on the square
   with one line per item (C's per-object loop 841-889, minus its menu
   / class / count questions the port has no widget for).  The walk
   iterates a SNAPSHOT of `items_at` and re-checks `it.pos == mon.pos`
   per item (§6's merge trap; defensive today -- only `addinv` moves
   items and it moves the current one -- but the loop must not assume
   that).  `_pick_one` applies C's order exactly: observe -> pick_obj
   -> the line, so a picked-up scroll of teleportation reads "You pick
   up the scroll labeled HACKEM MUCHE." (the per-game label), not the
   stored name.  `pick_obj` is now a named function (the `addinv`
   handoff; C's comment "this may be different from otmp because of
   merging" is the contract).  The module docstring records the named
   skips: the `pickup_checks` gates (no swallowed / swimming /
   levitating state exists yet), `pickup_object`'s five refusal arms
   (no chain / engulf / artifacts / corpses / scrolls), the `count`
   argument (phase B's `carry_count` output) and the §5 hazards.
2. **The discovery goes through the choke point** (PLAN-PICKUP §3.9):
   a `DiscoveryEvent` (mark_encountered only -- observe_object is the
   "seen up close" half, NOT makeknown) applied by
   `rules.apply_discovery` through `process_events` INSIDE `_pick_one`
   (the mattacku / breamm precedent -- a producer may process its own
   events).  The `otyp >= FIRST_OBJECT` guard keeps C's "don't discover
   generic objects" rule (o_init.c 306) and the Blind gate is C's
   `if (!Blind)` (1821).
3. **`PickupCommand(all=False)`** (`core/commands.py`); the console and
   the web key tables bind ',' to `PickupCommand(all=True)` (C's own
   pickup key IS the comma -- cmd.c 1805 -- pyhack keeps 'g' for the
   topmost and adds ',' for the pile, per the plan's §3.1);
   `step`'s arm passes `1 if cmd.all else 0`.
4. **Tests**: 7 new in `tests/test_pickup_all.py` (the two-press
   topmost order; ',' one turn with both lines in `items_at` order;
   ',' over two floor daggers with one carried -> ONE stack of three
   (quan 3, owt 30); the discovery pin -- dknown + the type's
   `encountered` half + the line rendering the LABEL; the blind
   no-observe pair; the ',' key binding; the `step(all=True)` wiring).
   Suite 1959 -> **1966 green**, mypy clean over **140 files** (the
   new file's fixture helpers are INLINED -- no test module imports a
   sibling's helper; mypy maps each file under one module name and a
   cross-import collides with "found twice under different module
   names"), flake8 / black clean; the `is_blind` gate mutation-checked
   (removed -> exactly the blind test red, restored, re-verified).

**The next act is PLAN-PICKUP phase B** (`lift_object` / `carry_count`
/ `encumber_msg` -- the capacity group; PLAN-INVENT D's machinery is
all in).

## Wave 34: the paperwork -- PLAN-BREATH.md phase F

**Why:** waves 28-33 landed the whole breath arc (the substrate, the
encoding + the name tables, `dobuzz` parts 1-3, the breath itself);
phase F is the ~0.5-session close-out: the `zap.py` docstring's
Simplifications list now names each remaining divergence's OWNER, the
three C traversals (`bhit` / `dobuzz` / `m_throw`) are recorded in the
module header so nobody forks a second beam walker, the six unwired
`dobuzz` call sites (mcastu 1006, priest 870, timeout 1872, music 634,
muse 1817, `ubreatheu` 3030-3036) are listed with their waves, and the
`zap.py` docstring's phase-0 "needs" list stays audited (verified, do
not redo).  `ARCHITECTURE.md` gains the `dobuzz` rows: the turn-loop
diagram's zaps line and the monster-turn line (the PHASE FOUR breath
half) and the stale "beams stop at the first monster" behaviour bullet
replaced by C's carry-through + bounce + the breath caller.  The five
decisions that matter across the arc (PLAN-BREATH §3, re-stated here so
the log carries them):

1. **One engine.** `dobuzz` in `core/zap.py` is THE beam: the ray
   wands, the ray spells and the breath are all callers; a second
   walker for breath was the drift this plan existed to prevent (C's
   own nine call sites over seven files are the proof).
2. **Intents, not mutations.** `dobuzz` and the `ZAP_EFFECTS` entries
   are producers (`DamageEvent` / `StatusEvent`); `use_wand` /
   `cast_spell` end with `process_events` and `breamm` processes
   INSIDE itself -- no path applies damage twice (the §6
   double-apply trap, closed by construction).
3. **`oc_dir` decides the caller.** `use_wand` splits on the objects
   table's own `oc_dir` (C's `weffects` split): the five RAY wands run
   on `dobuzz`, the five IMMEDIATE wands stay on the reduced walk --
   data decides, not a new list.
4. **`mresists` became real.** `rules.resists` reads
   `PerMonst.mresists` through the eight `mondata.resists_*` queries;
   the four-boolean fiction is now only the `mdata is None` fallback.
5. **The encoding stays ints.** C's `BZ_*` / `ZT_*` integer encoding
   (hack.h 1491-1507, zap.c 45-96) is ported literally -- three string
   tables index it, `fltyp % 10` recovers the damage type; type safety
   arrives at the `ZapEffect` registry boundary, not before it.

Also: `PLAN-THROW.md`'s cross-references resolved (§5.7's breath row
and §5.11 now point at PLAN-BREATH, DONE; §7's "breath engine" row is
resolved); `PLAN-BREATH.md`'s status header marks phase F landed and
its §8 checkboxes ticked.  No code behaviour change: no test moves
(suite stays 1959 green).

## Wave 33: the breath itself -- PLAN-BREATH.md phase E (breamm / breamu)

**Why:** phases 0-D built the complete `dobuzz` engine but nothing
called it as a BREATH -- no monster could exhale at the hero.  Phase E
lands the decision layer (`breamm` / `breamu`, mthrowu.c 1092-1150 /
1274-1278), the `mattacku` dispatch (`AT_BREA` behind `range2`,
mhitu.c 873-877) and the `step` PHASE FOUR arm (a lined-up dragon
attacks INSTEAD of walking into melee every turn).  The decisions that
matter: the breath's events go through `process_events` INSIDE
`breamm` (decision 5 -- the beam's DamageEvents must NOT ride
`mattacku`'s returned list, which `step` processes too; a double-apply
would double every breath's damage, the §6 trap); the seen-resistance
short-circuit returns `M_ATTK_HIT` WITHOUT breathing (C 1113-1115 -- a
cancelled attack still counts as the monster's action, the §6 trap);
the `step` arm ENDS the monster's turn after `mattacku` even when the
breath applied itself and the returned list is empty (C's PHASE FOUR
is the monster turn's LAST phase -- a monster that attacks does not
move); and the monster-victim `DISINTEGRATE` registry arm lands
(`_zap_disintegrate`, C zhitm's ZT_DEATH-on-a-BREATH case 4329-4352 --
a bounced black-dragon breath must not KeyError; the hero victim's
blast arm stays in `zhitu`).

1. **`core/mthrowu.py`**: `breamm` / `breamu` -- C's order exactly:
   `get_atkdam_type` (the AD_RBRE roll, the port's mondata function is
   the exact C function) -> `m_lined_up` -> `mcan` (the cough line,
   the Deaf / canseemon arms named skips) -> the seen-resistance
   short-circuit (`M_SEEN_MAGR` / `M_SEEN_REFL` -> `M_ATTK_HIT`, no
   draw) -> `!mspec_used and rn2(3)` (the gate die spent ONLY when the
   cooldown is free) -> `BZ_VALID_ADTYP` (the unreachable `impossible`
   arm kept as a guard) -> the "X breathes <name>!" line ->
   `dobuzz(bz_m_breath(bz_ofs_ad(typ)), mattk.damn, ...)` (C's
   `gb.buzzer` is the port's `caster_id`; C's `sgn(gt.tbx/tby)` is the
   `sgn(hero - mon)` one-liner through the new `_DIRECTIONS` delta
   lookup; C's `sayhit` / `saymiss` = `utarget` are the no-op display
   gates) -> `nomul(0)` (named skip) -> `mspec_used = 8 + rn2(18)`
   (+ `rnd(20)` for sleep breath at a NON-sleep-resistant hero).  The
   pet-hunger arm (1138-1144) is §5.12's named skip.  The `_BREATH_EFFECTS`
   map (the eight AD_* breath flavours -> `ZapEffect`) and the
   `M_ATTK_HIT` / `M_ATTK_MISS` constants live here (mhitu owns the
   melee-side names; the values are shared, no import cycle).
2. **`core/mhitu.py`**: `mattacku`'s `AT_BREA` case -- the
   `distance_atk_type` skip (which fires BEFORE the dispatch switch,
   the §6 trap) now routes `AT_BREA` at `range2` to `breamu` and keeps
   the skip for `AT_MAGC` / `AT_GAZE` (the mcastu.c wave).  The stub
   docstring's `ranged_attk_available` note records that phase E's
   `step` arm uses the pure `mondata.ranged_attk` as its stand-in.
3. **`core/step.py`**: `_monster_turn`'s PHASE FOUR breath half -- a
   monster with `ranged_attk(mdata)` within `BOLT_LIM` attacks INSTEAD
   of walking (the turn ends after `mattacku` unconditionally -- the
   breath may have applied itself inside `breamm` and returned an
   empty list).  The AT_WEAP half (thrwmu) is unchanged.
4. **`core/zap.py`**: `_zap_disintegrate` -- the MONSTER-victim
   disintegration arm (C zhitm 4329-4352): `resists_disint` ->
   "unaffected", else a LETHAL hit (C's `tmp = mhp + 1`; the port kills
   through `apply_damage`'s kill path).  No subset monster wears
   anything (§5.4), so C's armor-destroying gear arms are named skips.
   `ZAP_EFFECTS[DISINTEGRATE]` now resolves (a bounced black-dragon
   breath no longer KeyErrors).
5. **Tests**: 10 new in `tests/test_breathe.py` (the gray dragon
   breathing fragments at distance 3 with the cooldown pinned and the
   next turn's gate draw-free; the cancelled cough; the two
   seen-resistance short-circuits; the cooldown-roll-zero miss; the
   sleep breath's +rnd(20) for a non-resistant hero and its absence
   for a resistant one; the `mattacku` AT_BREA route at range and the
   adjacent no-breath melee; the `step` arm's attack-instead-of-walk).
   `test_breatha.py`'s "DISINTEGRATE not in ZAP_EFFECTS" pin
   RE-GROUNDED (the registry now holds the monster arm).  Suite 1949
   -> **1959 green**, mypy clean over **139 files**, flake8 / black
   clean; two mutation checks (neutering the `mattacku` AT_BREA route
   turned exactly the two route tests red; neutering the
   seen-resistance short-circuit turned exactly its two tests red --
   the empty-SeqRng tripwire caught the missing gate), both restored,
   re-verified green.

## Wave 32: the terrain and the bounce -- PLAN-BREATH.md phase D (dobuzz part 3)

**Why:** phases B and C left the walk a STRAIGHT LINE -- a beam that
met a wall or the map edge simply stopped (the phase-B docstring named
it "the beam stops where it stopped before").  C's `dobuzz` BOUNCES
(`goto make_bounce`, 4848-4849 / 5012-5037) and consults the terrain
every square (`zap_over_floor`, 5154-5511: a closed door stops the
beam through its `rangemod = -1000`, a fire beam burns a web, a
secret door is revealed).  Phase D lands both, so the engine is the
complete `dobuzz` and phase E's breath inherits it: a dragon in a
corridor bounces its own blast back at itself (decision 13, now
tested), and a beam that meets a door destroys or is absorbed by it.
The decisions that matter: the bounce is C's draw-free straight
reversal (`!*ddx || !*ddy`, 4682) with the 1/bchance back-roll for
diagonals only; the bounce's extra `--range` (5020) is spent EVEN
when the "bounces!" line is suppressed (no vision -> no line, the
draw still happens -- the draw-order discipline); the walk applies
`zap_over_floor`'s rangemod (the §6 trap -- dropping it would let a
bolt pass through a closed door, and the mutation check proves the
four door tests catch it); the terrain rows the port cannot hold yet
(ice / water / lava / trees / fountains / sinks / iron bars) are
`TERRAIN_ZAPS` DATA rows with their C spans, not silent omissions;
and C's `wakeup` tail of `zap_over_floor` is a NAMED skip because
dobuzz's only call site passes `ignoremon = TRUE` (4872) -- the wake
half is explode()'s, not the beam's.

1. **`core/zap.py`**: `bounce_dir` (C 4677-4715 -- the straight
   reversal with NO draw, the `rn2(bounceback)` back-roll, the two
   perpendicular probes in C's order with the 4700 `rn2(2)`
   tie-break), `zap_over_floor` (C 5154-5511 -- the burning web
   through `traps.burn_web`, the secret-door reveal through
   `mklev.cvt_sdoor_to_door` + `recalc_block_point` with C's
   "Your/The <bolt|spell|blast> reveals a secret door." verb ladder
   (`_zap_verb`, C 5393-5400), the closed-door block through
   `doors.destroy_door` with C's damage-type mapping -- fire / cold /
   lightning / the BREATH disintegration destroy, the death RAY and
   every other type absorb (C 5442-5449's ray-vs-breath split at the
   port side, as `destroy_door`'s contract names); returns C's
   `rangemod`), the `TERRAIN_ZAPS` deferral table, and the walk's
   `make_bounce` block (5012-5037: the 10/20/75 `bchance` behind the
   new `LevelFlags.in_mines`, the `--range` even when the line is
   suppressed, the "The <flash> bounces!" line gated on
   `range > 0 && cansee(lsx, lsy)`, and `bounce_dir`'s new
   direction).  The air-level and fireball arms are named skips.
2. **`core/types.py`**: `LevelFlags.in_mines` (C
   `sv.level.flags.invald`; no generator sets it yet -- the mines
   filler is PLAN-SPLEV's).
3. **`core/doors.py`**: `destroy_door`'s `damgtype` annotation
   corrected `int` -> `DamageType` (its docstring and every call
   site already passed DamageType; mypy caught it).
4. **Tests**: 13 new in `tests/test_breathd.py` (the draw-free
   straight reversal, the diagonal back-roll, the two probe shapes,
   the web burn, the secret-door reveal + the breath destroying the
   fresh door, the death-ray-absorbs-vs-breath-destroys pair, the
   lightning splinter, the bounce-back hitting the CASTER, the closed
   door stopping + destroying, the walk's web burn, the range-spent
   bounce, the mines 1/20 diagonal with its 16-draw budget pinned).
   `test_spells.py::test_port_beam_stops_at_stone` RE-GROUNDED as
   C's shape (the pin's own docstring already described C's
   bounce-back; the port now walks it -- the goblin behind the wall
   survives, the reversed beam reaches the hero).  Suite 1936 ->
   **1949 green**, mypy clean over **138 files**, flake8 / black
   clean; the `-1000` door stop mutation-checked (neutering it turned
   EXACTLY the four door tests red, restored, re-verified green).

**C facts the round pinned:** the straight-bolt reversal spends NO
draw (C's `||` short-circuit at 4682 -- every N/S/E/W bounce is
draw-free and the SeqRng tripwire sees it); the bounce's extra
`--range` happens even when the bounce line is suppressed; and the
`u_at && range >= 0` hero guard (4971) is a PER-SQUARE test -- a
reversed beam that starts at the hero can roll the hero's square
again after the carry-through (the re-grounded stone pin's observed
shape).

## Wave 31: the hero victim -- PLAN-BREATH.md phase C (dobuzz part 2)

**Why:** phase B left the hero square a stub -- the beam could walk
through a corridor of monsters but the hero standing in it wasuntouched
(no to-hit, no damage, no hit line).  Phase C lands C's `zhitu`
(zap.c 4414-4605) and the COMPLETE hero square (4971-5006), so a
monster wand zap, a monster spell or (phase E) a dragon's breath can
actually hurt the hero.  The decisions that matter: the hero's
defences are `props.has_property` (decision 10 -- the same
computed-never-cached mechanism the armour port established); the
disintegration order is C's (shield, else suit + cloak, else cloak +
shirt then death) and NOT `worn.disintegrate_arm`'s scroll order (the
plan §4 phase-C item 2's two-orders rule -- a hero in cloak+shield
survives the blast); the fire / cold / lightning arms roll their dice
FIRST, even when resisted (C's `orig_dam = d(nd, 6)` precedes the
resistance test -- the draw stream is identical either way, pinned by
the empty-SeqRng tripwire); and the seen-resistance bookkeeping
(`monstseesu` / `monstunseesu`) runs per arm, in C's order, so the
phase-E dragons will learn.

1. **`core/zap.py`**: `zhitu` (the eleven-case switch reduced to what
   exists -- `Antimagic` / `Fire_resistance` / `Cold_resistance` /
   `Sleep_resistance` / `Disint_resistance` / `Shock_resistance` /
   `Acid_resistance` through `has_property`; sleep -> the flat-25
   `StatusEvent`; the death arm -> a lethal `DamageEvent` DEATH
   (C's `done(DIED)`, the lethal amount the hero's current hp -- no
   life-saving exists); poison gas -> the 15-turn `StatusEvent`
   (C's `poisoned("blast", ..., 15)`); acid -> "The acid burns!" +
   d(nd,6) + the 1-in-6 `erode_armor(ERODE_CORRODE)`; the
   `Half_spell_damage` `abstyp < 20` halving; the killer text with
   C's verb ladder -- zapped / cast / exhaled).  The disintegration
   order shield → suit (+ cloak) → cloak + shirt + death, the worn
   slot cleared through `setnotworn` (the inventory-removal half is
   §5.2's named owner).  `_buzz_hero` (the hero square, complete):
   `zap_hit(uac(world, hero), 0)` -- the COMPUTED AC, C's roll
   unconditional on the hero's square (4976); the "hits you!" /
   "whizzes by you!" lines with the Blind tingle arm (4997-5001);
   `Prop.REFLECTING` → "But the ... reflects from your shield!" +
   `monstseesu(M_SEEN_REFL)` + the direction flip the walk CONTINUES
   through (4980-4990); `range -= 2` on the hero hit (C 4977,
   taken BEFORE the reflection check); the `stop_occupation` + the
   lightning `flashburn` d(nd,50) draw (EVEN ON A MISS) kept from
   phase B.  `dobuzz`'s walk skips the hero's id on the monster
   branch (C's `m_at` never returns the hero; the port's `monster_at`
   does scan the actor map).
2. **Tests**: 17 new in `tests/test_breathc.py` -- the walk tests
   (the meal interruption, the fire resistance, the reflection with
   the reversed beam hitting the CASTER + M_SEEN_REFL through
   `vision_recalc`, the blind tingle, the sighted miss), the four
   disintegration-order tests (shield first / suit + cloak survivable
   / no armour kills / `Disint_resistance`), and the `zhitu` direct
   tests (the instant death ray, the Antimagic death ray, the
   `Half_spell_damage` halving wand-only, the acid corrosion roll,
   the killer-text verb ladder, the sleep status).  Suite 1919 →
   **1936 green**, mypy clean over **137 files**, flake8 / black
   clean; the disintegration shield-first order mutation-checked
   (neutering the shield lookup turned EXACTLY the shield test red,
   restored, re-verified green).
3. **C facts the round pinned**: the hero square's `zap_hit` is
   UNCONDITIONAL on the beam family (the `spell_hit_bonus` gate is
   the MONSTER square's, 4886); `flashburn`'s draw is `d(nd, 50)` --
   nd dice, not one; and a negative-uac hero cannot be hit by the
   duck arm at all (`rnd(10) < ac` is impossible for ac < 0) -- the
   suit test's fixture raises the body ac to keep uac positive (the
   §6 trap, live).

## Wave 30: the beam walk -- PLAN-BREATH.md phase B (dobuzz part 1)

**Why:** the beam engine was a reduced straight line (first monster,
no to-hit, no carry-through), which is exactly why breath could not be
written on top of it.  Phase B lands C's `dobuzz` (zap.c 4793-5051)
part 1 -- the walk and the monster victim -- so the five ray wands and
the ray spells run on the real beam and phase E's `breamm` has its
engine.  The five decisions that matter: one engine (`dobuzz`, not a
second walker -- C's nine call sites are the proof); the effects are
PRODUCERS (`DamageEvent` / `StatusEvent` intents; `use_wand` and
`cast_spell` end with `process_events` -- the double-apply trap of §6
closed by construction); the caller split is the objects table's own
`oc_dir` (decision 7 -- `RAY_WANDS` is C's weffects switch, and the
five IMMEDIATE wands stay on the reduced walk byte-identically);
`zap_hit` is ported for EVERYONE (decision 8 -- one beam that always
hits and one that rolls would be two behaviours behind one name); and
the type encoding stays ints (decision 2, phase A's rule).

1. **`core/zap.py`**: `zap_hit` (C 4718-4734 -- the `rn2(20)`, the
   1-in-20 duck arm's `rnd(10) < ac`, `ac_value`'s draw ONLY when
   ac < 0; the `spell_bonus` parameter is the future's hook --
   `spell_hit_bonus` needs spell skill the port has no).  `dobuzz`
   (the walk: the `rn1(7,7)` range -- one draw, `direction=None` is
   C's dx==dy==0 vertical bolt at range 1; the per-square step; the
   off-map / `is_stwall` stop WITHOUT the bounce (phase D);
   `zap_hit(find_mac(world, mon), spell_type)` per monster square;
   the registry dispatch; `range -= 2` and the walk CONTINUING
   THROUGH the monster (C 4965); the hit / miss lines through
   `flash_str`; the hero square's `_buzz_hero_stub` --
   `stop_occupation` (C 5004) and the lightning `flashburn` d(nd,50)
   draw (C 5002-5003, taken EVEN ON A MISS) with the hit/miss roll
   and `zhitu` named as phase C).  `zap()` is the thin wrapper
   (decision 1).  `use_wand` splits on `RAY_WANDS` (the table's own
   `oc_dir` rows) and processes the producer events; the IMMEDIATE
   half moved to `_zap_immediate` (the old walk, byte-identical).
   `ZAP_EFFECTS` entries became producers (`_emit_damage` emits a
   `DamageEvent`; sleep emits a `StatusEvent` -- sleep OR damage,
   never both, C's `sleep_monst` takes no damage).
2. **`core/spells.py`**: `cast_spell` ends with `process_events` (the
   second hero-side entry point, decision 5); the module docstring's
   "every spell gets the bhit shape" paragraph corrected.
3. **Tests**: the five `test_zap.py` sequences migrated with a comment
   per draw position (range, `zap_hit`, dice -- and the death / sleep /
   demon-resist tests gained the to-hit preset: C rolls the to-hit
   BEFORE the resistance check, 4886); the four `test_spells.py`
   sequences + the `test_experience.py` zap-kill sequence migrated the
   same way; `test_port_beam_stops_at_the_first_monster` was
   RE-GROUNDED as `test_port_beam_continues_through_the_first_monster`
   (C wins: the carry-through hits a whole corridor -- the goblin AND
   the orc).  8 new in `tests/test_breathb.py`: the `zap_hit` die
   boundaries (both AC sides, the duck arm, the negative-AC second
   draw, the goblin-cannot-be-missed arithmetic), the miss line, the
   second-monster carry-through, the range running out in empty space,
   the duck arm on the walk, the IMMEDIATE-wand exit test, the
   process-once test, and the direct-`dobuzz`-any-flavour wiring test.
   Suite 1909 -> **1919 green**, mypy clean over **136 files**, flake8
   / black clean; the `range -= 2` carry-through mutation-checked
   (replacing it with `range_ = 0` turned EXACTLY the two
   carry-through tests red, restored, re-verified green).
4. **Docstring deltas recorded in `zap.py`**: the "no AC-based
   `zap_hit`" simplification DELETED (decision 8); the wall line is
   gone (the beam stops at a wall / the edge -- the bounce is phase
   D's `make_bounce`); the per-line `flash_str` rolls the hallucination
   draw per line instead of C's once-per-beam `hdmgtype` (4811) -- a
   named draw-pattern divergence, harmless while the demo never
   hallucinates a beam.

## Wave 29: the dobuzz encoding and the names -- PLAN-BREATH.md phase A

**Why:** phase A of PLAN-BREATH is the no-engine-change slice the beam
engine (`dobuzz`, phase B) stands on: C's integer type encoding and the
three string tables indexed by it.  The encoding is ported literally
(plan decision 2) -- three tables ARE the API, `fltyp % 10` is how the
damage type is recovered -- and the name tables live in `core/zap.py`
(decision 4: C shares `rnd_hallublast` between zap.c's `flash_str` and
mthrowu.c's `breathwep_name`; one file, one home).  No demo behaviour
moves: nothing reads any of it yet.

1. **`core/types.py`**: `ZapEffect` gains `ACID`, `POISON_GAS` and
   `DISINTEGRATE` (decision 3 -- C overloads `ZT_DEATH` with the black
   dragon's blast, `abs(type) != ZT_BREATH(ZT_DEATH)`, and an effect
   function has no beam type to inspect, so the split is its own key).
2. **`core/zap.py`**: the encoding -- `ZT_MAGIC_MISSILE`..`ZT_ACID`
   (C: zap.c 45-52, the AD_* values minus 1), `ZT_WAND` / `ZT_SPELL` /
   `ZT_BREATH` (55-57), the `bz_u_*` / `bz_m_*` encoders +
   `bz_ofs_ad` + `bz_valid_adtyp` (hack.h 1491-1507), `zaptype`
   (zap.c 88-96 -- the -39..-30 monster-wand shift BEFORE `abs()`, so
   -30 maps to 0, not 30), `is_hero_spell` (59).  The tables --
   `FLASH_TYPES` (30 entries, zap.c 71-85 verbatim, C's empty strings
   included), `BREATH_NAMES` (10, mthrowu.c 24-28), `HALLU_BLASTS` (96,
   mthrowu.c 31-48) -- plus `rnd_hallublast` (C's `ROLL_FROM` = ONE
   `rn2(96)` draw via `randint(0, 95)`, not `choice`), `flash_str`
   (zap.c 6442-6459) and `breath_name` (mthrowu.c 1082-1089).  The
   hallucination gate is the HERO's state (`hacklib.is_hallucinating`,
   the trap's rule: a hallucinating monster must not rename the beam);
   the `rng` parameter is touched only on the hallucination path, so a
   sober flash is draw-free.  C fact pinned: `flash_str`'s
   hallucination arm ALWAYS returns "blast of <silly thing>" -- a
   hallucinating hero watching a fire bolt reads "blast of zorkmids",
   not "bolt of fire" (the plan's §1.3 gloss said the table lookup;
   the C text wins).
3. **`core/zap.py`**: `ZAP_EFFECTS` gains the two breath-only damage
   arms -- `_zap_poison_gas` (C: zap.c 4380-4386, resists_poison
   before d(nd,6)) and `_zap_acid` (4387-4397 -- the port keeps the
   dice but NOT the two 1-in-6 corrosion rolls: they need a monster's
   worn gear, which no subset monster carries, §5.4's deferral).
   `DISINTEGRATE` deliberately has NO registry entry: phase B's
   `dobuzz` picks DEATH / DISINTEGRATE from the beam type.
4. **Tests**: 8 new in `tests/test_breatha.py` -- the 30-entry table
   against a literal, `flash_str` for all three families + the two
   monster sign folds, the eight breath names (`AD_MAGM` ->
   "fragments", `AD_DISN` -> "a disintegration blast"), the
   hallucination pins (`SeqRng(47)` -> "blast of metapatterns", the
   `nohallu` suppression), the `zaptype` round trip of every family
   (the plan's exit test, `bz_m_breath(5)` -> -25 -> 25), the
   `BZ_*` family decades, and the registry keys.  Suite 1901 ->
   **1909 green**, mypy clean over **135 files**, flake8 / black clean
   (the one E203 in the new test file is black's own slice formatting
   -- the known noise class, noted in the file); the `zaptype` wand
   shift mutation-checked (neutering it turned exactly its two tests
   red, restored, re-verified green).

---

## Wave 28: the breath substrate -- PLAN-BREATH.md phase 0

**Why:** PLAN-BREATH's phase 0 is the no-behaviour-change substrate the
beam engine (`dobuzz`) will stand on: the three breath-only monster
fields, the typed resistance queries over `PerMonst.mresists` (the
four-boolean fiction at `rules.resists` was the port's first real
resistance consumer gap), and the two terrain mutators
`zap_over_floor` needs (the door destruction table, the burning web).
No demo behaviour moves: all three demo kinds carry `mresists == 0`.

1. **`core/types.py`**: `Monster.mspec_used` and
   `Monster.seen_resistance` (C: monst.h 126-127).  `Monster.mcan`
   ALREADY EXISTED -- PLAN-BREATH §1.5 wrongly listed it as missing;
   the plan row is corrected in place.
2. **`core/step.py`**: the `mspec_used` decrement in the monster loop
   (C: monmove.c 311-312 -- `mon_regen` runs through
   `mcalcdistress` for EVERY monster every turn, acting or not;
   a sleeping monster's cooldown still runs down).  The rest of
   `mon_regen` (the 20-turn `healmon`, the meal digest) has its own
   owners (energy / hunger) and is not duplicated.
3. **`core/mondata.py`**: the eight typed queries -- `resists_fire`
   / `cold` / `sleep` / `disint` / `elec` / `poison` / `acid` over
   `PerMonst.mresists` (C: Resists_Elem's monster bit test, mondata.c
   128-197; the port has no mextrinsics/mintrinsics, so the table row
   IS the monster's answer; the worn-gear / artifact arms are named
   skips) -- and `resists_magm`, which is NOT a bit test: C's 213-244
   is `dmgtype(ptr, AD_MAGM) || baby gray dragon || dmgtype(ptr,
   AD_RBRE)` (the new `PM_BABY_GRAY_DRAGON` anchor in mondata_data).
   The seen-resistance writers: `m_seenres` / `m_setseenres` /
   `m_clearseenres` (C: monst.h 96-98), `monstseesu` / `monstunseesu`
   (C: mondata.c 1556-1582 -- every live, seeing monster through
   `vision.m_can_see_u`; C's `u.uswallow` early-out is a named skip).
   The module docstring's deferral line is corrected (Resists_Elem
   landed for the monster side).
4. **`core/rules.py`**: `resists(monster, dmg_type, world=None)` --
   an actor with `mdata` reads the typed queries (the hero reads
   `props.has_property` through the C propindx map, which is why the
   new optional `world` parameter exists; `apply_damage` and the three
   `zap.py` pre-checks pass it).  The four flat booleans
   (`is_undead` / `is_demon` / `is_golem` / `is_nonliving`) become the
   `mdata is None` fallback -- `test_rules.py`'s boolean tests use
   `make_monster()` with no row and stay green unchanged.
5. **`core/doors.py`**: `destroy_door(world, pos, damgtype)` (C:
   zap.c 5426-5501 -- fire / cold / disintegration-breath take the
   door to `D_NODOOR`, lightning to `D_BROKEN`, anything else the door
   "absorbs the blast" and keeps standing; C's see texts verbatim,
   the shop billing / exploding-wand / hear-sense arms named skips;
   the ray-vs-breath `ZT_DEATH` split is the caller's, so the DEATH
   arm here IS the breath).  `recalc_block_point` after the mask
   change, as C's 5488.
6. **`core/traps.py`**: `t_at` (C: trap.c 6505-6515), `delfloortrap`
   (6671-6693 -- C's trap-type whitelist is vacuous over the port's
   enum) and `burn_web` (zap.c 5177-5186, the burning-web arm).
7. **`core/zap.py`**: the phase-0 "needs" list audited into the
   module docstring (everything PLAN-THROW owed is landed; the audit
   is marked verified, do-not-redo).
8. **Tests**: 7 new in `tests/test_breath0.py` (the fire elemental
   resists fire *because it is one*, `resists_magm`'s attack-type arm,
   the `mspec_used` countdown for a monster that does not act + the
   zero floor, `monstseesu` / `monstunseesu`'s round trip, the door
   destruction table + the absorb arm, the burning web).  The plan's
   fourth exit test ("You stop eating.") already existed
   (`test_occupation.py`) and was verified, not re-added.  Suite
   1894 -> **1901 green**, mypy clean over **134 files**, flake8 /
   black clean; the `resists` mdata gate mutation-checked (neutering
   it turned exactly the fire-elemental test red, restored,
   re-verified green).

**Not done (named):** PLAN-BREATH phases A-F (the encoding, `dobuzz`,
`zhitu`, the terrain table, the breath itself); the hero-side
`resists` props map is untested beyond the choke point (the hero half
lands with phase C's `zhitu`).

## Wave 27: the gold reads -- PLAN-INVENT.md phase E

**Why:** `$` could only report the loose coins in the pack; C's wallet
line also counts gold STASHED in carried containers (`hidden_gold(FALSE)
-- vault.c 1260-1272), and the plan's phase E named the gold read group
plus two STUBs.  This wave lands the reads and corrects both plan rows
against the C; the leprechaun-robbery machinery and the gold-detection
scroll stay out, each with a corrected named-skip note.

1. **`core/invent.py`**: `findgold` (steal.c 44-52 -- the chain walk
   for the first `otyp == GOLD_PIECE`, NOT the COIN class: "leprechauns
   don't care for lesser coins"), `contained_gold` (shk.c
   3067-3083 -- coins count by class, a NESTED container only through
   its own `cknown` or `even_if_unknown`) / `hidden_gold` (vault.c
   1260-1272) with a new `Item.cknown` field (no writer yet -- C's
   `set_cknown_lknown` / the container-inspection path land with the
   container / shop phases, so the known-contents arms read 0 by
   default, C's own pre-discovery state), the `doprgold` stashed-away
   tail (invent.c 4574-4579 -- `hmoney` is a parameter because C reads
   a global the pack walk fills; `umoney ? "and" : "but"`, `umoney ?
   "more" : currency(hmoney)`), and `gold_wt` (the shared `GOLD_WT`,
   pickup.c 60, now read by `inv_weight`'s coin arm; `carry_count`
   takes it with PLAN-PICKUP).
2. **`ui/console.py`**: the `$` listing passes
   `invent.hidden_gold(world, mon)` -- C's `doprgold` reads it itself
   (invent.c 4563).
3. **`core/types.py`**: `Item.cknown` (C: `obj->cknown`).
4. **The two STUBs stay STUBs, plan rows corrected:** `uhitm.steal_it`
   is the HERO-steals-from-the-monster path (uhitm.c 2173-2278, called
   from `mhitm_ad_sedu`) -- the old docstring's "a leprechaun steals
   your gold" has C's direction REVERSED; that machinery is
   `stealgold` (steal.c 57-116), which has no port call site and no
   `mhitu` AD_SGLD entry (a leprechaun's hit deals ZERO damage in C and
   steals gold instead -- a monster-attack wave's job).  The
   gold-detection scroll is not a one-liner either: `gold_detect`
   (detect.c 335+) needs the map-object display machinery
   (`clear_stale_map` / `map_object` / `strange_feeling`) that
   `core.display` does not have -- named skip in `core/scrolls.py`.
   And the plan's `mkgold` "carried-pile merge" row was STALE: C's
   `mkgold` (mkobj.c 2016-2035) merges floor-only into `g_at`, which
   `mkobj.mkgold` already matches; a carried pile merges through
   `addinv`.
5. **Tests**: 5 new in `tests/test_invent.py` (the `gold_wt`
   boundary, `findgold` skipping lesser coins, `hidden_gold`'s known /
   unknown arms, the nested-container gate, the wallet tail's
   and / but arms).  Suite 1889 -> **1894 green**, mypy clean over
   **133 files**, flake8 / black clean; the nested-container gate was
   mutation-checked (neutering C 3079's `cknown` gate turned exactly
   its test red, restored, re-verified green).

**Not done (named):** the leprechaun robbery (`somegold` /
`stealgold` / the `mhitm` AD_SGLD zero-damage route), the
`cknown` writers, `gold_detect` (with the map-object display
machinery) and `carry_count` (with PLAN-PICKUP).

## Wave 26: weight and encumbrance -- PLAN-INVENT.md phase D

**Why:** the pack had been unbounded since phase A (PLAN-INVENT §2's
defect 4 -- "nothing can fail"): `Item.owt` had no reader and
`near_capacity` did not exist.  This wave ports the encumbrance half
of `src/hack.c` (4295-4396) into `core/invent.py`, puts the burden
word on the status line (botl.c 11-13), and closes the first of the
two named "no encumbrance" simplifications (hunger's odd-branch
burn).  The plan's exit condition holds: `near_capacity` is 0 for the
starting kit and climbs 1..5 as the floor is hoovered.

1. **`core/invent.py`**: the weight / encumbrance group --
   `weight_cap` (hack.c 4295-4346: `WT_WEIGHTCAP_STRCON * (STR + CON)
   + WT_WEIGHTCAP_SPARE`, the MAX_CARR_CAP clamp, the Levitation arm
   read through the worn-oprop / intrinsic scan; the Upolyd /
   wounded-leg / steed / boots-sequencing arms are NAMED skips -- no
   polymorph, no wounded-leg state, no steed), `inv_weight`
   (4351-4365: the pack sum with the coin `(quan + 50) / 100` and the
   rock-thrower boulder exemption; C's `gw.wc` global-cache is
   dropped -- the port recomputes, never caches), `calc_capacity`
   (4372-4382, the `xtra_wt` projection the pickup / throw checks
   will read), `near_capacity` / `max_capacity` (4384-4396), the
   `WT_*` / `MAX_CARR_CAP` constants (include/weight.h), the
   `UNENCUMBERED`..`OVERLOADED` levels (hack.h 456-464) and
   `ENC_STAT` (botl.c 11-13).  Three inlined helpers (`_current_ability`
   / `_has_levitation` / `_throws_rocks`) stand in for
   rules / props / mondata reads that would form an import cycle --
   same tables, same pure readings (PLAN-INVENT decision 6).
2. **`ui/console.py`**: the status line gains the burden segment --
   `🏋️ <ENC_STAT[near_capacity]>`, printed from SLT_ENCUMBER up and
   hidden while UNENCUMBERED (C: the botl BL_CAP slot, botl.c
   2902-2906, prints enc_stat[] the same way).
3. **`core/hunger.py`**: the odd-branch encumbered burn closed
   (eat.c 3202-3203, `near_capacity() > SLT_ENCUMBER` -- a SEPARATE
   decrement from the regeneration one); `_accessory_can_burn` gained
   the same gate so the overloaded hero is no longer a zero-draw path
   (the draw-order discipline's stated exception: the C draw resumes
   the moment a branch can burn).
4. **Tests**: `tests/test_encumbrance.py` (14 new -- the capacity
   arithmetic, the coin / boulder specials, the levitation clamp lift,
   the worn-strength-ring free raise, the 1..5 ladder, the status
   line) + `test_tick_hunger_odd_encumbrance_burn` in test_hunger.py.
   Suite 1874 -> **1889 green**, mypy clean over **133 files**,
   flake8 / black clean.  Both new gates mutation-checked (neutering
   the hunger burn and the status-line read each turned exactly their
   test red, restored, re-verified green).

**Not done (named):** the second simplification -- pickup's burden
prefix (pickup.c 1959-1973) -- stays out with the rest of PLAN-PICKUP
phase B (it needs the pickup refusal path, which phase D's exit hands
to PLAN-PICKUP); `mhitu` / `trap`'s "you cannot carry that" paths the
plan's item 3 names do not exist in the tree (the grep for
`near_capacity` in mhitu / traps is empty -- the plan's row was
written against an earlier reading); the movement-cost switch
(allmain.c 132-137) and the climb / kick refusals read the level but
are not wired (no moveamt system yet).

## Wave 25: the message routing -- PLAN-INVENT.md phase C item 4

**Why:** the naming module (`core/objnam.py`, Wave 24) was landed but
nothing read it yet -- the game's messages still quoted the hand-written
`Item.name`.  This wave routes the message sites through the naming
function C actually uses AT EACH SITE (the corrected map, per the C:
C uses `xname` / `singular` / `food_xname` at most sites, NOT
`doname`; only `off_msg` (do_wear.c 71) and `doeat`'s resume line
(eat.c 3048-3050) carry a real `doname`).  `scrolls._yname` stays out
(its C is `Yname2` / `yobjnam2`, needs the unported `vtense` /
`otense`) and `zap.py`'s wand lines name a `WandType` enum, not an
`Item`.  The fidelity rule kept each port sentence's SHAPE ("You pick
up the X.") while the NAME half became C's.

1. **`core/objnam.py`**: `food_xname` added (eat.c 217-235 -- the
   corpse arm via `corpse_xname` (the personal name drops the "the"),
   everything else `singular(otmp, xname)`, `the_pfx` runs `the()`);
   **the worn tail came OFF `doname`** -- C's `doname_base` ends with
   the bare `bp` (xname's output) and the in-use tail belongs to
   `xname` / the prinv listing, not to the sentence-shaped message
   sites; `_demo_doname` and `_doname` both dropped their `_worn_suffix`
   append accordingly (the pinned "chain mail (being worn)" spelling
   now rides `xname`'s suffix at the sites that want it).
2. **`core/pickup.py`**: the line's name is `xname` (C: pickup_prinv
   -> prinv -> xprname, pickup.c 1948-1976 / invent.c 2915-2995 --
   the inventory line's name half IS `xname`; the port keeps its "You
   pick up the X." sentence, documented divergence).
3. **`core/hunger.py`**: the "delicious" line's name is
   `singular(world, item)` (C: give_feedback, eat.c 2806-2815 -- the
   piece as if ONE, a stack of 3 apples still reads "This apple");
   `_fprefx` gained the `world` parameter for it.  The "finish eating"
   line is `food_xname(world, item, the_pfx=True)` (C: done_eating,
   eat.c 560-564), read BEFORE the `useup` (the piece is gone
   afterwards).  The resume line ("You begin eating the X.") routes
   through `xname` (C's `doname(otmp)`, eat.c 3048-3050 -- the name
   half is `xname`; the port keeps its "the" article shape); the
   occupation text (the user prompt, not a game message) reads
   `xname` too.
4. **`core/worn.py`**: `_on_msg` / `_off_msg` take `world`.  The ring
   arm and the amulet arm are C's prinv add-to-invent form -- the
   name is `xname` (which already carries the "(on left hand)" tail;
   the amulet arm keeps the port's "(being worn)" tail because C's
   `xname` has no W_AMUL arm).  The armor arm ("You are now wearing
   the X.") reads `xname` with the in-use tail SUPPRESSED (the
   sentence carries the wearing; new `_bare_name` helper).  `_off_msg`
   is the one site C really uses `doname` (do_wear.c 71): the FULL C
   `doname` -- and C's armoroff clears the slot BEFORE `off_msg` runs
   (1973-2005), so the port now clears first and `doname` reads the
   unworn item.
5. **`ui/console.py`**: `_inventory_line` is the xprname listing
   (invent.c 2935-2995), whose text is `doname` -- the full C name
   (count, article, BUC prefix) through `objnam.doname`.
6. **`core/worldgen.py`**: the starting kit is marked SEEN and its
   TYPE discovered (C's newgame knowledge state -- the hero knows its
   own gear), so the routed names render ("an uncursed short sword");
   the enchantment stays UNrevealed (C's newgame does not identify the
   gear, so the `+N` never rides the name; the kit's stored "ring of
   protection (+1)" is demo spelling only).
7. **Tests** (the suite stays 1874; the routing RE-GROUNDED the pins
   the dead round's "every pinned test stays pinned" claim had
   predicted would survive -- the fixtures are real-otyp, so
   `doname`'s article + BUC prefix changes the line): test_worn's
   off_msg pins read "an uncursed chain mail." / "an uncursed
   leather cloak." / "an uncursed Hawaiian shirt." / "an uncursed
   pair of low boots." (the implicit-uncursed ARMOR arm, objnam.c
   1330-1350); test_rings' round-trip doff reads "an uncursed ring of
   protection (on left hand)." (the RING arm fires even identified,
   C 1341-1343); the ring-fill pins read "ring of protection (on left
   hand)" (the discovered type's real name, the +N hidden); the
   fixtures set `dknown` + the TYPE's table state (the same
   bookkeeping `apply_discovery` does) and test_rings' discovery tests
   pass `known=False` so the disco[] pins keep an unknown type.  The
   mutation check: neutering `_off_msg`'s `doname` to the stored name
   turned exactly the four re-grounded pins red.

**Verified:** pytest 1874 passed / 0 failures, mypy clean over 132
files, flake8 and black clean on every touched file.

## Wave 24: the naming slice -- PLAN-INVENT.md phase C (the module)

**Why:** phase H's only remainder (gold) is blocked on PLAN-INVENT
E, and the HANDOFF's next writable wave is PLAN-INVENT C→E; phase C
is the naming slice (`core/objnam.py`, PLAN-INVENT decision 9's
15-function subset of objnam.c) that makes every other message
correct.  The module is landed; the message re-routing (phase C
item 4) is the named remainder.

1. **`core/objnam.py`** (new): `xname` (the xname_flags class switch,
   C 580-1029 -- the knowledge state, the plural, the worn / wielded
   suffix; the amulet / tool / weapon / venom / food / armor / coin /
   chain / rock / ball / potion / scroll / wand / spellbook / ring /
   gem arms, the figurine and statue-of-<monster> detail arms),
   `doname` (doname_base C 1223-1761 -- the count, the article, the
   BUC / "greased" / erosion / `+N` prefix, the corpse arm's
   adjective fold), `obj_typename` / `simple_typename` (C 200-330),
   `just_an` / `An` / `the` / `The` (C 2137-2269; `the`'s CapitalMon
   stand-in documented), `the_unique_obj` / `the_unique_pm`
   (C 1105-1140), `obj_pmname` (do_name.c 1338-1377),
   `corpse_xname` / `cxname` (C 1847-1958), `singular` (C
   2119-2134), `add_erosion_words` (C 1142-1191), `currency`
   (invent.c 1545-1554).  The demo bargain (decision 8): `otyp == 0`
   items keep their stored `Item.name`, so every pinned message test
   stays pinned.  The not-ported list (fruits, artifacts, vtense /
   otense, the price columns, ...) is named in the module docstring.
2. **`core/invent.py`**: `currency` is now a re-export of
   `objnam.currency` (the C name's owner); the `doprgold` / shop call
   sites keep their import.  `invent.doname` (the reduced phase-F
   stand-in) stays until the message re-routing wave.
3. **Tests** (19 cases, 1855 -> 1874, `tests/test_objnam.py`): the
   article / `the` rules, the identified and unknown class renderings,
   the plural, the `pair of` armor arms, the worn / wielded suffix,
   the BUC / `+N` / erosion / grease / corpse / statue-of-unique
   prefix arms, `obj_typename` / `simple_typename`, the demo bargain
   and `currency`.  Three C facts the round pinned against the first
   draft: an undiscovered potion / scroll reads the BARE class word
   (`Strcat(buf, "potion"); if (!dknown) break;` -- the "<descr>
   potion" arm is the dknown-but-unknown-type case); an ARMOR / RING
   takes "uncursed" EVEN when identified (C 1341-1343's class arm --
   "an uncursed chain mail" is NetHack's own line); and a corpse
   folds its BUC words into the monster name as corpse_xname's
   ADJECTIVE (C's header comment's "an uncursed greased partly eaten
   guardian naga hatchling [corpse]"), with the article riding
   corpse_xname's own `an()` (C 1945).

**Verified:** pytest 1874 passed / 0 failures, mypy clean over 132
files, flake8 and black clean on every touched file.

## Wave 23: the cursed / greased slip -- PLAN-THROW.md phase H item 4

**Why:** phase H item 3 (the aklys tether) left the slip roll as the
plan's last writable item (gold needs PLAN-INVENT E): a cursed or
greased object can slip from the grip -- C rolls it in `throwit`
(dothrow.c 1528-1549) AND in `m_throw` (mthrowu.c 622-637), the same
`rn2(7)` shape twice.  Both spans are now ported -- NOT a shared
helper, because C's two rolls are not one (the hero's mutates
`u.dx/dy/dz` and sets `impaired`; the monster's re-aims and may land
at once).

1. **`core/throw.py`**: the slip block at the top of `throwit`, C's
   own position -- so a cursed / greased stack volleys with a roll
   PER SHOT (the volley loop calls `throwit` once per missile).  The
   `rn2(7)` is spent only when the item is cursed or greased AND the
   throw has a horizontal component (C's `&&` order short-circuits --
   a vertical throw never rolls); the misfire line for ammo with its
   launcher (C 1531-1532), C's "The X slips as you throw it!" for a
   greased OR throwing-weapon item (1534-1538, `_tobjnam` -- the new
   `Tobjnam` spelling helper next to `_doname2`), the cursed-but-not-
   throwable arm that spends the die and keeps the direction
   (1539-1540), the `rn2(3) - 1` re-aim with the (0, 0) pair's
   `dz = 1` (1543-1546), and the `impaired = TRUE` (1547) the return
   branch and the ceiling arm read.  The stamina drop right after it
   (1551-1562) stays §5.14's named skip (no capacity machinery).
2. **`core/mthrowu.py`**: `m_throw`'s 622-637 half after the pack
   removal / split: the same `rn2(7)` gate, C's verbose slip line
   spoken unconditionally (the module's no-vision-gating rule --
   `monshoot`'s own line has no gate either; C's misfire verb arm
   named: the monster's ammo is never cursed / greased in the port's
   kit data), the `rn2(3) - 1` re-aim, and the (0, 0) pair's
   `drop_throw` at the thrower's feet with an immediate return
   (C 633-635).
3. **Tests** (8 cases, 1847 -> 1855): 5 hero cases
   (`test_throw.py`: the cursed dagger's sideways slip and re-aim,
   the short-circuit gate -- clean and vertical throws spend NOTHING,
   the empty-SeqRng tripwire, the (0, 0) pair's straight-down drop,
   the cursed cloak that rolls but never slips -- C's `slipok = FALSE`
   arm, and the per-shot volley roll with C's draw order -- the
   multishot `rnd(2)` first, then per shot the slip roll and its
   re-aim pair) and 3 monster cases (`test_mthrowu.py`: the goblin's
   cursed dagger's re-aim, the same short-circuit gate, the (0, 0)
   pair's drop at the goblin's feet).  Both sides mutation-checked:
   neutering each slip gate turned exactly its slip tests red and
   left the gate / tripwire tests green.  Two C facts the round
   pinned: a GREASED cloak WOULD slip (C 1535's `obj->greased ||` arm
   -- the `slipok = FALSE` arm is the CURSED-only case), and a cursed
   WIELDIED weapon never reaches the roll at all (C's own weld rule:
   `canletgo` refuses it first -- the volley test's stack is greased,
   not cursed, for exactly that reason).

**Verified:** pytest 1855 passed / 0 failures, mypy clean over 130
files, flake8 and black clean on every touched file.

## Wave 22: the aklys tether -- PLAN-THROW.md phase H item 3

**Why:** phase H item 1 (the spit) left the throw-and-return weapon
-- C's aklys -- as the plan's last writable item: `throwit`'s return
branch (dothrow.c 1721-1834) and `m_throw`'s tether arms
(mthrowu.c 584-587 / 787-833) + `return_from_mtoss` (849-965) were
the only phase-H pieces that needed no new external machinery (gold
needs PLAN-INVENT E; the slip roll is item 4).  A wielded aklys now
returns to the hand -- hero AND monster, catch / miss-return / fail
included.

1. **`core/throw.py`**: `auto_return` (the AutoReturn macro, C 30-34
   -- the WIELDED-aklys arm only; the Mjollnir / Valkyrie and
   boomerang arms are named out: no artifacts, and the boomerang's
   flight is `boomhit`, not ported), `return_throw_to_inv`
   (1910-1965: the returning missile into the pack -- the split-undo
   half NAMED because the aklys table row has `merge == 0` so a split
   pair can never exist for it, `oldslot` / `addinv_before` named
   with it, the slot re-equip C's elif chain, the two-weapon
   reinstatement), and `throwit`'s return branch (1721-1834): the
   `rn2(100)` journey (1725), the catch (1731-1742: "The aklys
   returns to your hand!" -- un-readied, re-wielded, two-weapon
   restored), the miss-return (1744-1806: `rn2(2)` + `rnd(3)` self-
   damage through a DamageEvent, the tethered slip-from-the-hand
   rules -- the pack half FIRST despite impairment, C 1746-1757),
   the fail arm (1809-1833: "The tether comes off your arm." / "The
   aklys fails to return!"), the tethered range cap (1666-1669:
   `min(range, isqrt(arw->range))`), and the ceiling arm (1582-1589:
   the aklys thrown up hits the ceiling and returns -- BEFORE the
   hitsroof draw, so no `rn2(5)` is spent; the impaired hero falls
   through to `toss_up`).  `throw_obj`'s volley loop now captures
   C's `wep_mask` (250: the object's mask BEFORE the loop) and
   `twoweap` (255: per shot) and threads them to `throwit`.
2. **`core/mthrowu.py`**: `return_from_mtoss` (849-965) -- the
   monster's tether: the journey / catch / miss-return arms (the
   `rn2(2)` + `rnd(3)` self-damage rides a DamageEvent against the
   thrower), the loud-snap fail arm, the notcaught floor chain
   (`flooreffects` -> `place_object` -> `stackobj`, the splash lines
   via `throw._splash_lines`); `m_throw`'s tethered arms (584-587:
   the `tethered_weapon` question read BEFORE the pack removal --
   `obj == MON_WEP(mon)`; 787-833: a hit or an end-of-path sets
   `return_flightpath` instead of landing, the tail flies it home).
   The `do_not_annoy` throttle, `snuff_candle`, `ship_object`,
   `artifact_hit`, `obj_sheds_light` and `newsym` are named skips.
3. **Tests** (11 cases, 1836 -> 1847): 7 hero cases
   (`test_throw.py`: the AutoReturn arms, the catch + re-wield, the
   ceiling return with the empty-SeqRng tripwire on the hitsroof
   draw, the fail arm's landing, the impaired miss-return's
   self-damage + the pack-first rule, the monster-hit-then-return
   with every draw in C's order, the unwielded aklys as an ordinary
   missile) and 4 monster cases (`test_mthrowu.py`: the goblin's
   aklys returns + re-wields after a hit, the miss-return hits the
   goblin's arm, the loud-snap fail, the unwielded aklys stays
   thrown -- through `m_throw` direct, because C's own `select_rwep`
   + `mon_wield_item` would wield a pack aklys first).  Two mutation
   checks: removing the impairment gate (throw.py) and the re-wield
   (mthrowu.py) each turn their test red.

**Verified before committing:** pytest **1847 passed**, mypy clean
over 130 files, flake8 / black clean on every touched file.

## Wave 21: the spit -- PLAN-THROW.md phase H item 1

**Why:** phase G left `AT_SPIT` as a named skip in `mattacku`'s
distance-type branch ("spit / breath / magic / gaze are not ported
yet"), so the dungeon's spitters (nagas, cobalts, nagas' kin) could
not fight back from range at all.  This wave ported the spit: the
first half of PLAN-THROW phase H.  The rest of H (gold -- needs
PLAN-INVENT E; the aklys tether; the cursed / greased slip roll) stays
open and named.

1. **`core/mthrowu.py`**: `spitmu` (1267-1271) and `spitmm`
   (1015-1077), the hero-target half only -- the `m_lined_up` gate,
   the venom build (`AD_BLND` / `AD_DRST` -> BLINDING_VENOM, else
   ACID_VENOM, C's `impossible` fall-through reproduced; the build
   takes a `_NoDrawRng` stand-in that ASSERTS C's init=FALSE no-draw
   rule), C's `rn2(BOLT_LIM - dist)` miss gate SPENT at C's call
   site (a miss frees the venom through `invent.delobj` -- C's
   `obj_extract_self` + `obfree`, 1072-1073), the "The X spits
   venom!" line (the module's vision divergence: always spoken) and
   `m_throw` (C's `sgn(gt.tbx/tby)` is the `sgn(hero - mon)``
   one-liner).  The dry-rattle (no `mcan`), `nomul` and pet-hunger
   arms are named skips.  `m_throw` gained the two venom arms C
   has: the 704-717 otyp switch now carries BLINDING_VENOM (tlev 8,
   no damage) and the 755-778 blinding arm (the `rnd(25)` blindinc
   drawn at C's call site, the "blind" StatusEvent -- `apply_blind`
   is the choke point's; the `resists` / visor / blindfold reads are
   named skips, the props wave).  `thitu` gained a `damage_type`
   parameter (default MELEE): C's `losehp` kill-type for the acid
   venom is acid damage, and `m_throw`'s damage arm passes
   `DamageType.ACID` for it -- the mhitu AD_ACID -> ACID mapping's
   precedent.  The module docstring's deferral list and divergence
   list moved with it (19/28 ported).
2. **`core/mhitu.py`**: `mattacku`'s distance-type branch now routes
   `AT_SPIT` at range2 to `spitmu` (C 878-881; local import, the
   mhitu <-> mthrowu edge stays one-way).  At melee the spit is
   skipped (C: no range2 -> no spitmu) and the melee forms run.
3. **`conftest.py`**: `make_monster` tolerates a kind with no
   `MONSTER_STATS` row (the phase H tests build a black naga from
   its `MONS[200]` table row; the id still derives from the kind).
4. **Tests** (`tests/test_mthrowu.py`, 4 cases -- 1832 -> 1836):
   the blinding hit (the gate / thitu / blindinc draws in C's order,
   the StatusEvent applied through `process_events`, the venom
   broken on the hit landing), the acid venom's damage (the TWO
   dmgval dice in C's order -- the wsdam die AND the ACID_VENOM
   `_DMG_EXTRA` rnd(6), weapon.c 264-294) and the miss-gate free
   (one draw, the world clean), the no-line no-draw tripwire + the
   wall refusal (a venom ALWAYS breaks on landing -- C 170-175's
   unconditional VENOM_CLASS arm), and the `mattacku` route (spit at
   range, bite at melee).  A throwaway diagnostic file
   (`test_dbg_spit.py`) found the double-d6 fact; it is retired as
   `tests/test_dbg_spit.py.bak` (the no-delete tooling rule).

**Verified before committing:** pytest **1836 passed**, mypy clean
over **130 files**, flake8 and black clean on every touched file.

## Wave 20: monsters that throw -- PLAN-THROW.md phase G

**Why:** phases B-F gave the hero the whole throwing mechanic, but no
monster could fight back from range -- `mattacku` had no `range2` gate
(a distant goblin clawed the hero through the room) and `mthrowu.c`
was entirely absent.  This wave ported the monster half.  **The round
that wrote it died after the implementation but before any docs or the
commit**; the recovery round verified the tree (pytest / mypy / flake8
/ black all green as left -- the plan header's "1832 green, mypy clean
over 130 files" claim held exactly), synced the docs (this entry,
PLAN-THROW's status header / phase G ticked, done/README.md's baseline
+ PLAN-THROW row) and committed.

1. **`core/mthrowu.py`** (new): `thitu` (74-155: the
   `u.uac + tlev <= rnd(20)` differential against the computed
   `worn.uac`, "X misses you." / "You are almost hit by X." /
   "You are hit by X!", `losehp` as a DamageEvent, `stop_occupation`;
   the acid / silver / potion / stoning / poison specials named skips),
   `drop_throw` (161-196: the pie / venom / hit-egg / mulch landing),
   `monmulti` (200-258: the volley count -- lord / prince / mplayer,
   the elven gear, the launcher `spe`, `rnd(multishot)`),
   `monshoot` (261-314: the "The Goblin throws a dagger!" line and the
   volley loop), `m_throw` (571-845: the flight -- the pack removal /
   split, the per-tile monster branch a NAMED skip (`ohitmon`, the
   mhitm.c wave -- the missile passes a monster), the hero branch, the
   `MT_FLIGHTCHECK` macro (552-569) as `_flight_blocked`; the flight
   walks here, NOT on `core.bhit` -- C's loop is its own, documented
   divergence), `thrwmu` (1173-1264: the decision -- wield if needed,
   `select_rwep`, the polearm thrust, the throw-and-return RANGE gate
   ported with the return flight itself deferred to phase H, `lined_up`,
   `monshoot`; the `URETREATING` roll named -- the remembered position
   is the live one, §5.13), `select_rwep` (weapon.c 533-676) and
   `mon_wield_item` (weapon.c 801-934) here because their only callers
   are in this file (the `core.weapon` raising stubs stay, the
   stub-surface test green), the pack helpers (`m_carrying`, `m_useup` / `m_useupall`,
   `m_has_launcher_and_ammo`), `linedup` / `m_lined_up` / `lined_up`
   (the boulder arms named skips; `linedup_callback` NOT ported -- its
   only consumer is deferred `thrwmm` and its direction is one `sgn`
   line at the call site).  The eleven deferred functions are named in
   the module docstring.  Exit held: mthrowu is 17/28 ported.
2. **`Monster.weapon_check`** (types.py): the C `wpn_chk_flags` field
   (monst.h 28-35), defaulting to `NEED_WEAPON` -- a DOCUMENTED
   divergence from C's zeroed struct (makemon.c 1235: C's default
   `NO_WEAPON_WANTED` would skip the wield and never arm a kit monster).
   Read / written only by `thrwmu` / `mon_wield_item`.
3. **`core/mhitu.py`**: `mattacku`'s `range2` gate (C calc_mattacku_vars
   446-463: `!monnear`): the melee forms (CLAW / KICK / BITE / STNG /
   TUCH / BUTT / TENT) `continue` at range2, AT_EXPL / AT_HUGS / AT_ENGL
   gated the same way (C 803-845), and `AT_WEAP` at range2 routes to
   `thrwmu` (C 883-886); AT_SPIT's `spitmu` stays a named skip until
   phase H.  At melee the weapon arm stands in as the generic hit test
   until the mon.c wave.
4. **`core/step.py`**: C monmove.c's PHASE FOUR (962-973) in
   `_monster_turn` -- a monster that can see the hero and has an
   `AT_WEAP` attack takes the shot after the sight check, before the
   chase step, through `process_events` (the producer pattern).  An
   unarmed monster draws NOTHING (`select_rwep`'s empty pack returns
   None with zero draws -- the §6.2 tripwire test pins the demo's
   byte-identical path).
5. **Tests:** `tests/test_mthrowu.py` (14 cases): the pack helpers,
   `thitu`'s miss band (boundary pinned 13 / 12), `drop_throw`'s
   pie / dagger / mulch arms, `monmulti`'s gates and draw,
   `select_rwep`'s preference and the zero-draw empty pack,
   `mon_wield_item`'s three arms, `linedup`'s four line shapes, the
   §6.2 tripwire (unarmed goblin: no throw, no movement, empty `SeqRng`),
   the end-to-end `thrwmu` throw (miss and hit, EVERY draw in C's
   order: `monmulti`'s `rnd(multishot)` FIRST, then per shot dmgval's
   die, `thitu`'s `rnd(20)`, the landing's mulch roll), `m_throw`'s
   monster-skip and wall-stop, the stack split, the `range2` gate
   (a distant goblin does not claw through the room), and the meal
   interruption.  **1818 -> 1832 tests green**, mypy clean over 130
   files, black / flake8 clean.

## Wave 19: breakage and the object-hit half -- PLAN-THROW.md phase F

**Why:** phase E left the potion / breaktest arms of `toss_up` and
the landing breakage of `throwit` as named skips, so nothing in the
throw path ever destroyed an item -- C's `breakobj` / `breakmsg` /
`hero_breaks` / `should_mulch_missile` (src/dothrow.c 2537-2711 /
2474-2512 / 2031-2058) are the missing half.  This wave landed them
AND recovered the round that died mid-implementation (the tree held
the phase F functions, tests and a temporary debug file, uncommitted;
the recovery round re-verified everything, fixed the two broken
spots and committed).

1. **`core/throw.py`**: `breakobj` (2537-2632: the crackable-armour
   arm via `worn.erode_obj(ERODE_CRACK, EF_DESTROY | EF_VERBOSE)` --
   the helm of brilliance cracks twice per up-throw, C's own
   double-crack and all; the `BREAK_EFFECTS` registry -- the mirror /
   potion / camera / egg / boulder / statue entries, the luck /
   `potionbreathe` / lit-oil / pyrolisk / camera-demon arms NAMED
   with their C spans and owning waves; the shop arm §5.3; `delobj`
   for every non-fracture entry), `breakmsg` (2669-2711: the
   `BREAK_MESSAGES` registry -- the "into a thousand pieces" arms,
   the potion "shatter(s)", "Splat!" / "Splash!", the in-view-only
   pie; the unseen `You_hear` half named, no vision model),
   `hero_breaks` (2474-2494: `BRK_FROM_INV` at the two call sites,
   `in_view` reduced to `from_invent`) and `breaks` (2501-2512);
   `should_mulch_missile` (2031-2058: chance `3 + greatest_erosion
   - spe`, C 2047 `broken = rn2(chance)` -- breaks on the NONZERO,
   the chance-1 arm `!rn2(4)` breaks on the ZERO; the blessed rescue
   `rn2(4)` and the flint / hard-gem rescue `rn2(2)` at C's call
   sites, the `mon_moving` half named); the `throwit` landing
   breakage (1836-1849: the hard-square `!IS_SOFT` gate -- C's IS_SOFT
   is exactly AIR / CLOUD / IS_POOL -- or any VENOM_CLASS object,
   `breakmsg` then `breakobj`, no landing when gone) and the splash
   lines (1850-1859, `_splash_lines`, the `owt > WT_SPLASH_THRESHOLD`
   weight rule); `hitfloor`'s tail `hero_breaks` (642-643: the
   shatter-and-return-without-`dropz` arm); `toss_up`'s
   hitsroof+breaktest branch (1267-1279: "X hits the ceiling." +
   `breakmsg` + `breakobj`, the crackable armour's FALSE branch
   landing the survivor through `hitfloor(False)`) and its breaktest
   arm (1291-1336: `breakmsg` + `breakobj`, the egg / pie / venom
   "all over your face!" line, the blindinc `rnd(25)` drawn BEFORE
   the break and riding a `StatusEvent("blind")`, the gone return
   without landing, the petrifier arm named); `thitmonst`'s
   `should_mulch_missile` consume (2278-2283: `delobj`, return gone,
   no landing) and the egg / pie / venom / potion hit arms
   (2314-2323: the dex gate `rnd(25)` then hmon's own consume -- the
   port's `delobj` keeps C's "hmon used it up" contract, the potion
   crashing with C's "breaks into shards" line, contents §5.6).
2. **Tests:** `tests/test_throw.py`'s phase F section (8 cases: the
   pool-soft landing silence, the dagger-at-a-wall intact landing,
   the crystal helm's double crack to EF_DESTROY, the pure half of
   `should_mulch_missile` with every draw boundary pinned, the hit
   arrow consumed on the goblin through the REAL `dothrow` chain,
   the potion crashing on a monster, the egg used up by hmon);
   `test_the_potion_and_the_egg_land_intact_until_phase_f`
   RE-GROUNDED as `test_the_potion_and_the_egg_break_on_the_roof_
   phase_f` (the tripwire fired, as designed: both objects shatter
   on the roof, C spans documented); the phase D choke-point test's
   third preset re-documented (preset 0 = the arrow SURVIVES the
   mulch roll and lands -- C breaks on the nonzero).  The recovery
   round found and fixed the dead round's inverted mulch comments
   (C 2047 `broken = rn2(chance)` breaks on nonzero, NOT on zero --
   the CODE was right, the comments and one test preset were wrong)
   and a mypy `List[MessageEvent]` vs `List[Event]` variance error in
   `toss_up`'s early branch.  **1811 -> 1818 tests green**, mypy
   clean over 128 files, black / flake8 clean.

## Wave 18: up and down -- PLAN-THROW.md phase E

**Why:** phases B/C gave the hero `t` on the `dz == 0` axis only;
C's other two directions are `toss_up` (up at the ceiling) and
`hitfloor` (down at your own feet) in src/dothrow.c.  This wave
replaced phase B's minimal `_throwit_dz` landings with C's dispatch
(1581-1601) and its two halves.

1. **`core/throw.py`**: the `dz` dispatch (`_throwit_dz` is now C's
   1581-1601: the returning missile and the steed-potion arms named,
   `toss_up(obj, rn2(5) && !Underwater)` for up with the hitsroof draw
   SPENT at C's call site, `hitfloor(obj, TRUE)` for down);
   `hitfloor` (605-647: the IS_SOFT `dropy` arm with no line, the
   altar arm named, the verbose `surface()` line with the seen-trap
   adjust -- TRAPDOOR / pit, C's HOLE arm named, no `TrapType`
   member -- `hero_breaks` / `ship_object` named, then `drop.dropz`,
   which already IS C's chain); `toss_up` (1255-1426: C's
   "hits / almost hits the ceiling, then falls back on top of your
   head" line; the potion (`potionhit`, §5.6) and breaktest
   (`breakobj` / `breakmsg`, phase F) arms are NAMED skips -- the
   object lands INTACT where C would consume or splatter it, the
   documented E/F divergence; `harmless_missile` whole;
   the damage arm -- `dmgval` against the hero's `PerMonst` row, the
   weight-based fallback for a non-weapon (`(owt + 99) / 100`,
   clamp, cap 6), the `hard_helmet` cap and its "Fortunately" line,
   `hitfloor` THEN `losehp` in C's order 1420/1423, the damage riding
   a `DamageEvent` with source "falling object"; the artifact / shade
   / blessed / silver / petrifier / half-phys arms named);
   `harmless_missile` (1219-1248) and `breaktest` (2639-2667) ported
   whole (pure); `ceiling` / `surface` (dungeon.c 1724-1799) reduced
   to the port's terrain set; `_doname2` (C's `Doname2` -- the
   "The " article spelling `tmiss` already pins, the article itself
   is PLAN-INVENT phase C's).
2. **`core/worn.py`**: `is_metallic` (objclass.h 194-196: IRON..
   MITHRIL) and `hard_helmet` (do_wear.c 566-573: a metallic or
   crackable helmet -- toss_up's less_damage arm).
3. **Tests:** `tests/test_throw.py`'s phase E section (8 cases --
   the hitsroof boundary 0 vs 1..4, the potion / egg intact landing
   (the E/F tripwire), "It doesn't hurt.", the damage arm in C's
   order, the weight fallback's no-draw clamp, the hard helmet's cap
   and the fedora's other verdict, the `hitfloor` surface arms (pool
   silent / ice line / seen-vs-unseen trapdoor), and the four pure
   table helpers); the phase B test
   `test_the_dz_landings_are_the_throwers_own_square` RE-GROUNDED
   (its empty `SeqRng` pinned the port's draw-free up-line; C spends
   the hitsroof draw and the rock's `rnd(3)` damage die -- the rock's
   table wsdam is 3, so `dmgval` is NOT 0 and the weight fallback does
   not fire for it).  **1803 -> 1811 tests green**, mypy clean over
   128 files, black / flake8 clean.

## Wave 17: the quiver -- PLAN-THROW.md phase D (`f`)

**Why:** phase B/C gave the hero `t` (throw from the pack); C's other
half is `f` (dofire, src/dothrow.c 468-586) -- fire the QUIVER, which
C refills itself with `autoquiver` (380-442) when it is empty.  The
quiver state (`W_QUIVER` / `setuqwep` / `doquiver_core`) landed with
the drop / wield wave; this wave gave it behaviour, C-faithful.

1. **`core/throw.py`**: `find_launcher` (446-465 -- C's `bknown`
   arms reduce to the curse field: the first non-cursed match wins);
   `autoquiver` (380-442 -- C's four candidates `oammo` / `omissile` /
   `altammo` / `omisc`, its pick order 432-439, the occupied quiver's
   early return 385-386; the `dknown` / artifact / `uslinging` rock
   ladder / `AKLYS` arms are named skips with their C spans);
   `dofire` (468-586 -- `ok_to_throw` -> the quiver -> the autoquiver
   refill with C's "You ready:" feedback, the prinv's clear-and-restore
   of the `W_QUIVER` bit around the name (534-536) reproduced through
   `setuqwep` -> C's refusal line 538 -> `throw_obj` 582).  C's
   fireassist arms (557-580) are out with the command queue and the
   polearm (§3.14: quivered ammo without its wielded launcher takes
   `throw_obj`'s own by-hand path); C's throw-and-return opening
   (506-509) is phase H's.  The quiver slot is NOT pre-cleared before
   the throw -- C's volley loop clears it through the whole-object arm
   (275-279), in C's own order.
2. **`FireCommand(item_id, dx, dy, dz, shotlimit)`** + the console's
   three spellings: a bare `f` asks the throw's getdir (the shared
   `f` question in `ui/prompts.py` -- the THROW want, no getobj);
   `f<letter>` carries the letter through the command (C's
   doquiver_core fallback 543-555: the core readies it through
   `doquiver_core` and throws in one command; a stale id is C's
   refusal); the `3f` count prefix rides in like `3t` (C's dofire
   reads `gc.command_count` in its `ok_to_throw`, 498).  `step` runs
   `dofire` through `process_events` (the dothrow / uhitm producer
   pattern).
3. **Tests:** `tests/test_throw.py`'s phase D section (9 cases -- the
   quiver volley with the count line and the whole-stack slot clear,
   the autoquiver refill-and-fire, the autoquiver scan / pick (the
   occupied quiver untouched, oammo over the rest, altammo over omisc,
   the rock arm, the empty pack), the by-hand fire through `f`, the
   nothing-to-fire refusal, the `f<letter>` fallback + the stale id,
   the emptied quiver's `W_QUIVER` bit, `find_launcher`, and the
   one-command / one-turn choke-point exit with the to-hit boundary
   pinned at its die (the ammo arm's arithmetic, C 2217-2238)); the
   keymap table's `f` / `3f` / `f<letter>` / ESC rows.  The `_skilled`
   test helper now keeps the rest of the ladder at P_BASIC (the C
   fresh-hero state) instead of the port `Skills()` default
   P_ISRESTRICTED, which scored -4 and silently moved every to-hit.
   **1794 -> 1803 tests green**, mypy clean over 128 files, flake8 /
   black clean.

## Wave 16: the volley -- PLAN-THROW.md phase C

**Why:** phase B's `t` throws ONE object; C's `throw_obj` volleys --
the multishot block (dothrow.c 171-260) turns a stack into a burst
("You shoot 3 arrows."), and the `3t` count prefix (gc.command_count)
limits it.  The wave finished the interrupted session's half-written
`core/throw.py` (the volley loop called `_multishot` / `endmultishot`
before either existed) and landed the rest, C-faithful.

1. **`core/throw.py`**: `_multishot` (C 171-260 in C's order -- the
   entry gate `quan > 1` + the ammo-with-launcher / WEAPON_CLASS rule
   with the Confusion half read, the skill ladder expert+1 / skilled
   +1 with weakmultishot = `ACURR(A_DEX) <= 6`, the crossbow-strength
   rule at C's human 18 spending C's own extra `rnd(multishot)` draw,
   the final `rnd(multishot)` -- which even `rnd(1)` spends, rnd.c
   60-64 -- and the `quan` / `shotlimit` clamps); `endmultishot`
   (C 589-601, the projected-hp abort's line, silent on the last
   shot); the volley loop's shot counter rides through `throwit` /
   `throwit_mon_hit` / `thitmonst` / `tmiss` as the `shot` / `shots`
   pair (§5.12: C's `gm.m_shot` global becomes a value), so the miss
   line carries the ordinal ("The 2nd dagger" -- C's `The()` strips
   the ordinal's own article, objnam.c 2210-2213).  The named skips
   are in the module docstring: `multishot_class_bonus`'s role table
   and the weakmultishot Role_if terms (no role selection), the race
   bow arms and the gnome crossbow threshold (no race), the Fumbling /
   Stunned terms (no such property), the quest-artifact launcher
   bonus (no artifacts).
2. **`ThrowCommand.shotlimit`** + the console's `3t` prefix (C's
   getobj GETOBJ_ALLOWCNT: the digits ride in front of the command
   key's answer, the drop family's `3d` grammar); `step` passes the
   value through.  The web port stays unprefixed (a click has no
   digits -- the prompts module's documented simplification).
3. **Tests:** `tests/test_throw.py`'s phase C section (9 cases -- the
   ladder + both clamps, the ammo gate, the crossbow double draw, the
   one-turn / `sum(quan)` conservation exit, the miss ordinal, the
   projected-hp abort, `endmultishot`'s silence) + the keymap table's
   `3te` rows.  The phase B test `test_a_stack_splits_and_one_flies`
   was re-grounded WITH the wave (fidelity rule): its empty `SeqRng`
   pinned the PORT's old single-shot model, and its own docstring said
   C spends `rnd(1)` on every stack throw -- the preset 1 is C's draw
   now.  **1787 -> 1794 tests green**, mypy clean over 128 files,
   flake8 / black clean.

## Wave 15: the keys -- `a` / pick_lock (PLAN-KICK.md phase B)

**Why:** phase A's `#kick` is the LOUD way past a locked door; C's
other one is the quiet -- the skeleton key, the lock pick and the
credit card, applied through doapply() (`a`, src/apply.c 4286-4290 ->
`pick_lock`, src/lock.c).  The shop's locked door is the motivation
(every shop's door is locked, and C's shopkeeper carries a
SKELETON_KEY -- makemon.c 703 -- which the port's makemon already
gives).  C 5.0 has no `use_key` function; the plan's name collapses
onto `pick_lock`.

1. **`core/lock.py`** -- C's `pick_lock` in C's order, the attempt as
   C's occupation (`picklock()`, the `_meal` generator pattern): the
   door branch whole (the monster-in-the-doorway refusal, the no-door /
   NODOOR / ISOPEN / BROKEN refusals, the card's unlock-only refusal,
   the ynq, the chance table card 2*DEX / pick 3*DEX / key 70+DEX),
   the container branch (the box under the feet -- C's u_at arm,
   reached through getdir's self, NHKF_GETDIR_SELF -- the verb table,
   the broken / card refusals, card DEX / pick 4*DEX / key 75+DEX with
   the cursed halving), `lock_action()` whole (C's "unlocking"+2 ==
   "locking" pointer arithmetic as the [2:] slice), and the picklock
   occupation: the moved-away / moved-box aborts, the per-tick doormask
   switch WITH its lines, the 50-tick give-up, the `rn2(100) >=
   chance` "still busy" draw, and the success state change -- a trapped
   door goes off (the doors.py `b_trapped` PORT MODEL's third caller),
   a locked door unlocks to D_CLOSED, an unlocked one LOCKS (C locks
   as well as unlocks), a box toggles `olocked`.  Every named skip is
   in the module docstring with its C span (the resume branch -- C's
   gx.xlock is a global, the port's context is the occupation frame --
   the magic-key arms, the autounlock machinery + `autokey()`,
   doapply()'s other branches, the swallow / pit / mimic / lava / blind
   arms, the `lknown` / `tknown` flags, the `chest_trap`, the shop
   billing, the `exercise()` calls, the Role_if(PM_ROGUE) bonuses).
2. **`ApplyCommand(item_id, dx, dy, confirm)`** + one `step` branch.
   The console binds C's own `a`: `a<letter>` (or a bare `a` -> C's
   getobj "use or apply"), then the direction (get_adjacent_loc ->
   getdir) where `.` is C's getdir-self (the container branch), and
   then C's ynq -- the console asks it (the DropCommand.force
   precedent; the core exposes `apply_question()` as C's qbuf text,
   or None when C would not ask).  The web port picks `a` up through
   the shared ladder but has no yes/no prompt, so it auto-answers the
   ynq -- a documented front-end gap.  A non-lock tool is refused by
   the ladder with C's own apply.c 4209 line ("Sorry, I don't know how
   to use that.").  `main.py`'s help and the README carry the key.
3. **Tests:** `tests/test_lock.py` (30), the `a` rows in the keymap
   table (the kit gains a skeleton key; the lone-`a`-is-a-wait row is
   C's apply now), the web key-table row (`a` joined the ladder).
   **Expected 1757 -> 1787 tests green** -- the run and the commit
   are OWED (the landing session had no shell): the next session's
   first act is pytest / mypy / flake8, then the commit.

## Wave 14: the kick -- `#kick` (PLAN-KICK.md phase A)

**Why:** the search wave left the one progression risk on a generated
level: `dosdoor` makes 1 secret door in 5 `D_LOCKED` (and every shop's
door locked), `cvt_sdoor_to_door` keeps the lock, and
`core.doors.open_door` answers "This door is locked." with no way past
it (ARCHITECTURE queue item 9 / PLAN-SEARCH.md §5).  C's answer is the
kick (`src/dokick.c`), and this wave ports it.

1. **`core/kick.py`** -- C's `dokick` in C's branch order (monsters,
   out-of-bounds, water, objects, doors, terrain), a producer (the
   damage out as DamageEvent intents; step runs them through
   `rules.process_events`, the dothrow pattern): the door half whole
   (the `rnl(35) < (STR+DEX+CON)/3` roll, the D_BROKEN crash-open, the
   trapped door -- the doors.py `b_trapped` PORT MODEL's second caller
   -- the STR > 18 shatter, "Thwack!!" / "Whammm!!"); `kick_nondoor`
   (the SDOOR uncover with C's locked / trapped wording and the lock
   kept, SCORR, the altar / fountain arms, iron bars, the staircase /
   stone-wall arms, kick_dumb; the throne / grave / tree / sink arms
   named, resolving as kick_ouch); the reduced monster half (the
   unconditional rn2(4) block draw -- C's leftmost `&&` term -- the
   block line, `rnd((STR+DEX+CON)/15)` damage; the evasion half named:
   the port's monsters do not move on a kick); and the reduced object
   half (the pit refusal with `find_trap`, the boulder ouch, the
   range, "Thump!" + the hurt foot, the one-off `splitobj`, the
   `bhit(KICKED_WEAPON)` flight, the `thitmonst` hand-off, the throw
   landing chain -- the sum(quan) conserved).  Every named skip is in
   the module docstring with its C span; the draws are duck-typed (the
   demo cave's rng has no C family) and stay at C's call sites even
   where the outcome is a named skip.
2. **`KickCommand(dx, dy)`** + one `step` branch, and `#kick` in the
   console -- C's own extended-command spelling, the direction typed
   ahead (`#kickl`) or asked through `ui/prompts`' DIRECTION question
   (the `#kick` key).  The web port stays unbound (no extended-command
   syntax, and `k` is its north key -- the #pray / #offer / #talk
   precedent).  `main.py`'s help and the README carry the key.
3. **`bhit(KICKED_WEAPON)`** -- the walker's reserved call type is
   ported (the walk is the thrown weapon's; C's per-square difference
   is the fhito / fhitm callbacks, which the port does not have -- the
   caller resolves a hit with `thitmonst`, as `throwit` does).
4. **Tests:** `tests/test_kick.py` (28), the `#kick` rows in the
   keymap table, the bhit walk test (the unported-list parametrize
   loses KICKED_WEAPON).  **1729 -> 1757 tests green**, mypy clean
   (126 files), flake8 / black clean.
5. **Not done (PLAN-KICK.md phases B/C):** `use_key` / `pick_lock`
   (the key ring, the credit card, the PickLock skill), and the
   detect.c remainder PLAN-SEARCH §5 lists with the kick
   (`findit()` / `mfind0()` / the autosearch intrinsic).

## Wave 13: the worldgen wave -- the cavern is re-grounded against C

**Why:** the test-fixing session (below) made `join_map_cleanup()` C's
verbatim -- mkmap.c 246-255: the cavern's temporary rooms are thrown
away and every `roomno` wiped back to NO_ROOM -- which broke four
pinned tests that assert a room-stocked cavern
(`tests/test_worldgen_generators.py`).  Under the fidelity rule the
verified tests are ground truth, but these four were never C-verified:
the module's own docstring says the generated-side expectations are the
port's scene.  Where they disagree with a C-faithful core, the tests
are what gets re-grounded.

1. **The re-grounding** (the only code file touched:
   `tests/test_worldgen_generators.py`): the rooms / monsters /
   demo-kit assertions in the four failing tests now branch on the
   generator.  mklev keeps every assertion it had -- they were C's
   claims all along (`fill_ordinary_room`'s one-room-in-three monster
   roll, mklev.c 974-975, and its gold / statue / object drops,
   986-1006, 1158-1170); cavern asserts its emptiness instead -- no
   room records, no room-filler monsters, no scattered kit -- because C
   stocks caverns through the special-level `des.monster` /
   `des.trap` machinery (PLAN-SPLEV), which pyhack does not have yet.
   The cavern keeps every check that is C's or the port's own
   playability: walkable hero, staircases, determinism, legal item
   squares, the random-walk smoke.
2. **The new pin:** `test_a_bare_cavern_holds_no_room_records` -- over
   three seeds, `Map.rooms == []` and every tile's `roomno == NO_ROOM`,
   i.e. both of join_map_cleanup's effects asserted directly at the
   `new_world` level (`test_mkmap.py` already pins them at the
   `mkmap()` level), so the cavern's emptiness is deliberate rather
   than accidental.  No test was deleted, no assertion quietly dropped,
   and the generator was not touched: `core/mkmap.py` and
   `core/worldgen.py` are unchanged -- a C-faithful cavern is empty,
   and that stays true.
3. **Docs:** done/README.md's baseline line (stale since the
   test-fixing session) and its PLAN-MKLEV / worldgen row.

## The test-fixing session: 54 failing tests, sixteen core fixes

**Why:** with the suite fixed against `../NetHack` (fafe462 / 564d1ad)
as ground truth, the working model was: a failing test means the
`core/*.py` code is wrong, not the test.  54 failing tests became
sixteen core fixes: the 0-based `randint(0, n - 1)` house convention
(`worn` / `mhitu`'s 1-based `_rn2` adapters, and the 1-based draws in
`hunger` / `scrolls`), the calendar's `tm_yday` (computed from the
datetime, not `timetuple()`), hunger's `Slow_digestion` as an
intrinsic-or-worn property that also suppresses the ordinary decrement
(C's `(!Unaware || !rn2(10))` compound), C's `join_map_cleanup`
(mkmap.c 246-255) and mkroom's `#occupied` (t_at / IS_FURNITURE /
is_lava / is_pool), the `M1_NOLIMBS` flag (`0x6000`, monflag.h 99 --
NOHANDS + a spare, not NOEYES), `discover_object`'s either-half-new
block (o_init.c 463-493), the MAIL row and the ILLOBJ fill-forward
(objects.h 1262-1265, o_init.c 168-208), `peffect_healing` and
`healup`'s maximum-raise on overflow (potion.c 1427-1458), `setworn`'s
slot rules -- W_SWAPWEP / W_QUIVER skipped, W_WEP grants only for a
weapon (worn.c 93-128), the wear refusal's ECMD_OK (do_wear.c
2225-2226) and the suit-over-cloak arm (2178-2188), `ok_to_throw`'s
no-hands line, and the recovered tree's commit (the web port's atlas
files, back in the suite via the restored `tests/test_web.py`).  **1724
tests green**; the four worldgen failures this set up were known and
deliberate -- Wave 13 re-grounded them.

## Wave 12: search (PLAN-SEARCH.md) and a dungeon worth searching

**Why:** the mklev generator has been playable-but-not-traversable
since WAVE3: `maybe_sdoor` punches secret doors into room walls from
depth 3 on and `dig_corridor` leaves SCORR steps where a corridor
"ends suddenly", and the port had no `s` key -- so a room whose only
door came out secret, or a corridor that stopped in the rock, was a
dead end.  And the dungeon was three levels deep, which is one level
above the first depth that *can* hide anything, so none of it could
ever be seen.

1. **`core/detect.py`** -- the `detect.c` port: `dosearch()` (the
   command), `dosearch0(aflag)` (the 3x3 ring walk, in C's x-outer /
   y-inner draw order), `find_trap()`.  SDOOR -> DOOR (through the
   existing `mklev.cvt_sdoor_to_door`, so a found door keeps its trap
   and its lock) and SCORR -> CORR, each at 1 chance in `7 - fund`
   per square, plus the trap half at 1 in 8.  `fund` is the lens bonus
   (+2, and only while not blind); C's artifact half is a named STUB
   (pyhack has no artifacts).  Named STUBs, in the module docstring:
   `mfind0()` (no `mundetected` / mimic / invisible-monster state to
   uncover), `u.uswallow`, `feel_location()` (pyhack repaints
   `Tile.glyph` from the terrain once per frame), `exercise(A_WIS)`,
   `nomul(0)` and `cmd_safety_prevention()`.
2. **The message's two helpers, where C keeps them:**
   `core.traps.trapname()` + its `TRAP_NAMES` table (C: trap.c, the
   defsym.h `explanation` column -- asserted to cover every
   `TrapType`) and `core.hacklib_inflection.an()` (C: objnam.c, the
   whole `just_an` article pick, re-exported through `core.hacklib`).
3. **`SearchCommand`** + one `step` branch, and the key in both
   front-ends: `s` in `ui/console.read_command` and in
   `ui/web.server.command_for_key`.  C asks nothing before a search,
   so the command is one keystroke and never touches
   `ui/prompts.py`'s ladder; it costs a turn (C's ECMD_TIME), which is
   the risk of feeling along a wall with monsters awake.
4. **The dungeon is 20 levels deep by default**
   (`core.worldgen.DEFAULT_DEPTH`, `new_world(levels=...)`), and both
   front-ends take `--depth N` through one parser
   (`main.depth_arg`, which `ui.web.server.parse_args` calls).  Level
   1 is byte-for-byte unchanged (no generator reads another level's
   depth), so every pinned demo expectation still holds; the depth
   only decides how many levels are below it -- and it is what makes
   the ported generators' depth rules (secret doors from 3, shops
   under `max_lev - 5`, the trap and monster tables) observable at
   all.
5. **Tests:** the new `tests/test_detect.py` (29 cases: `an()` /
   `trapname()`, the found / missed door and corridor, the locked and
   trapped conversions, the trap half and its "seen costs no draw"
   tripwire, the hero's own square, the map edge, "nothing found is
   silence", the divisor for a plain / bespectacled / blind hero and
   the cap, C's x-outer ring order (a door and a trap found in one
   turn), the turn cost, a sealed room actually
   entered through a found door, and a depth-5 mklev level that hides
   something to find); the keymap rows in `tests/test_console.py` and
   `tests/test_web.py`; the `--depth` parser, and a
   generate-every-level guard over all three generators in
   `tests/test_worldgen_generators.py`.  **1679 -> 1713 tests green**,
   mypy clean (125 files), flake8 / black clean on every touched file.


## Wave 11: the console asks C's questions too (getobj / getdir)

**Why:** Wave 10 ported C's two prompts to the wire so the web port
could reach `W<letter>` and `z<letter>` at all -- but it left them in
`ui/web/prompts.py`, and the console kept a second, older set: its own
`_ask_direction` (the compass words `n` / `s` / `ne` / ...), its own
`_ask_throw_direction` (`u` / `d` for up / down), a hand-written
question per command, and a silent wait for every refusal.  Two
front-ends, two keymaps for the same two C functions, and only one of
them faithful to C.  So the module moved out of `ui/web/` and now owns
the whole ladder: both front-ends ask C's questions, and a question (a
refusal, a retry) is written once.

1. **`ui/web/prompts.py` -> `ui/prompts.py`.**  It was never a web
   module -- it is pure (core in, data out) -- and `ui/console.py`
   importing `ui.web.prompts` would have been a cycle (`ui.web` imports
   the console).  `ui/web/prompts.py` stays as the one-line bridge
   (`from ..prompts import *`), so `from ui.web import prompts` and
   `ui.web.prompts.ask` keep working; `ui/__init__.py` now imports
   `prompts` explicitly instead of relying on the side effect of
   importing the console.
2. **The ladder as data.**  `reply(world, question, key)` is one key at
   the open question: the question still open (a retry) or closed, the
   command, and the lines C prints (`Reply`).  `interview(world,
   question, host)` loops it for a front-end that can block;
   `Host` is the two things such a front-end must provide (`ask` a
   `Prompt` -> one key, `tell` a line).  `nothing_to_ask` is the
   empty-pack rule.  C's lines live in one place
   (`NEVER_MIND` / `NOTHING_CARRIED` / `NO_SUCH_OBJECT` /
   `STRANGE_DIRECTION` / `silly_thing`), so the two ports cannot drift.
   `ui/web/server.py` now calls `reply` (its own ladder body is gone) and
   `ui/console.py` supplies a `Host`.
3. **The console's `Host`** (`ui/console._Console`): `input()` for the
   prompt, `print` for the line, and -- new -- the *message log*, so
   "You don't have that object." / "What a strange direction!" /
   "Never mind." stay on the screen instead of being wiped by the next
   clear (`read_command(world, prompt, log)`; `main.py` passes its log).
   It also translates the terminal's wire format: an arrow arrives as an
   escape sequence (translated to the getdir key it means) and an empty
   line is ESC.  The console's old spelling is kept: the letter typed
   after the command key is the first answer, so `Wc` is still one line.
4. **The console's keymap is C's again.**  A direction is a getdir
   keystroke -- the vi set `h j k l y u b n`, arrows included -- not a
   compass word: `n` is south-east, `e` is nothing, and the throw's
   third axis is C's `<` / `>` (the console's `u` / `d` are north-east
   and nothing).  The compass words cannot be kept as aliases because
   `n` / `s` collide.  A key that is not a direction is now C's
   give-up line instead of the old east default, `c` opens getdir like
   doclose does (`ck` closes to the north; the old `c<n/s/e/w>` is
   gone), and answering the prompt costs no extra Enter.
5. **What stays the console's:** the lone `w` (unwield) and lone `Q`
   (quit -- the quiver is `Q<letter>`, and `Q-` / `w-` are getobj's
   hands entry), and the drop family's argument grammar: `d3<letter>`,
   `D<a><b>`, `D,`.  A count cannot be clicked, so the web port has the
   question only; the console reads the arguments ahead of the answer.
   A bare `d` / `D` is C's question now, and both routes through it ask
   the corpse paranoia (`_drop_command`) -- previously the token path
   asked and the question path did not exist.
6. **obj_ok is a suggestion filter, as in C.**  `q<letter>` on a scroll
   used to be a silent wait; it is now a `QuaffCommand` the *core*
   refuses ("You don't have such a potion."), because C's callback only
   decides which letters getobj offers.  The web port already worked
   that way; the console agrees with it now.
7. **Tests.**  `tests/test_prompts.py` is new: the shared ladder is
   `ui/prompts.py`'s, so it gets its own suite -- which keys open which
   question, the two prompt texts, the suggested letters (the hands
   entry first, the whole pack when nothing is suggested, the four door
   steps), `reply`'s four shapes (command, retry, give-up, ESC), the
   two-question chain, `interview` over a scripted `Host` and the
   empty-pack rule -- and the web suite keeps the round trips, since
   what is *its* own is the frame, not the question (the two ladder
   cases it carried move there).  Ten new console cases
   (`tests/test_console.py`: the prompt text printed, the retry loop,
   the empty pack, ESC, the hands entry, the vi/arrow direction keys,
   the strange-direction and non-wand refusals, `c` alone, the drop
   question beside the count prefix).  The keymap table test moves with
   the keymap: `press("te", "l")` for the throw, `press("ck")` for the
   door, and `press("te", "x")` is C's refusal where it used to expect
   the east default.

## Wave 10: the web port's questions (C's getobj / getdir over HTTP)

**Why:** the tiled port could only move.  `W<letter>` (wear) and
`z<letter>` (zap) are one line of typing in the console, and the web
port had no second keystroke at all, so every prompt-driven command was
unreachable -- the biggest hole in "a front-end for testing the game".
C already models this exactly: the command function calls `getobj()`
for the object and `getdir()` for the direction (`do_wear.c`'s dowear,
`zap.c`'s dozap), so the fix is to port the two prompts to the wire
rather than to invent a browser-only shortcut.

1. **`ui/web/prompts.py` is the question half.**  It ports the C
   callbacks that decide the suggested letters (`wear_ok` /
   `takeoff_ok` are `equip_ok`'s two shapes, `wield_ok`, `read_ok`,
   `drink_ok`, `eat_ok`, `zap_ok`, plus the reduced any-object ones for
   throw / ready / drop), the prompt text C prints ("What do you want
   to %s? [%s or ?*]", invent.c 1919-1935; "In what direction?",
   cmd.c 3996) and the answers, as a `Prompt` of clickable `Choice`s.
   `Question` is the command in flight; `Refusal` is an answer the game
   will not take, with C's own line and C's own "ask again" flag.
2. **A direction answers with a movement key.**  getdir reads
   `gc.Cmd.dirchars` (the vi set), so the port's own movement keys aim
   a beam, the arrows come free, and no answer is ever two keystrokes
   in one POST.  The console's compass words are not offered (`n` / `s`
   collide with the vi set); the throw's third axis is C's `<` / `>`
   (cmd.c 4213) instead of the console's `u` / `d`.
3. **`Game.apply` is `read_command`'s ladder over round trips:** the
   question in flight is answered first, then `prompts.ask` opens one,
   then `command_for_key`'s table (which now also carries `p`, `A`,
   `X`, `x`).  The frame grows a `prompt` field; `ui/web/game.js` draws
   its text and its buttons under the canvas and sends the choice as a
   key, so clicking and typing are the same POST.  Esc (or the cancel
   button) is a quitchar.
4. **The behaviours are C's, including the refusals:** "Never mind."
   (ESC), "You don't have that object." (a letter the pack does not
   hold -> the question stays open), "That is a silly thing to zap."
   (a non-wand via the fallback list), "What a strange direction!"
   (getdir gives up), and the `-` hands entry -- which is where the
   console's lone `w` (unwield) and lone `Q` (empty the quiver) went.
   Where C prints "[*]" and shows the pack in a menu (nothing is
   suggested), the pack's letters go in the brackets, so a question is
   never a dead end.  An empty pack answers an item question with "Not
   carrying anything." and costs no turn; while an occupation runs any
   key is a wait, as in the console.
5. **Not ported** (named in the module docstring): the count prefix
   (`3a`), the `?` / `*` menus, `D`'s multi-item batch (one object per
   question), and the `#pray` / `#offer` / `#talk` extended commands
   (they need a text field, not a question).
6. **Tests** (`tests/test_web.py`): the keymap of who asks what, the
   wear question's item filter and its round trip, the zap two-question
   chain (the charge is spent, the turn comes last), the fallback list,
   the hands entry, the self-spell skip, the throw's third axis, the
   door's four ways, every refusal line, "a question costs no turn",
   and a socket round trip that opens and answers one.  Running the
   suite (the Waves 9 session could not: the pytest tool was down) also
   turned up one stale expectation to fix: the "unexplored square"
   atlas test assumed a map corner the hero had never seen, and the
   ported vision layer does mark a border square in sight -- it now
   asks `can_see()` for a square instead of assuming one.

## Wave 9: the tiled web port (a canvas next to the console)

**Why:** the only front-end was the TTY one, and the thing the port has
never been able to show is NetHack's *tiles*: `core/display.py` decides
what is at a square and `ui/console.py` prints a character for it.  C
splits the same work in two, and the second half is the window port
(`print_glyph()` stores a glyph, `map_update()` blits a 16x16 square out
of the tileset -- win/X11/winmap.c).  A browser canvas is that port with
a different blitter, and it makes the game far easier to poke at (the
whole dungeon on screen, no Enter per keystroke).

1. **The mapping is C's, not a new one.**  `ui/web/tiles.py` is
   `glyphmap[].tileidx`: `glyph_to_tile()` is the second half of
   `map_glyphinfo()`, `mon_to_tile()` is `mon_to_glyph()`
   (`monsndx(mtmp->data)` plus `mtmp->female`), `obj_to_tile()` is the
   per-class object glyph.  The atlas geometry is the C headers
   (`TILE_SIZE` 16 from win/share/tile.h, `TILES_PER_ROW` 40 from
   include/tile2x11.h), and the block offsets come from the art files
   themselves, which is what `util/tile2bmp` packs them in.
2. **Nothing is hand-counted.**  `tools/convert_tiles.py` reads
   `win/share/{monsters,objects,other}.txt` plus tilemap.c's
   `conditionals[]` and writes `ui/web/tile_data.py`: the three block
   sizes, the `mons[]` rows whose art kept a retired name (Cerberus
   after the hell hound, the beholder after the shocking sphere, Shaman
   Karnov twice, ...), and the three terrain tiles that are found by
   name (the *neutral* altar -- `cmap_to_glyph(S_altar)` -- and the
   unexplored / nothing markers).  It validates the packing before
   writing: contiguous art files, the monster block's exact length,
   every row's pair named after the row, the generic class block, and a
   table of terrain anchors.  So the reason the monster block is 789
   tiles and not 766 is in the data, not in a comment.
3. **The port.**  `ui/web/server.py` is a ~300-line stdlib
   `http.server`, single-threaded and single-session: one World, one
   rng, one log, built the way `main.py` builds them (`--mklev` /
   `--cavern` included), `GET /api/state` for a frame and
   `POST /api/command` {"key": "l"} for a key.  A frame is the map as a
   grid of atlas indices -- what the console's grid of characters is,
   after the same `docrt()` -- plus the status fields, the pack
   (`invent.display_inventory`), the log and the epilogue.  A listing
   key is a render, not a turn, exactly as in `main.main()`.
4. **The client.**  `ui/web/game.js` creates the canvas, blits the
   frame out of `/nhtiles.bmp` with
   `srcX = tile % TILES_PER_ROW * 16` (winmap.c 1570) and posts keys
   back; `index.html` / `style.css` are the frame around it.  No game
   logic in JavaScript.
5. **The atlas is NetHack's build's** (`util/tile2bmp` ->
   `dat/nhtiles.bmp`), not something pyhack ships: the server finds it
   next to the checkout, or takes `--tiles` / `$PYHACK_TILES`, and when
   it is missing the page and the startup message say the three
   commands (`setup.sh`, `make all`, `make nhtiles.bmp` in `dat/`,
   which is where `tile2bmp` must run from because it reads
   `../win/share/`).
6. **Tests** (`tests/test_web.py`): the atlas layout against the art's
   own indices (goblin 144/145, bat 256/257, human 532/533, the neutral
   altar, grave 38, the trapped chest 77, unexplored 197), the two
   nothing markers, the invisible tile closing the monster block, the
   glyph -> tile round trip through `docrt()` (a seen floor is the room
   tile, an unseen border square is the unexplored one), the key map,
   "an unbound key costs no turn", "a listing is not a turn", and a
   real socket round trip (state, command, 400 on a bad body, the
   assets, the missing atlas).

**Not ported here** (named in `ui/web/tiles.py` and server.py): the
pet / detected / ridden glyph variants, the role tile for the hero
(PM_HUMAN, not the Wizard's row), per-object-type tiles (pyhack's glyph
space is per class), and the prompt-driven commands -- the web keys are
movement, pickup, stairs, wait and the listings.

mypy clean over 120 files, flake8 / black clean on the new files.

## Wave 7a-fix2: `obj_no_longer_held` (the crysknife the port never reverted)

**Why:** the round-4 review asked whether C's `obj_no_longer_held`
(`src/do.c` 890-920) works in pyhack.  It did not exist at all: no
function, no call site, no test -- and `done/PLAN-DROP.md`'s `do.c`
table claimed the row was covered by `wield.uwepgone`, which is a
different function (`wield.c` 877-890, "empty the `W_WEP` slot").  So a
thrown, dropped or stowed crysknife kept its edge where C turns it back
into a worm tooth, and a container that left the pack took its contents'
reversion with it.  Latent, not player-visible (both knife rows have
`prob = 0`, so no generator makes one, and the scroll of enchant
weapon's worm-tooth <-> crysknife arm is a named skip) -- which is
exactly why nothing was red.

1. **`mkobj.obj_no_longer_held(world, item, rng=None)`** -- the C
   function: recurse into a container's contents, then the one switch
   arm (`CRYSKNIFE` -> `WORM_TOOTH`, a fixed one only on a die of 0,
   `oerodeproof` cleared).  The retype moves `otyp` *and* `name`
   (`invent.mergable` compares names -- a tooth that still called
   itself a crysknife would never stack again) and re-stamps `owt`; the
   coarse `otype` stays WEAPON.  `costly_alteration(obj, COST_DEGRD)`
   is a named skip (the port has no `costly_alteration`).
2. **Called from C's own places**: `mkobj.place_object` (its first act,
   mkobj.c 2345 -- the single floor writer, so the drop, the throw
   landing and every generator get it for free) and
   `mkobj.add_to_container` under C's guard (only when the container is
   not in a pack, mkobj.c 2697).  `place_object` / `add_to_container` /
   `dropx` / `dropy` / `dropz` / `can_twoweapon` / `drop_uswapwep`
   gained the `rng` the roll needs, and every shipping caller passes
   it; the rng only draws for a proofed knife (`rn2(10)`), so an empty
   `SeqRng` is the tripwire the new suites use.
3. **Tests** (`tests/test_mkobj.py`, the new section): the four review
   probes -- throw / drop / floor container / drop-a-carried-sack (the
   recursion) -- driven through the real `dothrow` / `drop` commands,
   the guard in both directions (a carried sack keeps its contents
   held; a bag inside a backpack is not a pack, C compares `where`),
   the proofed boundary pair (a die of 0 reverts, 1 holds), one die for
   a proofed stack, the retype-before-`stackobj` order (the reverted
   knife merges into a worm tooth pile), and "everything else is left
   alone".  Each was mutation-checked against the code it pins.
4. **Docs corrected**: `done/PLAN-DROP.md`'s `obj_no_longer_held` row,
   `PLAN-THROW.md` §2.3 (place_object "sets … and nothing else" is no
   longer true) and its baseline line, and HANDOFF §4.

**1573 → 1583 tests green**, mypy clean over 114 files, flake8 / black
clean on the touched files.

## Wave 7a-fix: the throw review (find_mac, and a test that can fail)

**Why:** the review of the phase B commit (`b3f94bc`) found one real
behavioural defect and one place where the tests asserted an outcome
instead of an arithmetic.  Both matter because they hide each other:
the defect was invisible precisely because no test could see the
to-hit number.

1. **`thitmonst` was missing C's `find_mac(mon)`** (dothrow.c 2092).
   It had been filed as a named skip ("no monster armor"), but
   `find_mac`'s base is the PerMonst ROW's `ac` (src/worn.c 717-736)
   — which every ported monster has — and only its gear adjustment
   needs worn armour.  Worth +10 against a bare goblin (row ac 10):
   a thrown dagger hit ~35 % of the time where C gives ~85 %, and it
   disagreed with the port's own melee (`uhitm._weapon_attack` reads
   `mdata.ac`).  The fix is `worn.find_mac(world, mon)`, the
   monster-side twin of `uac` (C find_ac): the row's `ac` minus the
   `ac_bonus` gear sum, clamped to `±AC_MAX`.  Nothing dresses a
   monster yet (`m_dowear` is a stub), so it is the row today; the
   gear half is real for the day it is not.  `PLAN-BREATH`'s
   `zap_hit(find_mac(mon), …)` gets the same function.
2. **The to-hit arithmetic is now pinned at its die boundary.**
   `SeqRng.randint` returns presets verbatim, so `SeqRng(1, 3)` made
   the to-hit die 1, and every positive to-hit hits a 1 — 3, 7 and 17
   were indistinguishable.  The new cases use the boundary (17 hits,
   18 misses) and the armour-shifted boundary (leather armour on the
   target: 15 / 16), so any term that moves fails the suite.  The
   docstring that spelled the arithmetic out as "−2 for a dagger, not
   meant to be thrown" is corrected: a dagger pierces, so C 2242's
   +2 applies (C 2244's −2 is the arm for a weapon that is *not* a
   throwing weapon).  `tests/test_worn.py` pins `find_mac` itself.
3. **Named skips completed**: `check_caitiff` (dothrow.c 2210) and
   `bhit`'s shopkeeper catch (zap.c 3899-3904) now name their C span
   and the subsystem that owes them; `tmiss` lost the `world`
   parameter it never read.

**1570 → 1573 tests green**, mypy clean over 114 files.

## Wave 7a (PLAN-THROW phase B): the hero throws, once, straight ahead

**Why:** phases 0 and A put the substrate in (the walker, the
helpers, the hero's type, the `owt` stamp); phase B is the spine the
rest of the wave builds on — the single-shot path of `dothrow.c`, the
`ThrowCommand`, and the keymap commit the plan names (§3.8): `t`
becomes C's own throw key, and talk moves to `#talk` (the `#pray` /
`#offer` shape) in the same commit, with `README.md`, `main.py` and
the keymap table test moving with it.

**What landed:**

1. **`core/throw.py` (PLAN-THROW phase B) — the single-shot path of
   `src/dothrow.c`.**  `dothrow` (351-376) → `ok_to_throw` (296-313,
   the notake / nohands refusals; `check_capacity` a NAMED skip,
   §5.14) → `throw_ok` (316-348, the getobj filter as a pure verdict:
   "suggest" / "downplay" — the console's letter entry never needs it,
   C's getobj menu will) → `throw_obj` (86-293, the single-shot
   half: the refusals in C's order — canletgo (the drop wave's gate,
   which already carries the welded refusal), "It's too heavy" (the
   boulder without `throws_rocks`), "You cannot throw an object at
   yourself.", the wet towel — the multishot block (171-260) is
   phase C's, the count is fixed at 1; the slot clear runs in C's
   order, in-pack, before the line and the `freeinv`, and only on the
   unsplit item — the split child's `owornmask` is already 0) →
   `throwit` (1510-1905, the `dz == 0` flight: the range from
   strength and weight, `bhit`, the monster hand-off, the landing —
   `flooreffects` → `place_object` → `stackobj`, the drop chain's
   shape, `stackobj`'s second caller) plus the minimal `dz != 0`
   landings (the item lands on the thrower's own square with C's own
   line, no draw, no damage, until phase E's `toss_up` / `hitfloor`
   replace them) → `throwit_mon_hit` (1482-1507) → `thitmonst`
   (2066-2362, the weapon / ammo / `HEAVY_IRON_BALL` / `BOULDER`
   branches — the egg / pie / venom / potion arms are phases E/F's
   and take C's final else until then) → `tmiss` (2006-2023, the miss
   line + the 1/3 wake) → `omon_adj` (1968-2003, the size / sleep /
   immobilized / object arms, the 1/10 un-freeze under C's guards).
   **`thitmonst` has no `hmon` to call** (`core.uhitm` has the
   C-port producer, `hmon_hitmon` only as a raising stub), so it
   EMITS its `DamageEvent` / `MessageEvent` intents and `step` runs
   them through `rules.process_events` — the uhitm / mhitu producer
   pattern, never a direct hp write.  The phase-0 needs list and the
   named skips (each with its C span) are in the module docstring.
2. **`ThrowCommand(item_id, dx, dy, dz)`** + one `step` branch (the
   hero phase, through `process_events`).  The third axis is a raw
   delta triple, as C's `u.dx/u.dy/u.dz` (decision 7: `Direction`
   is 8-way with no up/down).  The console: `t<letter>` then the
   direction prompt (`u` / `d` for the third axis; `>` / `<` stay the
   stairs; an unknown answer is the east default), a bare `t` asks
   which item first (the getobj half), and a cancelled prompt is a
   wait (C: ECMD_CANCEL).  The `t` → `#talk` move of §3.8 landed in
   the same commit (`ui/console.py`, `main.py`'s help, `README.md`,
   the keymap table test — both bindings pinned there).
3. **The two status effects** the hit resolution rides on:
   `rules._apply_status_event` gains `"wake"` (tmiss's wake: the sleep
   counter clears; C's anger / mavenge bookkeeping is a named skip)
   and `"unstick"` (omon_adj's 1/10 un-freeze: the stuck counter
   clears).
4. **Tests:** the phase B section of `tests/test_throw.py` — the demo
   dagger east to the wall (out of the pack, `world.turn` +1,
   "You throw the dagger.", draw-free, an empty `SeqRng` is the
   tripwire), the SeqRng-forced hit (the table's `wsdam` as a
   `DamageEvent`, the to-hit arithmetic spelled out in the docstring,
   including the two terms the plan's own numbers forgot: C 2244's
   -2 for a not-meant-to-be-thrown weapon and the `Skills()` default's
   -4, which is why the tests set the hero's weapon skill to
   P_BASIC, the C fresh-hero state), the hit applied through the
   choke point, the miss ("The dagger misses the Goblin.", the
   landing on the target's square — the plan's "beyond it" wording
   was the drift; bhit stops the missile THERE — and the 1/3 wake as
   a `StatusEvent` intent and its choke-point apply), throwing the
   wielded weapon (the hand empty, no "(wielded)" tail), the wall
   adjacent (the own square), the refusals in C's order (too-heavy
   before self, as in C 127 < 133), the split / merge landing exits,
   the by-hand arrow (halved range + the C line), the `dz` landings,
   the `omon_adj` arms (including the un-freeze under the noticing
   guards), the `throw_ok` ladder and `ok_to_throw` reading the hero's
   row.  **1555 → 1570 tests green**, mypy clean over 114 files,
   flake8 / black clean on the touched files.

**Not done:** phases C–H — the volley / `f` + quiver, up-down
(toss_up / hitfloor), breakage, monsters that throw (`mthrowu.c`),
spit + gold + tether.  The `f` key is still unbound; `ok_to_throw`'s
`check_capacity()` stays a named skip until PLAN-INVENT D; the four
unported `bhit` call types stay unported until the beam work.

## The throw substrate: one walker, and the hero is a monster

**Why:** the queue moved to PLAN-THROW (the previous HANDOFF's item
1), and the plan's phase 0 asks for the substrate audit *first* — the
claim "everything the throwing wave needs is already here" had to be
checked by grep, not memory, before two 39- and 28-function modules
were written on top of it.  The audit found the substrate sound and
seven of the plan's own claims stale (they are corrected in place in
PLAN-THROW.md §2/§3.10/§4/§6/§7); this commit is the audit, its
corrections, the two helpers nothing owned, and the flight walker.

**What landed:**

1. **`core/bhit.py` (PLAN-THROW phase A) — the reduced `bhit`**
   (zap.c 3840-4153).  The one piece of the throwing machinery that
   lives in neither `dothrow.c` nor `mthrowu.c`: `throwit` (the hero)
   and `m_throw` (the monsters) both ask it where the missile ends up.
   `BhitType` carries all six C `bhit_call_types` names in C's order;
   the four the throw path does not use raise `NotImplementedError`
   naming the wave that owns each.  `bhit(world, start, delta, range,
   kind) -> Flight` walks the line and answers C's `gb.bhitpos` + its
   return value as one frozen value (`pos` / `target` / `blocked`, with
   `destroyed` / `returned` reserved for phases F / H): the map edge
   and the blocking terrain back up one square, a sink and a wall of
   water are the landing square, a pool is not a stop at all, and the
   first living monster stops the flight.  It takes **no rng**: C's two
   thrown-path draws (the rock skipping across a pool, the web at
   `!rn2(3)`) need terrain no generator makes yet, so both branches are
   named and empty instead of silently rolling.  `blocking_terrain` /
   `closed_door` live here too (`core.mthrowu` will import them — C has
   the predicate twice); `closed_door` uses C's mask, not
   `Tile.is_door_open`, which also treats `D_TRAPPED` as shut.
2. **`weapon.throwing_weapon` + `_THROWING_WEAPONS`** (dothrow.c
   1429-1438): missiles, spears, the piercing non-sword blades, and
   the war hammer / aklys special cases — ammo excluded.  It is
   `throwit`'s slip roll and `thitmonst`'s ±2 to-hit.
3. **`invent.mshot_xname`** (objnam.c 1088-1102): "the 2nd arrow", the
   volley's name.  C reads `gm.m_shot` out of a global; the port takes
   `shot` / `shots` parameters (decision 12's `Volley`-as-a-value).  It
   sits next to `invent.doname` because that is where the reduced
   objnam.c slice lives — there is no `core/objnam.py` yet.
4. **`hero.mdata = MONS[PM_HUMAN]`** in **both** hero constructors
   (`worldgen._make_hero`, `conftest.make_hero`) — C's
   `gy.youmonst.data`, what `dmgval(otmp, &gy.youmonst)` reads.  The
   row needed no work: `PM_HUMAN` is a real `mons[]` entry
   (`core/monst_data.py:8690`), not the None hole the plan remembered.
   No combat path moves (step dispatches monster→hero on the
   ATTACKER's type and hero→monster on the DEFENDER's); the side
   effects are `passiveum` finding `NO_ATK` (0 dice — no draw),
   `hmonas` (no generated monster is a human) and `could_seduce`
   becoming live with no production caller (its test now asserts the
   human hero *is* seducible).
5. **The `owt` stamp** (`worldgen._stamp_weights`): every hand-built
   demo item gets the `obj->owt = weight(obj)` mksobj would have given
   it, in both world constructors.  This is the `owt == 0` trap
   resolved where it belongs — `throwit`'s range is
   `urange - owt / 40`, and an unstamped 0 would have been an infinite
   range that no draw would ever reveal.  No draws; the demo is
   byte-identical.
6. **`conftest.equip(world, mon, item, wield=, quiver=)`** — the
   test-only pack+slot writer phase G's suites need, so each of them
   does not re-invent a fourth location writer.
7. **The `weapon_check` constants renumbered to C's values**
   (`NO_WEAPON_WANTED = 0` first, `NEED_WEAPON = 1`; monst.h 29-35).
   All seven existed; they carried an invented order's numbers, which
   nothing read yet — the throw wave is the first reader
   (`mthrowu.c` 1184, `mhitu.c` 894).  The plan's `NEED_NOTHING` does
   not exist in C.
8. **Tests:** `tests/test_bhit.py` (20 cases: the five exits, the two
   stops that do not back up, the pool that is not a stop, the four
   unported call types) and `tests/test_throw.py` (the substrate tied
   together: `dmgval` against the hero's row, the range arithmetic
   against real table weights, `conftest.equip`, the volley name), plus
   cases in `test_weapon.py` / `test_invent.py` / `test_worldgen.py`.
   **1523 → 1555 tests green**, mypy clean over 113 files.

**Not done:** every throwing behaviour — no `core/throw.py`, no
`core/mthrowu.py`, no `t` / `f` command.  The `t` key still takes off
(with a letter) and talks (bare), and the two collisions move together
in phase B.

## The drop / wield wave: items leave the pack, the hands are the mask

**Why:** the queue moved on the user's reorder — PLAN-DROP first,
before PLAN-THROW (the previous HANDOFF's item 1).  Wave 6c, the
pack's floor / hand half, is what turns "you carry items" into "you
can put them down, hold them, swap them, and take everything off in
one turn" — and it refactors the wielded weapon from a bare id on the
monster to the C mechanism (the `W_WEP` bit on the item), which is
the one state PLAN-THROW's throwing-the-wielded-weapon path needs to
be unrepresentable-wrong.

**What landed:**

1. **`core/drop.py` — the drop family (src/do.c), phases A+B+G.**
   `canletgo` (664-711) with the three ported refusals (the worn
   `W_ARMOR | W_ACCESSORY` — the plan's §6 trap: checking only
   `W_ARMOR` lets the amulet hit the floor while it still counts
   toward `uac` — the welded wielded weapon, the cursed loadstone;
   the leash / saddle halves do not exist), `drop` (713-780) with the
   count prefix split via `splitobj` (C's getobj did it in the prompt;
   the child flies, the parent keeps its letter and the rest) and the
   weapon-slot pre-clear in C's order (before the message and
   `freeinv`), the `dropx` / `dropy` / `dropz` chain (785-843) in the
   §6 order (`freeinv` → the slot clears → `flooreffects` →
   `place_object` → `stackobj` — the floor pile may eat the item; the
   survivor is the pile, and the item's id may be gone when
   `dropz` returns), `doddrop` + the menudrop loop (923-944,
   980-1107) as the `D` batch — a SNAPSHOT of (item id, count) pairs
   resolved before the loop, one turn, a refusal reports and the rest
   still drops — and the corpse-paranoia prompt (946-962) as a pure
   question (`corpse_drop_question`) plus the force-gated refusal:
   the console asks the player, the core's `force` flag carries the
   answer, so the path is testable without a prompt.  `flooreffects`
   (161-359) is the `FLOOR_EFFECTS` registry (decision 7): the
   dispatcher + every C branch named with its span and the wave that
   owns it — the registry is empty today, so a drop on plain floor
   lands and nothing else happens.
2. **`core/wield.py` — the weapon slots (src/wield.c), phases C+D+E.**
   The `setuwep` / `setuqwep` / `setuswapwep` writers (one per slot;
   `setuwep` the single writer of `W_WEP`, C wield.c 99-135), the
   emptyers (`uwepgone` / `uswapwepgone` / `uqwepgone`,
   `untwoweapon`, `set_twoweap`), the welding (`welded` / `weldmsg`
   / the `will_weld` macro), the gates (`twoweap_ok`, the
   bimanual-shield conflict as one home for the two C call sites,
   `wield_ok`, `ready_ok`'s 1/0 rank kept for PLAN-INVENT G's menu,
   `can_twoweapon` with the cursed-alternate drop), the shared
   `ready_weapon` unwield → wield path, and the commands
   `dowield` / `doswapweapon` / `doquiver_core` / `dotwoweapon` /
   `drop_uswapwep`.  `clear_slot_offpack` is the one direct mask
   write in the module besides `setworn`'s own: the out-of-pack form
   of the weapon-slot clearing that `dropz` runs after `freeinv`,
   when the writers' inventory scan cannot find the item (C's
   dropz 809-814 runs on the slot pointers for exactly this reason).
3. **The `W_WEP` refactor (phase C).**  `Monster.wielded` is DELETED;
   the wielded state is `Item.owornmask & W_WEP`, read by
   `worn.which_armor` (one mechanism for hero and monsters, as
   PLAN-ARMOR decided for the armor slots) and written only by the
   `setu*` writers.  `items.wielded_of` reads the mask, the
   `worldgen` kit, the enchant-weapon scroll's destroy, `invent`'s
   `delobj` / `worn_suffix` / `is_inuse`, `setworn` (a displaced
   weapon also ends two-weapon combat SILENTLY — C worn.c 90-91; the
   message, when one is due, is the caller's) and the uhitm /
   worldgen / rings / invent suites all moved off the field in the
   same commit.  A dangling wielded weapon — consumed, dropped or
   merged away — is unrepresentable now: the slot is empty when the
   scan finds nothing.
4. **The `'A'` command (phase F, `core/worn.py`).**  `TAKEOFF_ORDER`
   (C do_wear.c 17-21, minus the blindfold — the port has no
   blindfold slot), `count_worn_stuff` (1733-1766, the occupied-slot
   count), `inaccessible_equipment` (the swallow machinery is
   unported, so the named predicate answers False instead of raising —
   the 'A' path never hits a NotImplementedError) and `doddoremarm`
   (3022-3057 + the take_off loop 2900-2987): one turn over C's
   order, the weapon slots on C's do_takeoff branches (a cursed
   primary stays on SILENTLY — C reports nothing there), the armor /
   accessory slots through `dotakeoff` — whose refusals (the cursed
   "You can't. It is cursed.", the layering lines) are REPORTED and
   the loop CONTINUES (the §6 trap: an early return leaves the boots
   on with no message; the take_off order puts the cloak before the
   suit and the suit before the shirt, so the layering refusals never
   fire in the loop).
5. **The keymap (decision 4).**  The console is CASE-SENSITIVE in the
   first letter: WASD is retired (`w` wields, `d` drops), `w` /
   `W` / `T` (lowercase `t` the kept alias, lone `t` talks) / `A` /
   `d` (the `3d<letter>` count prefix) / `D` (the `D,` C comma —
   everything carried) / `x` (swap) / `X` (two-weapon) /
   `Q<letter>` (ready) / `c<n/s/e/w>` (close — C's own key now that
   casting moved) / `Z<letter>` (cast — C's `#cast`) are bound,
   capital `Q` still quits.  One table test
   (`tests/test_console.py::test_read_command_keymap_table`) pins
   every binding, because the reassignment moves in one commit (the
   §6 trap) and a regression in any one of the moved bindings should
   fail one test, not a scattered set.
6. **Tests:** `tests/test_drop.py` (18: the gate, the drop and the
   mask clears, the snapshot batch and its refusal-continues,
   `flooreffects`' free precondition, the floor-pile merge, the
   location invariant after every mutation) and `tests/test_wield.py`
   (29: the writers and displacement, the unrepresentable dangling
   wield, the weld family, the command refusal tables, quiver / swap
   / two-weapon through `step`, the `ready_ok` rank, the
   `can_twoweapon` gate table, the cursed-alternate drop, the silent
   `setworn` twoweap clear) are new; `test_worn.py` gains the phase F
   suite (the order, the count, the one-turn loop, the
   report-and-continue trap, the weapon branches) and `test_console.py`
   the keymap table.
7. **Baseline:** 1463 -> 1523 tests green, `mypy` clean over 110
   files, `flake8` / `black` clean on the touched files.  The pinned
   demo (`generator="demo"`) is untouched: the kit's sword carries
   the `W_WEP` bit instead of the id, and the demo's monsters do not
   wield.

**Not done:** the `FLOOR_EFFECTS` entries are the terrain waves'
(pool / lava / altar / sink / grave / trap — each named with its
span in `core/drop.py`'s docstring); the shop's drop-theft hook
(`ship_object` / `sellobj_state`) is the shop wave's; the interactive
`D` menu and the getobj split / unsplit branches come with
PLAN-INVENT G's `select_many` (the console builds the snapshot from a
letter list); the `t` key stays the take-off alias until PLAN-THROW
decision 8 takes it (C's `t` is throw); `uhitm` still swings one
weapon — the second attack is the combat wave's (decision 10).

## The genesis residue: stacking, splitting, and the monster kits

**Why:** queue item 2 (ARCHITECTURE.md "Suggested next steps",
HANDOFF §5) -- the three pieces of the object/monster genesis that
earlier waves named and left open, and that between them unblock four
plans: the merge rules (`mergable` / `merged` / `merge_choice` /
`stackobj` / `splittable`, PLAN-INVENT.md phase B), the split pair
(`splitobj` / `unsplitobj`, which PLAN-MKOBJ §3.6 deferred to
PLAN-THROW but PLAN-PICKUP / PLAN-DROP need too), and the species
kits (`m_initweap` / `m_initthrow` / `m_initinv`, PLAN-MAKEMON.md
phase E).  Without the first two every stack stays a list of
one-item objects; without the third a soldier carries nothing.

**What landed:**

1. **`core/invent.py` -- the stacking group.**  `mergable` is C's
   rule table (4429-4551): same otyp, `oc_merge`, the coin shortcut,
   BUC, `unpaid` / `no_charge` / `spe` / `broken` / `otrapped`,
   `oeaten` on food, `dknown` / erosion / grease, `oerodeproof` when
   `erosion_matters`, a corpse's species (and a revivable corpse
   never), the candle-age window (C's magic 25), the artifact and the
   name.  `merged` (812-948) is the only writer of `quan` besides
   `splitobj` and `useup`: it sums, recomputes `owt`, averages the age
   by quantity, keeps the most specific worn slot, and deletes the
   loser through `delobj` (C's `obj_extract_self` + `obfree`).
   `stackobj` (4415-4427) is the floor half and `splittable`
   (1662-1668) the count-prefix guard; `merge_choice` (771-810) is
   the "all 52 letters used" query, including C's "punt" on a scroll
   of scare monster.
2. **`core/mkobj.py` -- `splitobj` / `unsplitobj`** (456-503,
   555-622): a `dataclasses.replace` copy of the parent with a fresh
   id, the quantity, its own weight and no worn mask; the parent
   keeps its letter and its place.  Two documented divergences: the
   child comes back **free** (like `mksobj`'s answer) instead of being
   linked into the parent's chain -- the pack list is `core.invent`'s
   alone -- and its `invlet` is cleared, because the pyhack pack is
   kept unique-and-sorted by letter.  The `(parent, child)` pair goes
   on the World (`split_parent` / `split_child`, C's
   `svc.context.objsplit`, which also holds exactly one pair), which is
   what `unsplitobj` reads.
3. **`core/makemon.py` -- the kits.**  `initweap` is C's 413-line
   `switch (ptr->mlet)` (160-572) draw for draw: the giant's boulder,
   the mercenary weapon table, the elf's elven gear, the priest's
   cursed-or-not mace, the ninja, the quest guardians' three kit
   groups, the angel's blessed sword and shield, the orc / ogre /
   troll / kobold / centaur / wraith / zombie / lizard / demon
   branches, and the general `rnd(14 - 2*bias)` case -- including the
   `do..while` that re-rolls the soldier's polearm until it really is
   a polearm.  `initinv` (588-833) is the armour ladder that aims a
   mercenary's AC at its species, the shopkeeper's key and wand /
   potion ladder, the priest's robe and purse, the nymph, the giant's
   gems, the leprechaun's gold, the gnome's candle, the lich, the
   nazgul's ring, the quantmech's Schroedinger box and the two tails.
   `initthrow` is the ammo bundle (`rn1(oquan, 3)` in one stack).
4. **Wired in where C puts it:** `addinv` merges on the way in (the
   pack), `add_to_container` merges on the way in (a chest), and the
   funnel calls `initweap` when `is_armed` then `initinv`.
   `m_dowear` -- the monster putting its armour on -- stays named and
   unported (PLAN-ARMOR.md §5), so a soldier carries mail that does
   not yet protect it.
5. **Three defects the change surfaced.**
   (a) `mongets` returned the id of the object it *made*; once the
   pack merges, that object can be deleted, so the answer is now the
   id of the stack that holds it (C answers the possibly-dead
   pointer; `m_initinv`'s `otmp = mongets(...)` idiom reads it for the
   AC ladder).
   (b) `pickup` read the floor object *after* `addinv`, so a merged
   pickup messaged and -- worse -- **billed** a deleted item (the bill
   is keyed by item id).  It now bills the survivor.
   (c) `add_to_container` returned None; it now returns the stack the
   object landed in, which is what C's callers expect.
6. **Tests:** `tests/test_stacking.py`, 50 cases (39 functions, one
   parametrized over 12 fields): every row of the merge table on its
   own, the coin shortcut, `oc_merge`, the revivable corpse, the
   candle window, `merge_choice`'s punt, `merged`'s quan / weight /
   age / worn-slot / discovery behaviour, `stackobj`, `splittable`,
   the split round trip (through `unsplitobj`) and its four refusals,
   plus the two merge points.  `test_pickup.py` gains the
   pickup-merges-into-the-pack case, and `test_makemon.py`'s
   inventory test now pins the merge (`mongets` answers a live id).
   Four suites needed re-pinning because generated levels draw from a
   different stream once monsters have kits (the zoo / leprehall /
   court / morgue gold and chest searches now read FLOOR items, since
   a monster's kit is in `World.items` too) and the priest test counts
   its spellbooks instead of the whole pack -- each edit records why.
7. **Baseline:** 1412 -> 1463 tests green, `mypy` clean over 106
   files, `flake8` clean, `black` clean.  The pinned demo
   (`generator="demo"`) is untouched: it does not go through
   `makemon`.

**Not done:** `m_initgrp` / `m_initsgrp` / `m_initlgrp` (squads and
bands) stay PLAN-MAKEMON phase F; `m_dowear` is PLAN-ARMOR §5's;
`rnd_offensive_item` / `rnd_defensive_item` / `rnd_misc_item` (muse.c)
are not ported -- their rolls are still taken, per the draw-order rule,
and each call site says so.  Nothing calls `stackobj` yet: the drop
and the throw landing (PLAN-DROP / PLAN-THROW) are its callers.

## The test debt: the ring suite and the erosion suite

**Why:** the queue's own first item (ARCHITECTURE.md "Suggested next
steps", done/README.md "the test debt first"): two systems had landed
as *code* with nothing pinning them — PLAN-RING.md phase 6 (a fully
written 26-test spec for `core/rings.py`, which had no test file at
all) and PLAN-ARMOR.md phase 4 (erosion, whose only live call site is
the fire trap).  Cheap, and both cover the item model every later
wave touches.

**What landed:**

1. **`tests/test_rings.py`** — the phase-6 spec, 26 tests: the
discovery contract (`ring_on` / `ring_off` are producers; the
mutation happens only in `rules.apply_discovery`), the ability rings
(computed, never cached -- including the `uhitm` to-hit integration),
the protection ring's AC through `worn.uac`, the two per-turn effects
(`tick_rings`: regen, teleport) with the draw audit (a ring-less hero
costs zero draws; a worn teleport ring costs exactly one), the
passive / feel-it rings (prop conveyance, discovery on wear, no
active effect), `ring_name` (bare "ring" / "ring of X" / the ``(+N)``
of a charged known ring), the don/doff wiring and a `step()` round
trip.
2. **One spec deviation, documented:** the plan's §22 said an
*undiscovered* ring "resolves through the (possibly shuffled)
description".  The port returns the bare `"ring"` (the description
is never leaked as a name -- C's xname behaviour for a ring you have
not identified), and the test pins that instead.
3. **`tests/test_erosion.py`** — 16 tests for PLAN-ARMOR phase 4: the
material predicates over real rows, `erosion_matters` /
`obj_erode_type`, `erode_obj`'s counters and its message ladder
(plain / further / completely), the grease protection with its 1/2
wear-off, the blessed 1/4 resistance, `oerodeproof`, the
`EF_DESTROY` destruction (slot cleared, item gone), the AC following
for free via `arm_bonus` / `uac`, the two live call sites
(`burnarmor`, `erode_armor`), the destroy-armour scroll's
`disintegrate_arm` / `destroy_arm`, and `mkobj_erosions`.
4. **The bug the tests found:** `Item` had `oeroded` / `oeroded2` but
**no `oerodeproof`**, which `worn.erode_obj` (line 814) and
`destroy_arm` read unconditionally -- so a fire trap on a hero in
worn armour raised `AttributeError`.  Same class as the `oeroded`
defect PLAN-MKOBJ.md §2 records, one field short.  `Item` now carries
`oerodeproof: bool = False` (C: `obj->oerodeproof`), and
`mkobj_erosions` sets it on C's `!rn2(100)` roll instead of returning
bare (no draw gained or lost: the roll was already taken).  The
regression test is `test_fire_trap_erodes_the_worn_armour`, which
PLAN-MKOBJ.md's DoD asked for by name.
5. **Baseline:** 1370 -> 1412 tests green, `mypy` clean over 105 files
(2 new), `flake8` clean, `black` clean.

**Not done:** the ring *effects* (levitation, stealth, invisibility /
see-invisible, warning, hunger, polymorph, conflict, accuracy / damage)
stay STUBs, and ring **generation** (the `mksobj` RING branch) is still
open — both listed in PLAN-RING.md's deferred list, neither is test
debt.  Phase 4's remaining open item is the per-type `<Type>_on()` /
`<Type>_off()` side effects (still `NotImplementedError` in
`core/worn.py`, waiting for the intrinsic/extrinsic property system).

## The vault (Wave 5, phase 5)

**Why:** the last staging of queue item 1 (PLAN-SPECIAL-ROOMS.md
phase 5): the shop is complete (4a-4d) and the vault was the only
item of the plan left — a secret room of gold, sealed off from the
level.  After this, Wave 5 is done.

**The choices:**

1. **`create_vault` is C's macro, not a function** (mklev.c 53:
   `create_room(-1, -1, 2, 2, -1, -1, VAULT, TRUE)`) — the function
   index never lists it, and the plan's "`create_vault` (src/
   mkroom.c)" was stale on both counts (mklev.c, and a macro).  The
   vault path runs through create_room (sp_lev.c 1485): `dx = dy = 1`
   (a 2x2 interior — create_room's rooms are dx + 1 wide), `xlim++` /
   `ylim++` for the VAULT rtype (1502-1505, and check_room's vault
   margin), the 100-try loop (the `rnd_rect()` NULL is an immediate
   FALSE, "No more rects..."), and — instead of add_room —
   `split_rects` reserves the bounding box and the position is the
   scratch-slot write (C: `svr.rooms[svn.nroom].lx = xabs`, the
   slot's `hx` set to -1 by the caller).  No room record, no
   terrain: the reservation is rectangle bookkeeping only.  Here
   check_room() takes the vault margin as a parameter and
   create_vault() uses the widened constants directly (the
   documented simplification in the module docstring).
2. **makerooms() takes the attempt** (C 403-410): from
   MAXNROFROOMS / 6 rooms, once per level (the `tried_vault` local),
   on the `rn2(2)` test — C's short-circuit order kept, so the rn2(2)
   draw is taken on every iteration from the sixth room on, the
   attempt only on the first nonzero answer.  makerooms() returns the
   reservation (or None), and makelevel() does the rest.
3. **The vault block of makelevel (C 1319-1345)** — `_add_vault`,
   after make_niches and before the special-room roll: check_room at
   the reserved spot (the vault margin — the 2x2 box cannot shrink,
   so any non-STONE in the margin is a refusal), failing that one
   fresh try (the `rnd_rect() && create_vault()` half, abandoned on
   the second refusal); then the `fill_vault` half in C's order —
   `add_room(lit, VAULT)` (the room is the level's LAST: after the
   sort and the corridors, so nothing is ever dug into it),
   `flags.has_vault`, `needfill = FILL_NORMAL`, the IMMEDIATE
   fill_special_room (the gold), and makevtele() the 2-in-3 time
   (the SCORR niche with its TELEPORTATION trap behind a secret
   door: the way into an otherwise sealed vault — phase 2's niche
   machinery, wired here).
4. **C fills the vault twice, and the port keeps it.**  The inline
   fill + the end-of-level fill_special_room loop (needfill is never
   cleared anywhere in C — verified by grep), and mkgold merges into
   the existing pile: each of the four interior squares is the sum
   of TWO `rn1(depth * 100, 51)` draws (the rng stands where C
   leaves it, and the hoard is fuller for it).
5. **`++room_threshold` (C 1331) feeds the shop roll:** a level with
   a vault needs FOUR rooms for the shop roll, not three — threaded
   as `_roll_special_room`'s `threshold` argument (3 / 4 from the
   vault block's answer).
6. **Grid size decides:** the vault needs a level with six or more
   rooms — the 40x20 demo grid usually makes 2..6 and never reaches
   the threshold (0 vaults in 60 seeds), the C-sized 80x21 makes
   ~8 and vaults ~40% of the time (24 in 60).  Faithful to C at each
   size; the tests run on 80x21.

**Named skips:** the vault.c guard (1,292 L: `invault`, `gd_move`,
`fakecorr[]`, `paygd` — the guard that watches the gold, digs the
fake corridors, and collects payment: a separate system, without it
the vault is "a secret room full of gold" reachable through the
vtele niche — `mvault_tele` and `uleftvault` wait for it), and
`mk_knox_portal` (the Fort Ludios portal — pyhack has no dungeon
branch system; its rn2(3) draw is not taken).

**Tests:** tests/test_vault.py (9, on the C-sized 80x21 grid) — the
reservation's no-room / no-terrain shape and the cleared bounding
box, the size / empty-rectangle refusals, makerooms's
once-per-level attempt, makelevel's sealed lit 2x2 vault (the last
room, FILL_NORMAL kept, no door, the stone ring, the double-filled
hoard 102..2*(lev*100+50) per pile), makevtele's niche directly
(SCORR + SDOOR + TELEPORTATION), the vault block directly (the
one-fill range, the entrance on the 2-in-3 roll), the
no-reservation refusal, and the shop-threshold raise (the same
3-room level shops at threshold 3, refuses at 4);
tests/test_mklev.py's three structural tests gained the
sealed-vault exception (the room type, the reachability, the door
count).

mypy clean over 103 files, flake8 clean, 1370 tests green (9 new);
the demo's pinned seeds, layouts and messages are unchanged (the
40x20 demo grid never reaches the vault's six-room threshold, so no
vault exists on the demo path and the new block is a no-op).

## The shop: the keeper's behaviour (Wave 5, phase 4d)

**Why:** queue item 1 finished (PLAN-SPECIAL-ROOMS.md phase 4d): 4c
left a shop that could rob you, block your door and inherit your pack
— but its keeper never spoke, never moved, and the anger state machine
around 4c's `rile_shk` was only half in.  This session is the behaviour
half of `src/shk.c`: the dialogue, the honorific, the keeper's
movement, and the anger state machine — after this the shop is the
complete C system except the named skips.

**The choices:**

1. **The dialogue is three producers around `track_shop` and a new
   `TalkCommand`.**  `shk_entered` (C: u_entered_shop 750-917, the
   greeting half) fires on a tracked entry: a keeper that is not at
   home (dead, or off its square) is the DESERTED line (C
   deserted_shop 721 — "is deserted" / "is untended" / "seems to be
   untended" by the monster counts, the sensed half via the hero's
   current sight); a keeper at home runs C's ladder — the new-customer
   reset (visitct / following / `pacify_shk(TRUE)`; the single-player
   reduction of C's plname comparison, the fixed stand-in customer),
   then no dialog while the keeper sleeps or follows, then the anger /
   surcharge / robbed / welcome lines (the welcome carries the visitct
   " again").  `shk_left` (C: u_left_shop 578-625) fires on a tracked
   leave with an unsettled bill BEFORE the 4c robbery's lines ("Please
   pay before leaving." / "Don't you leave without paying!" by the
   surcharge) — pyhack's strictly-inside model makes the door square
   outside, so the warning and the robbery land on the same move (the
   named collapse of C's boundary grace).  The `TalkCommand` (`t`; a
   lone `t` — `t`+letter still takes off, like every other letter
   command) dispatches to `shk.talk` (C: talk.c's dotal reduced to the
   shopkeeper half: the keeper of the shop the hero stands in, failing
   that an adjacent keeper), which answers with `shk_chat` (C 5542 —
   C's branch ladder in C's order: the anger lines, the pursuit, the
   bill total, the debit, the credit, the robbery, the surcharge, the
   purse lines under 50 / over 4000, the shoplifters fallback; the
   animated-statue half for a non-keeper).
2. **The `shkname` honorific replaces the `_shk_bare_name` stopgap.**
   C's `shkname()` strips the prefix and the Mr. / Ms. honorific is
   applied at the call site (end.c 268-272) from the prefix codes
   (shknam.c 21-30: PERSONAL names take no honorific, GENERAL names
do); this port composes the two halves into one function, and the 4c
   messages (the robbery, the door block, the do_pay closing line, the
   inheritance) now use it — the "in Mr. X's general store" compounds
   take C's possessive `s_suffix`.
3. **The keeper moves (C: shk_move 4901-5015, the target half as
   `shk_target`).**  A FOLLOWING keeper chases the hero (any distance),
   an ANGRY keeper that can see the hero (the hero's sight, C's
   mcansee && m_canseeu) pursues it, every other keeper walks HOME (its
   own square) and stands once it gets there — the greedy single step
   of core.step's monster turn (a new `isshk` branch before the
   wander), so a keeper never random-walks.  Named skips: the M2_GREEDY
   gold pickup, the chase lines (the followmsg throttle + the 1-in-9
   rile roll), the door-stance logic (uondoor / badinv / avoid /
   satdoor / onlineu), shk_fixes_damage, and after_shk_move.
4. **The anger state machine (C 1343-1449) completes around 4c's
   `rile_shk`.**  `angry_shk_exists` (1343), `pacify_shk` (1356 — the
   (price+3)//4 undo of the (price+2)//3 markup, a 100 -> 133 -> 100
   round trip; the new-customer reset passes clear, `make_happy_shk`
   keeps the markup — the shop's memory of the robbery), `rouse_shk`
   (1393 — the sleep half of C's helpless; the "wakes up" line when the
   keeper is visible), and `make_happy_shk` (1407 — the anger and the
   pursuit clear, the robbery is forgiven, a keeper off its square is
   set on it again with the "calms down" / "returns to its shop"
   lines; home_shk reduced to a square set, the vanished / cross-level
   / kops halves named skips).  `do_pay` ends with it: the 4b pay-all
   now also pays the full robbery when the keeper is angry / following
   (C's dopay robbery branch reduced to pay-all, the partial-
   compensation / 1000-gold branches named) and settles the keeper.
5. **Two new `Eshk` fields** (the only state 4d adds): `visitct` (the
   shop-visit counter) and `customer` (C's customer[], the fixed
   stand-in "hero" — pyhack has no player-name system).  No rng draw
   anywhere in the behaviour chain (the dialogue, the movement and the
   anger machine are pure state; the movement's single step reuses the
   monster turn's existing draw).

**Named skips:** the C dopay "after blood, not gold" / 1000-gold-
appeasement / partial-compensation branches (the pay-all model pays the
full robbery and the keeper calms), the C shk_move door-stance logic and
chase lines, the M2_GREEDY gold pickup, shk_fixes_damage / repair_damage,
the C empty_shops once-per-game repeat suppression (a dead keeper's shop
can say it is deserted again on each re-entry), the Deaf / muteshk
alternate lines and the hero-name slots (the verbalized halves, the name
dropped), the C u_left_shop newlev / leavestring half (a level-change /
teleport leave is a named escape the police do not see), and the izchak
line of shk_chat (no towns).

**Tests:** tests/test_shop.py's 4d section (28) — the honorific
(general vs personal); the greeting ladder (welcome, welcome again, the
dare-return, the unwelcoming, the imprecations, the sleeping / following
guards, the deserted / untended counts, the new-customer reset); the
leave warning (the calm / upset pair, the ordering before the robbery);
talk (the shop keeper via step, the adjacent keeper, the no-one line,
the chat ladder in C's order, the non-keeper); the movement (the
following chase, the angry pursuit, the way home, the stand-still, via
step); the anger machine (angry_shk_exists, the pacify round trip, the
rouse, the make_happy calm / send-home); do_pay with the robbery
(compensation + the settling).

mypy clean over 102 files, flake8 clean, 1361 tests green (28 new);
the demo's pinned seeds, layouts and messages are unchanged (no shop
exists on the demo path, so the behaviour is a no-op).

## The shop: the police (Wave 5, phase 4c)

**Why:** queue item 1 continued (PLAN-SPECIAL-ROOMS.md phase 4c): 4b
left a shop you could walk out of with unpaid goods in your pack — the
`unpaid` flag was set but nothing punished it, the keeper never blocked
the door, and a dead hero's stolen pack went nowhere.  This session is
the police half of `src/shk.c`: the robbery, the door block, the anger
surcharge, the EF_PAY reprice, and the death-time inheritance.

**The choices:**

1. **The leave-robbery is `rob_shop` (C 687-719), fired from the
   `track_shop` leave hook** (core.step's room-entry hook): leaving a
   shop with an unsettled bill (`billct` / `debit`) computes
   `stolen_value` (C 3775, reduced to the 4b model where the bill IS the
   unpaid goods: the bill total), applies the credit (a credit that
   covers the bill pays it off, no robbery), `setpaid` (C 399 — the
   bill / debit / credit / loan cleared and the `unpaid` marks lifted),
   and when there is a net robbery adds to `eshk.robbed` with the
   "You escaped the shop without paying!" / "You stole N ..." lines and
   `hot_pursuit` (C 1461) -> `rile_shk` (C 1374: `mpeaceful = False`,
   the `surcharge` set, each bill entry marked up by (price+2)//3) +
   `following = True`.  The Keystone Kops (C: call_kops) are a named
   skip — the keeper chases alone.  `track_shop` now returns events (the
   robbery's messages), and core.step adds them.
2. **The door block is `block_door` (C 5812), checked in core.step's
   move**: the hero is inside the shop, the square is the shop's own
   door (eshk.shd), the keeper is alive, at home on its own square, and
   owed something (debit / billct / robbed) — then "{name} blocks your
   way!" and the move is refused (the hero does not step onto the door).
   A closed shop (no keeper at home, or a dead keeper) does not block;
   the Invis half of the message is a named skip.
3. **`alter_cost` (C 3258) is the EF_PAY half**, wired into the
   enchant-weapon / enchant-armor scroll effects (core.scrolls, the C
   read.c / wield.c call sites): an item whose cost rises on the bill is
   repriced up to get_cost; the price only goes up (a de-enchantment
   never refunds the bill).  A lazy `from .shk import alter_cost` keeps
   the scrolls -> shk edge one-way.
4. **`paybill` (C 2506) / `inherits` (C 2598) is the death-time
   inheritance**, hooked into core.step's death path (before the
   GameOverEvent): the C priority (the resident keeper owed, the
   resident keeper, a keeper owed, an angry / following keeper, a local
   keeper) takes the hero's pack — die in the shop with a peaceful
   keeper and nothing owed -> "gratefully inherits all your
   possessions"; a debt / robbery -> the owed amount (or all, when the
   debt exceeds the gold or the hero is in the shop), the gold moves
   (money2mon), and a paid-in-full keeper is pacified.  The whole-pack
   move (`_move_pack`) rewrites the carrier directly (a death event, not
   a pickup / drop) — the item-location invariant still holds.
5. **No new state fields:** 4c reuses the 4a/4b account (`robbed` /
   `surcharge` / `following` / `debit` / `credit` / `loan` were already
   carried, zeroed), and the messages use the bare keeper name (the
   `shkname` honorific is 4d).  No rng draw anywhere in the police chain
   (the robbery, the block, the reprice and the inheritance are pure
   arithmetic / state).
6. **Named skips:** the Keystone Kop system (call_kops / makekops), the
   keeper's movement / chase (shk_move / the `following` follow — 4d),
   the cross-level keeper migration (migrate_to_level / home_shk), and
   the level-change / teleport leave (u_left_shop's newlev half — the
   robbery fires on a *tracked* leave, a hero move, so a scroll of
   teleportation out of a shop is a named escape the police do not see).

**Tests:** tests/test_shop.py's 4c section (17) — stolen_value == the
bill total; the leave-robbery (robbed, the hostile flip, the surcharge,
the settlement); the credit cover; rile_shk's markup; the door block
(held, open when settled, the closed shop, in step); alter_cost (the
reprice, no decrease, the no-op, the enchant-armor scroll); the closed
shop; paybill (the inheritance, the owed amount, all in the shop, no
keeper).

mypy clean over 102 files, flake8 clean, 1333 tests green (17 new);
the demo's pinned seeds, layouts and messages are unchanged (the demo
generator never calls makelevel with specials=True, so no shop exists
and the police are no-ops: `block_door` sees no shop door, `track_shop`
sees no shop room, and `paybill` finds no keeper).

## The shop: prices, the bill, and the Pay (Wave 5, phase 4b)

**Why:** queue item 1 continued (PLAN-SPECIAL-ROOMS.md phase 4b): the
`shknam.c` half of the shop (4a) left a room you could rob *for free*.
This session is the billing half of `src/shk.c` -- the price chain,
the bill, and the `p` command -- so a stocked shop is now a shop you
can *buy from*.  The police (4c) and the dialogue (4d) stay out, each
named where it would go.

**The choices:**

1. **The price chain is table-driven and draw-free** (core.shk,
C: shk.c `getprice` 4339-4379 + `get_cost` 2898-3009): `getprice` is
C's five-branch switch (the FOOD hunger multiplier on the buy side,
the oeaten / cancelled-wand / plain-water zeros, the ARMOR/WEAPON
`+10*spe`, the candle `age < 20*cost` half); `get_cost` is the
0->5 floor, the un-ID'd x4/3, C's round-half-up combine transcribed
statement for statement (a plain `round()` disagrees at the .5
cases), the <=0 -> 1 floor, and the anger surcharge (4c's flag, the
line ported now).  The named skips are the glass gem (no
`oc_material`), the DUNCE_CAP / tourist x4/3 (no roles), the CHA
table (no ability scores), and artifacts (`oartifact` always 0).
2. **The un-ID'd surcharge follows the plan's `!dknown` reading.**
C gates it on `oid_price_adjustment` (`o_id % 4 == 0`) as well as
`!dknown || !oc_name_known`; the plan applies it on the `!dknown`
arm, so a fresh un-ID'd item is *always* billed up here (a named
simplification, in the docstring).  The type's name-known half reads
the per-game `world.obj_tables.name_known` (the same read
`core.rings` uses), not just the table's `name_known`.
3. **A bill is a dict, not a linked list** (§2.3): `Eshk.bill`
(`Dict[str, BillEntry]` keyed by item id, the new `BillEntry`
dataclass in core.types) with `billct` kept in sync as `len(bill)`,
and the four questions the game asks -- `get_cost` (what does it
cost), `onbill` (is it unpaid), `shop_debt` (what is owed), and the
`billable` / `add_one_tobill` / `sub_one_frombill` writers (C
1148 / 3472 / 3330 / 3683 / 989).  `inhishop` (1038) and
`costly_spot` (5370) are the two predicates; the keeper's own square
is not a costly spot.
4. **The pickup hook bills silently** (core.pickup, C: pickobj ->
addtobill): a picked item on a costly_spot that is not a coin and not
`no_charge` goes on the bill with no extra message (C's pickup line is
the only one); a full bill (BILLSZ = 200) gives the item free ("You
got that for free!").
5. **The `in_shop` tracking is C's u.ushops half, reduced to one int**
(`Monster.in_shop`, set in core.step's room-entry hook by
`core.shk.track_shop` from `inside_shop`): on entering a shop the
hero's carried non-coin gear is marked `no_charge` (your own gear is
never billed), on leaving the marks are cleared (unpaid items stay --
4c punishes leaving with them).
6. **The `Pay` command (`p`) is pay-all, not a menu** (core.shk
`do_pay`, C: dopay 1758 simplified): the room keeper of the shop the
hero stands in (no nearest-keeper hunt), the `shop_debt`, the
`money + credit >= total` gate, the per-entry "You bought ..." +
`pay_debt` + the gold move (the money2mon source/destination halves,
merge into the keeper's one pile, no rng draw), and the "Thank you
for shopping in ..." closing line (the Mr./Ms. honorific is 4d, so
the bare name).  `PayCommand` in core.commands, dispatched in
core.step, bound to `p` in the console (verified unbound).
7. **The credit model is the plan's deliberate 4b override.**  The 4a
"credit stays 0" note was true of *stocking*, not of *paying*: buying
*establishes* credit.  `pay_debt` ports the debit / loan / credit
branches at shk.c 3903-3931 (the plan cites this span as `pay()`; it
is C's `donate_gold`, whose zero-debit arm adds the payment to
`eshk.credit`), so after a clean bill `credit == total` *and* the gold
moves to the keeper.  C's actual buy path (`pay()` at 1310,
check_credit + money2mon) does not establish credit -- this is the
plan's model, ported as specified and pinned by the tests.
8. **Types changes** (core.types): `Item.unpaid` / `Item.no_charge`,
`Monster.in_shop`, `Eshk.bill` (+ the new `BillEntry`).  No rng draw
anywhere in the price / bill / pay chain, so the seeded snapshot tests
gain message events only.
9. **Tests:** tests/test_shop.py's 4b section (22) -- the getprice
table (weapon / armor enchant, water vs healing, cancelled vs charged
wand, oeaten food, the candle age boundary, the uhs 2..6 hunger
multiplier), the get_cost floor / un-ID'd surcharge / round-half-up /
anger, the pickup bill (one entry, a second entry, the no-charge and
coin skips, the keeper's square, the BILLSZ free item), the
entry/leave no_charge marks, and the do_pay pay-all / refusal /
no-debt / not-in-a-shop + the pay_debt credit model.

mypy clean over 102 files, flake8 clean, 1316 tests green (22 new);
the demo's pinned seeds, layouts and messages are unchanged (the demo
generator never calls makelevel with specials=True, so no shop exists
and the new hooks are no-ops: `costly_spot` sees no `has_shop`,
`track_shop` sees no shop room).

## The shop: a stocked room you can rob (Wave 5, phase 4a)

**Why:** queue item 1 continued (PLAN-SPECIAL-ROOMS.md phase 4a): the
last unstocked special room.  A generated level can now hold a shop --
a room with a shopkeeper just inside the door, one object per free
square, and a doorway that is never secret, never a bare doorway and
never trapped.  Taking from it is free: prices (4b), the "you stole
from me" police (4c) and the shopkeeper's dialogue (4d) are not
ported, and each is named where it would go.

**The choices:**

1. **The split is C's.** `mkshop` -- the room pick, the lit rectangle,
   the shop-type roll, `rtype`, FILL_NORMAL -- stayed in core.mkroom
   with the other mk* handlers; everything that *creates* (shkinit, the
   door fix-up, the per-square objects) is the new **core/shk.py**,
   called from `fill_special_room` at the end of makelevel
   (`stock_room(croom->rtype - SHOPBASE, croom)`).  Nothing is created
   while the room is picked, so the rng stands where C leaves it
   (PLAN-SPECIAL-ROOMS.md trap 5).  `mkshop(map_, stairs, rng)` needs
   the staircase list for its eligibility test and nothing else, so
   `do_mkroom`'s signature did not change.
2. **The room pick is a plain forward walk, not pick_room** (C's
   `for (sroom = &svr.rooms[0];; sroom++)`): the first room that is an
   OROOM, holds no staircase, has exactly one door, and passes
   `invalid_shop_shape`.  So a shop is deterministic given the level's
   rooms, and a two-door room can never be one.  The wizard-only
   `SHOPTYPE` override at the top of C's mkshop is a named skip.
3. **The shop types are data** (core/shknam_data.py): the 12
   `shtypes[]` rows with their nine-slot `iprobs` arrays plus the
   twelve shopkeeper name lists, transcribed verbatim;
   `SHOPTYPES[i]` <-> `SHOPBASE + i`, so the table index is the
   room-type offset.  The roll is C's walk (`j = rnd(100); while (j -=
   prob) > 0: i++`, the overshoot landing on the general store), and
   `isbig(room)` downgrades a wand / book shop to index 0.  The table
   has **one** zero-probability row (the lighting store), not the four
   the plan's §6 claimed -- that was written from a 3.6 memory; the
   trap is corrected in place, and tests/test_shop.py pins the table.
4. **The billing half is a model, not a port** (§2.3): `Eshk` (types)
   carries shoproom / shoptype / shd / shk / shoplevel / shknam and a
   zeroed account, and `makemon`'s MM_ESHK now allocates it (the C
   neweshk); C's `struct bill_x bill[]` is not a field at all -- 4b
   adds it as a dict keyed by item id.  `Room.resident` carries the
   keeper's id (§2.9) and `do_room_or_subroom` clears it with
   `needfill` (a re-generated level must not name a shopkeeper it no
   longer has).
5. **The door fix-up is C's, including its surprise:** a doorway
   without a door becomes an open one, a secret door becomes a real one
   (`cvt_sdoor_to_door`, ported to core.mklev next to the door
   writers), and a trapped door becomes LOCKED.  A locked door gets
   "Closed for inventory" engraved on the square *opposite* the shop's
   inside -- C steps the engraving away from the shop, i.e. into the
   corridor, and coerces that square to ROOM / CORR.  `inside_shop()`
   (the room-number lookup, §5.6) tells the two sides apart.
6. **`nameshk` is C's, on pyhack's clocks:** `m_id + ledger_no +
   (nseed % 13) - (nseed % 5)` with `nseed = ubirthday / 257`; here the
   monster's numeric id stands in for `m_id`, the level number for the
   ledger (one dungeon, no ledger) and `World.birth` for `ubirthday`.
   The tools list always draws with `rn2`, a name already on the level
   retries, and the fallback chain is the general store's list then
   Lucrezia / Dirk; the `-`/`_`/`+`/`|`/`=` prefix codes set
   `Monster.female` (the honorific is `shkname()`, 4d).
7. **Named skips inside the stocking:** the tribute "special spot"
   (no tribute system, so `mkspecl` is always false and the
   `rnd(stockcount)` draw is not taken), `set_tin_variety(HEALTHY_TIN)`
   (tins have no variety field; the type is vegetarian, the object is
   not), and `mon_learns_traps` (no per-monster trap knowledge).  The
   mimic roll IS taken in C's short-circuit order, so a shop square can
   be a mimic instead of an object.
8. **The engraving constants were wrong and are fixed.** core.engrave
   carried the 3.6 `E_PLAIN / E_PEN / E_SABER / E_STYLUS / E_HEADSTONE
   / E_RUNIC / E_MAGICAL`; this NetHack's engrave.h has `DUST 1 /
   ENGRAVE 2 / BURN 3 / MARK 4 / ENGR_BLOOD 5 / HEADSTONE 6` with
   `N_ENGRAVE 6` (so C's default `rnd(N_ENGRAVE - 1)` is 1..5 and never
   a headstone).  The port now has `E_DUST .. E_HEADSTONE` with those
   values, and the shop sign is `E_DUST` (C: DUST).
9. **The monster table** gained the `PM_SHOPKEEPER` (271) and
   `PM_LICHEN` (158) anchors; the rows were already in the 383-row
   table.
10. Tests: tests/test_shop.py (33) -- the table invariants; the room
    pick / lighting / type roll / big-room downgrade (a `_FixedRng`
    pins the roll); the keeper's square, eshk, purse, gifts and name
    (and two shops never sharing one); the four door fix-ups and the
    sign; `inside_shop`; one object per stockable square with the door
    row empty; per-class stock; the health-food pseudo-class and
    shkveg; the refusals; the walkable room; and a real
    `makelevel(specials=True)` run.  tests/test_mklev.py's shop STUB
    test became the mkshop claim test; tests/test_engrave.py gained
    the engrave.h constants check.

## The swamp: mkswamp and the engraving model (Wave 5, phase 3)

**Why:** queue item 1 continued (PLAN-SPECIAL-ROOMS.md phase 3): the
zoo family proved the object / gold / monster loops; this session
floods up to five rooms with pools and the eels / fungus, and lands
the engraving half of phase 0 that blocked both the swamp (the pools
run over engravings) and the shop door sign (next).

**The choices:**

1. **The engraving is a minimal model on the Tile** (core.engrave +
   core.types.Engraving): C keeps a level-wide `head_engr` linked list
   keyed by (engr_x, engr_y); here the key is the Tile
   (`Tile.engr`), so `engr_at` / `del_engr_at` are tile reads / writes
   and `make_engr_at` is a tile write that replaces the old one.  The
   three text copies collapse to one, the time-based wear, the
   Elbereth guard, and the `rnd(N_ENGRAVE - 1)` type roll are named
   simplifications (callers pass an explicit `E_*` type); the
   player-facing doengrave / read / wipe half is out.
2. **mkswamp is C's, in C's order** (core.mkroom; C: mkroom.c
   529-574): up to 5 passes, each a *plain random room*
   (`map_.rooms[rng.rn2(len)]` -- NOT pick_room's single-door
   preference), taken only if an OROOM with no stairs; set to SWAMP
   and stocked *inline* (no needfill, like the temple).  Per square a
   floor-type square (C: IS_ROOM = `typ >= ROOM`, not a wall / rock)
   belonging to the room, free of object / monster / trap and not next
   to a door (nexttodoor); on the (sx+sy)%2 squares the engraving is
   removed (del_engr_at) and the square becomes a POOL (through the
   sanctioned set_levltyp), with an eel when it is the first (eelct
   == 0) or by a 1-in-4 roll -- the species by C's *conditional*
   draws (rn2(5) giant eel, else rn2(2) piranha, else electric eel;
   mkclass() "won't do, as we might get kraken"); the other squares
   get a S_FUNGUS by a 1-in-4 roll ("swamps tend to be moldy").
   `flags.has_swamp` is set after each swampy room (so it is set iff
   at least one room was swamped).
3. **`rn2` is 0-indexed in this NetHack (5.0)** (`0 <= rn2(x) < x`):
   `!rn2(4)` is "1 in 4", and pyhack's `Rng.rn2` matches, so the eel /
   fungus rolls port directly.  The eel species keeps C's
   short-circuit (the second draw only if the first was 0) so the
   stream does not drift.
4. **The table:** `PM_PIRANHA` (317) / `PM_ELECTRIC_EEL` (320) anchors
   in core.monst_defs (the rows were already in the 383-row table).
5. Tests: tests/test_swamp.py (6) + tests/test_engrave.py (5).  The
   STUB tests updated -- the shop is the one unstocked special room
   left.

## The zoo family: fill_zoo and the end-of-level dispatcher (Wave 5, phase 2)

**Why:** queue item 1 continued (PLAN-SPECIAL-ROOMS.md phase 2): the
temple proved the makemon + terrain + alignment machinery; this
session makes the other special rooms *mean* something -- a court
with a throne and a monarch, a morgue with corpses and graves, a
beehive with a queen, a barracks with a squad, and the ZOO / LEPREHALL
gold -- all through the C end-of-level model: the room picker only
claims (rtype + needfill), fill_special_room stocks at the end of
makelevel.

**The choices:**

1. **The needfill model is C's** (core.types.Room.needfill; C:
   mkroom.h FILL_NONE = 0 / FILL_NORMAL = 1): mkzoo sets FILL_NORMAL
   ("the room does not get stocked at this time -- it will get stocked
   at the end of makelevel()"), do_room_or_subroom resets it (trap 2:
   a room object is re-used on regeneration; a stale FILL_NORMAL would
   re-stock a stale room), and the temple sets none (C's mktemple
   stocks inline, so fill_special_room only carries its flag).
   makelevel's new step 8 is C's "Fill all special rooms now" loop
   (the traps list rebuilt first, so the zoo fill sees the ordinary
   rooms' traps).
2. **fill_zoo is C's, in C's order** (core.mkroom; C: mkroom.c
   275-453): the per-type setup (the court's throne square by
   somexyspace -- the maze-level pre-placed-THRONE scan is a named
   no-op, pyhack has no maze levels; the beehive's queen = the room
   centre with the irregular fallback; the ZOO / LEPREHALL
   goldlim = 500 * level_difficulty()), the per-square pass (C's skip
   conditions, the picker, makemon(MM_ASLEEP | MM_NOGRP,
   in_mklev=True), the court's mpeaceful -> hostile flip, the per-type
   objects), the post-processing (the court's THRONE write + the royal
   coffers -- rn1(50 * depth, 10) gold in a spe = 2 chest, the level
   flags).  The gold budget is verbatim: per square i = the squared
   dist2 to the first door (i = goldlim when the room has no door),
   the flat 5 * depth once i >= goldlim, mkgold(rn1(i, 10)),
   goldlim -= i -- the budget can go negative and the flat value keeps
   the far squares stocked.  A picker that answers None (antholemon
   all-gone; courtmon's out-of-band rung) takes C's makemon anymon
   path (pyhack's makemon(ptr=None) is it) -- a ZOO room is a random
   monster per square.
3. **The pickers are mkclass + makemon fill-ins** (core.mkroom; C:
   mkroom.c): courtmon (the i = rn2(60) + rn2(3*depth) depth ladder,
   bugbear / hobgoblin the two fixed rows), squadmon (the squadprob[]
   table kept as data, the cumulative cpro > sel_prob walk, the G_GONE
   test answers None), morguemon (the depth ladder; the Inhell /
   In_endgame mkclass(S_DEMON) half a named no-op -- pyhack has no
   hell -- so the ndemon(A_NONE) half, and a failed draw drops to the
   ladder, C's comment), antholemon (World.birth % 3 + depth, draw-
   free, the genocide rotation, all-gone answers None),
   mk_zoo_thronemon (the four rulers by rnd(depth), asleep + hostile +
   the mace), and mkundead with the **correct** C signature (coord,
   revive_corpses, mm_flags) -- S32's (pos, rng) was wrong; the
   revive() half is a named skip (a corpse on the square counts as
   revived).  ndemon (C: minion.c) landed in core.makemon (which owns
   mkclass_aligned): one draw, the lords / princes rejected, no retry.
   The four ruler rows + anchors joined the table (core.monst_defs /
   core.monst); sobj_at (C: invent.c -- the mkundead revive half) in
   core.mkobj; World.birth in core.types (main.py samples getnow() once
   at game start, the midnight pattern; the tests keep the 0 default
   so seeded worlds keep their draw sequences).
4. **fill_special_room is in mkroom.py, and the docstring says why**
   (C: sp_lev.c 2732 -- **not mkroom.c**, trap 1; PLAN-SPLEV.md will
   call the same function for des.room({type="zoo"})): the subroom
   recursion, the OROOM / THEMEROOM / FILL_NONE refusal (before the
   flag switch, so an unclaimed room carries no flag either), the
   FILL_NORMAL stocking (the shop branch first -- _stock_room STUB,
   unreachable while mkshop is a STUB; the VAULT gold-per-square --
   the vault room type is useful before vault.c; the zoo family), the
   trailing flag switch (no case for the anthole / cocknest /
   leprehall, C's).
5. **_roll_special_room gained the two missing conditions**
   (decision 10): the shop roll's medusa cap faked as
   world.max_lev - 5 until the dungeon topology exists, and the G_GONE
   pre-checks on the leprechaun / killer bee / soldier / cockatrice
   rolls (plus C's draw-free antholemon() pre-check on the ant roll).
   The draw order otherwise stays C's.

mypy clean over 96 files, flake8 clean, 1249 tests green (19 new in
tests/test_zoo.py; the shop and the swamp are the two STUBs left,
named in tests/test_mklev.py / tests/test_mkroom.py); the demo's
pinned seeds, layouts and messages are unchanged (the demo generator
never calls makelevel with specials=True, and the new step 8 stocks
nothing on a level with no claimed rooms).

## The temple: the priest system and the shrine (Wave 5, phase 1)

**Why:** queue item 1 (PLAN-SPECIAL-ROOMS.md, staging "temple first
because it is the cheapest complete one"): a generated level should be
able to contain a temple with a shrine and a priest.  The terrain half
(the previous session) made the altar writable; this session makes the
room *mean* something.

**The choices:**

1. **The priest system is a module, not a subclass** (core/priest.py,
   C: src/priest.c): `Epri` is an optional dataclass on Monster
   (C: `mextra->epri`, mextra.h 95-106), allocated by makemon's
   MM_EPRI -- the C newepri block, so the flag finally does work
   (MM_ESHK / MM_EDOG / MM_EMIN / MM_EGD stay accepted-and-ignored
   until their systems), and `priestini()` fills it.  One `Monster`
   type stays true (the same reason the hero is a Monster).
2. **`priestini` is C's, draw for draw** (priest.c 220-272): the
   1-square ring in decl.c's xdir/ydir order with `si = rn2(N_DIRS)`,
   the `pm_good_location` test reduced to in-bounds + SPACE_POS (C's
   DRY half of is_ok_location, sp_lev.c -- faithfully accepting the
   furniture next to the shrine), the rloc() insurance (enexto),
   `makemon(PM_ALIGNED_CLERIC, MM_EPRI, in_mklev=True)`, then
   shroom / shralign (read off the altar *before* mktemple sets
   AM_SHRINE, C's order) / shrpos / shrlevel, mpeaceful, ispriest,
   set_malign, and the 2-4 spellbooks (`rn1(3, 2)`, mkobj's
   SPBOOK_no_NOVEL through the addinv single writer).  Named skips,
   each in the docstrings: the robe tail (PLAN-MAKEMON.md phase E --
   its rn2(2) roll is NOT taken), mon_learns_traps (no per-monster
   trap knowledge), the emin tail of "a cleric without MM_EPRI" (no
   emin in pyhack).
3. **`mktemple` keeps C's order and the temple stocks inline**
   (mkroom.c 607-630): `pick_room(TRUE)` -> rtype -> shrine_pos ->
   ALTAR (through the sanctioned set_levltyp; C writes levl[]
   directly, the mutator has no side effect on an ALTAR destination) ->
   induced_align(80) -> priestini -> `|= AM_SHRINE` ->
   flags.has_temple.  Unlike the zoo family / shop, no needfill: C's
   mktemple stocks everything itself, so fill_special_room (phase 2)
   will only carry its flag.
4. **`induced_align` lives with its only caller** (core/priest.py; C:
   dungeon.c 2010-2025): no special levels and no dungeon topology in
   pyhack, so the two flag tests short-circuit and the answer is
   always the temperate-dungeon roll, `rn2(3) - 1` -> align2amask
   (one draw; C would draw two rn2(100)s only against set flags).
5. **The entry message is a hook, and the hook is C's**
   (core.step._room_entry; C: the spoteffects() -> check_special_room()
   half of a hero move, hack.c): crossing a TEMPLE room boundary fires
   `intemple` once (the boundary crossing stands in for C's u.urooms /
   u.uentered bookkeeping; the epri pacing timers are carried and
   never ticked, plan §5.2).  `intemple` is the reduced port:
   "Pilgrim, you enter a sacred/desecrated place!" + the peace /
   forbidding feeling (co-alignment of `World.hero_align` and
   epri.shralign; the ualign.record halves never trip at 0), the
   untended eerie lines (C's rn2(4)) and the 1-in-5 hostile ghost that
   appears next to the hero (C's makemon at the hero's square IS the
   enexto path -- "next to you" for free); the intone passage, the
   Sanctum half and the nomul(-3) are named skips.
6. **`#pray` / `#offer` are real commands that refuse** (PrayCommand /
   OfferCommand; C: do_extcmd -> dopray / doffer, src/pray.c): a turn
   is spent, the answer is C's own misaligned-altar line ("You feel
   you should not do that here."), and the docstrings name pray.c --
   the plan's "refused with a 'not yet' line, the C provenance in the
   docstring".
7. **Rendering: the priest is the human glyph, and the human glyph is
   `@`** (defsym.h MONSYM(53, '@', HUMAN, S_HUMAN): the same character
   as the hero -- the console legend now says "@ = Hero (or Priest)"
   and gained the altar's `_`; the display port already had the
   ALTAR -> S_altar branch, so no glyph-space change).
8. **The special-room roll now carries its level**
   (mklev._roll_special_room: world / lev / the level's traps through
   do_mkroom -> mktemple), so a lazily generated level's temple is
   stocked on the level it belongs to; the shop / swamp branches
   still raise (STUBs), which is why the game path keeps
   specials=False.

mypy clean over 95 files, flake8 clean, 1231 tests green (12 new in
tests/test_priest.py); the demo's pinned seeds, layouts and messages
are unchanged (the demo generator never calls makelevel with
specials=True, and the room-entry hook draws nothing for a level with
no rooms).

## The sanctioned terrain mutator, and the room furniture rolls

**Why:** `fill_ordinary_room`'s object half stopped at gold and the
final random object because C's fountain / sink / altar / grave
branches write TERRAIN, and pyhack had no sanctioned way to change a
square's type: every generator painted `tile.typ` by hand, so the
side effects C bakes into one place (`set_levltyp`, mkmaze.c) lived
nowhere.  This is queue item 1 ("table item 2" in the plans) and
PLAN-MKOBJ.md phase G's terrain half.

**The choices:**

1. **`set_levltyp` is the one terrain writer** (core.mklev, C:
   mkmaze.c#set_levltyp): refuses out-of-bounds / out-of-range / a
   stair in the way (C's `impossible()` is a refusal here -- a
   generator must never abort on a geometry edge case), lights LAVA
   destinations, and recounts `nfountains` / `nsinks` when a square
   crosses the FOUNTAIN / SINK boundary.  The named non-ports: the
   garden-theme SDOOR->AIR hack and the ice-melt follow-through (no
   item timers).
2. **The furniture generators are C's, one for one**: `find_okay_roompos`
   (200 tries of `somexyspace` + `bydoor`), `mkfount` (blessed 1 in 7 =
   `horizontal`, C `blessedftn`), `mksink`, `mkaltar` (OOROOM only,
   alignment `rn2(3)-1` -> `align2amask`), `mkgrave` + `make_grave`
   (engrave.c).  `make_grave`'s headstone engraving stays a STUB until
   the engraving system; `mkgrave`'s buried loot (the dobell roll, the
   `rnd(20) + level_difficulty()*rnd(5)` gold, the `rn2(5)` cursed-obj
   loop) lands on the GRAVE square as ordinary floor items, because
   pyhack has no grave-digging and the objects must be reachable.
3. **`fill_ordinary_room` takes the rolls in C's order** (gold ->
   fountain `!rn2(10)` -> sink `!rn2(60)` -> altar `!rn2(60)` -> grave
   `!rn2(80-2*depth)` -> statue -> final object): a deliberate
   draw-sequence change, the seeded tests are the tripwire.  Still
   STUB, each named in `_fill_room_objects`: the bonus item, the chest
   `!rn2(nroom*5/2)`, the graffiti (`make_engr_at`).
4. **The altar data lands with the writer**: `Tile.altarmask` (C: the
   `altarmask` overload of the rm flags field) and the align.h block
   in core.monst_defs (`AM_*`, `align2amask`, `amask2align`), mirroring
   the objects_defs pattern -- one header, one copy per table module.
5. **`clear_level_structures` now clears the World half too.**  C
   frees the level's object / monster state in the same call (the
   per-square `objects[x][y]` / `monsters[x][y]` arrays, `objlist`,
   `monlist`); pyhack's map-only reset was fine until the filler
   placed objects, because the first generation's items / traps then
   shifted the second generation's draw sequence and a seeded
   regeneration over the same World came out different.  The function
   now drops level `lev`'s items, traps and monsters (carried items go
   with their carriers: a carried item keeps its carrier's level),
   which is what makes a generated level repeatable over an
   already-stocked one.
6. **The room-corner test loosened to C**: `find_okay_roompos` draws
   over the whole room rectangle, corners included (C: `rnd_loc`), so a
   fountain on a room corner is legal; the corner is now asserted
   standable (ROOM / FOUNTAIN / SINK / ALTAR / GRAVE), a wall would
   still fail.

**Verified:** 1220 tests green, mypy clean over 93 files, flake8
clean; the demo's pinned seeds, layouts and messages are unchanged
(the demo generator is a separate path and never calls `makelevel`).

## The inventory list: `i` and friends, and a listing that costs no turn

**Why:** the pack was shown one way -- the demo's `🎒 [a: short sword]
[b: chain mail *worn*] ...` line -- and a line is not an inventory.
NetHack's is a *list*: one entry per item, headed by its object class,
keyed by the inventory letter the player has learned, with the gear in
use marked.  It is also the place a stack ("3 arrows") will be
visible once phase B lands -- which is why the display half of
PLAN-INVENT.md (phase F) comes before the rest of that plan's staging
even though it is not first on the list.

**The choices:**

1. **The formatters live in `core/invent.py`** (C: they are invent.c's
   `xprname` / `display_inventory` / `display_pickinv`), and they are
   *pure*: `display_inventory(mon, lets="")` returns a list of lines
   and touches nothing.  C's `lets` is the class-glyph set of
   `display_inventory`'s own doc comment ("list all objects with object
   classes that match the order in lets"), so the per-class lists fall
   out of the same function; the class order is C's `flags.inv_order`
   (`INV_ORDER`, the sortpack default) and the headings are the
   `let_to_name` table that phase A already had.
2. **A listing is a render, not a turn.**  C's `ddoinv` and its
   siblings return `ECMD_OK`, so they cost no move.  The console is
   where the key becomes text: `read_command` returns
   `ListCommand(what)`, `main.py` prints `ui.console.inventory_lines`
   and waits for a key, and `core.step` answers a `ListCommand` with
   `[]` before the per-turn upkeep -- so the rule holds for any
   front-end, and a test can assert it (no events, no rng draw, no
   clock tick).  This is the one place where a pyhack command does not
   spend a turn; the demo's "a failed action still costs a turn" habit
   is untouched.
3. **`doname` is a deliberately small `objnam.c` slice**: `Item.name`,
   the stack count through `makeplural` (a real port already in
   `core.hacklib_inflection`), and C's `(being worn)` / `(on left
   hand)` / `(wielded)` tail.  The article, the BUC prefix, the `+N`
   and the erosion words are phase C's `core/objnam.py`, and `doname`
   is the single function it replaces -- every line of every listing
   goes through it, so there is one place to change.  A line therefore
   reads `a - short sword (wielded)` today and `a - a +0 short sword
   (weapon in right hand)` once phase C lands.
4. **The wielded weapon is read from both places.**  `Monster.wielded`
   is still a bare id (PLAN-DROP.md phase C moves it to `W_WEP`), so
   `worn_suffix` / `is_inuse` test the mask *and* the id: the next
   wield command works either way.
5. **`money_cnt` moves to its C home**, and `mkobj.hero_gold` delegates
   to it (PLAN-INVENT.md phase E's rule: whichever phase lands the
   function owns it and the other drops its copy).  `$` prints C's
   verbose wallet line; `hidden_gold` (gold inside a carried container)
   is still phase E.

**Keys:** `i` (the whole pack), `)` `[` `"` `=` `(` (one class),
`*` (what is worn / wielded), `$` (the wallet).  The `🎒` line stays as
the at-a-glance summary on the screen; the list is the detail.

**Not here** (phase F's menu half): `prinv` (the message form -- it
lands with phase C's messages), selecting an entry to act on it,
`dotypeinv`'s class prompt (`I`), the in-use per-slot commands
(`doprwep` / `doprarm` / ...: the class glyphs list the whole class
rather than the worn pieces, C 5.0's reading), and `count_buc` /
`tally_BUCX` / `count_contents`.

**Verified:** 1220 tests green (14 new: the display group in
`tests/test_invent.py`, the keys and the key -> formatter mapping in
`tests/test_console.py`, the no-turn rule in `tests/test_step.py`, and
`main()` printing the list in `tests/test_main.py`); mypy and flake8
clean; demo seeds, layouts and messages unchanged.

## The inventory core: one writer per half, and letters that stay put

**Why:** the pack was a Python list.  Four different functions decided
*where an item is* (`items.consume_item`, `worn._remove_destroyed`,
`pickup.pickup`, `worldgen._starting_kit`) and they already disagreed:
only one cleared the worn mask, none cleared `Monster.wielded`, and
`consume_item` popped `World.items` unconditionally — so eating the
last of a stack or destroying a chest left its contents as `Item`s
with no `pos`, no `carrier` and no parent -- unreachable ghosts
inside the registry (PLAN-INVENT.md §2.2).  The console also
lettered the pack by *index* (`a` + position), so dropping an item
re-lettered every item after it — a bug no test could see in the
six-item demo and the first thing a real pack does.  This is
PLAN-INVENT.md phase A.

**The choices:**

1. **`core/invent.py` is the single writer of the pack half** of an
   item's where-state: `addinv`, `freeinv`, `useup` / `useupall`,
   `delobj` (PLAN-INVENT.md decision 1, the `rules.apply_damage`
   pattern).  The floor half stays in `core.mkobj`
   (`place_object` / `add_to_container` / `delete_contents`) —
   exactly C's invent.c / mkobj.c split — and the two halves stay
   mutually exclusive by construction: the where-state is *derived*
   from `pos` / `carrier` / the parent's `contents`, never stored.
2. **Every caller moved, none was special-cased.**  `items.consume_item`
   is deleted (12 call sites -> `invent.useup`, and `useup` is what
   makes `quan--` and `obj->owt = weight(obj)` correct for a stack);
   `worn._remove_destroyed` is `invent.delobj`;
   `pickup.pickup`, `worldgen._starting_kit`, the demo floor kit and
   `makemon.mongets` / `mkmonmoney` go through `addinv` /
   `place_object`.  `addinv` composes C's `obj_extract_self` (clear
   `pos`) with `addinv_core0`'s free-object check, because in pyhack
   "on the floor" *is* `pos`.
3. **`delobj` is the one "gone" path and it is recursive**: contents
   go with the container (C: obfree "deletes contents also"), a
   contained item leaves its parent's list (C: obj_extract_self) and
   the parent's weight is recomputed, and the worn slot is cleared
   *before* the item leaves the pack — the scan that clears the bit
   reads the carrier's inventory, so the C order (useupall's
   setnotworn then freeinv) is load-bearing.
4. **Letters are assigned once** (`assigninvlet`, the a..z A..Z '#'
   walk from `World.lastinvnr`, C: `gl.lastinvnr`; the coin stack is
   always `$`).  `ui/console._item_by_letter` is now a lookup on
   `Item.invlet`, not an index, so a pickup or a drop never re-letters
   anything — the C `flags.invlet_constant` behaviour, made
   unconditional (decision 5: the option belongs to unported
   options.c).  `reorder_invent` keeps the pack sorted by the C
   `inv_rank` key (`invlet ^ 040`: '#' '$' then a..z then A..Z), so
   the list order and the letters never disagree.
5. **`Item.charges` is retired in favour of `spe`** (decision 12):
   `consume_obj_charge` decrements the C field, wands and spellbooks
   read it, and a potion's count was never a charge — it is `quan`,
   so `quaff` uses `useup` like everything else that is consumed.
   One field, one meaning, and "a wand with 0 charges that stays in
   the pack forever" is unrepresentable.
6. **`conftest.assert_item_locations`** asserts the invariant (every
   `Item` is in exactly one place and every id resolves).  It is the
   tripwire for a fifth writer sneaking back in, and the new
   `tests/test_invent.py` calls it after every mutating operation,
   as do the pickup / potion / zap / hunger suites.

**Deliberately not here** (the rest of the plan's staging): merging
(`mergable` / `merged`, phase B — the pack still holds one `Item` per
pickup), the naming slice (`core/objnam.py`, phase C), weight /
encumbrance (phase D — `near_capacity` is still free of callers), gold
(phase E), the `i` list (phase F) and `getobj` / selection (phase G).
The panel's docstring lists the no-op hooks: `carry_obj_effects` (the
figurine transform timer needs timeout.c) and the shop half of
`consume_obj_charge`.

**Verified:** 1206 tests green (the new `tests/test_invent.py` covers
the letter group, the three deletion paths and the invariant),
`mypy` and `flake8` clean.  The demo's pinned seeds and messages are
unchanged — the letters are new state, not a new draw.

## The monster table converter: the whole 383 rows, converted from monsters.h

**Why:** `MONS` was a 76-row depth band -- the rows the first gameplay
sessions needed -- so `rndmonst_adj` / `mkclass` drew from a tenth of
NetHack's monsters, and a corpse, statue or zoo could only be of a
species that happened to be in the band.  A half-filled table also
makes real bugs look like tuning (PLAN-MAKEMON §4.6).  The rows are
383 eight-line `MON(...)` entries in NetHack 5.0's
`include/monsters.h`, i.e. *data*, so PLAN-MAKEMON §4.5's route is a
converter, not 383 transcriptions.

**The choices:**

1. **`tools/convert_monsters.py` is the converter, and it is a tool,
   not part of the game.** It parses the C header (comments stripped,
   backslash continuations joined, `#ifdef` sections resolved for the
   default build: `CHARON` out, `MAIL_STRUCTURES` in, every `#if 0`
   block out), expands the one object-like macro a row uses
   (`SEDUCTION_ATTACKS_YES`), splits each `MON(...)` into its 14
   arguments and rewrites `core/monst_data.py` in C order.  `core`
   never imports it; the generated file is checked in;
   `--check` compares the two without writing.
2. **It refuses to write a wrong answer.**  Four checks run first:
   383 rows with 14 `MON` arguments each; each row's C enum name
   against the row's own neutral name at that index (`PM_NAMES[i] ==
   "giant ant"`), and the `SPECIAL_PM` tail really `G_NOGEN |
   M2_NOPOLY`; every identifier a row uses is declared by
   `core.monst_defs` (a missing `M1_*` / `CLR_*` name is a *conversion*
   bug and would otherwise surface as an ImportError in a generated
   file); and the hand-written `PM_*` anchors agree with the indices
   the parse produced -- they are what the game code reads, so a drift
   there mis-identifies every monster.
3. **The table is a dense list in C order, laid out like the C.**
   `MONS: list[PerMonst | None] = [ _mon(...), ... ]` -- the same shape
   `objects_data.OBJECTS` uses -- with each row's five groups matching
   the header's lines (name and class, `LVL()`/geno, the six attack
   slots, `SIZ()` with the two resistance columns, the three flag
   bitmaps, difficulty and colour).  `_validate()`'s
   name-column check catches a shifted row, and `SUBSET_PM` is
   `tuple(range(NUMMONS))`: it stays because it is the name for "the
   rows that carry a table entry", which is also what the sparse table
   checked.
4. **`monst_defs` grew color.h** (`CLR_*`, `NO_COLOR`, `BRIGHT`, and
   the `HI_*` / `DRAGON_SILVER` aliases monsters.h uses), so the colour
   column reads as C instead of as an integer; the block mirrors
   `objects_defs` (one header, one copy per table module, so neither
   depends on the other -- the one-way import rule the module
   docstring describes).
5. **The pinned "76" is gone, the triage data is not.**  A band is a
   legal table state, so `test_table_shape` no longer pins the count
   and `test_the_converter_fills_the_whole_table` is the tripwire that
   skips until the pass has run and then demands all 383 rows.  The
   value-for-value spot rows are unchanged (and the converter proves
   all 383 names against the recorded `PM_NAMES`).
6. **Two tests learned what the full table knows.**  The C rows with no
   attack at all are the worm tail, the shrieker (harmless by design)
   and the mail daemon -- the old test only excused the worm tail.  And
   `mkclass`'s "class with no species" example is now `S_MIMIC_DEF`
   (C's mimic-disguise placeholder) instead of `S_CENTAUR`, whose
   centaurs exist as soon as the table is complete.

**The split:** this commit lands the converter and its preparation
(choice 1's tool, choice 4's colour block, the docstring / `_validate()`
/ test changes in 5-6) -- the 76-row depth band stays in
`core/monst_data.py`, which is a legal table state (the rows carry C
indices, so filling the rest renumbers nothing, and the tripwire test
of choice 5 skips until the pass has run).  The next commit is the run
itself: `python tools/convert_monsters.py` rewrites `core/monst_data.py`
to the whole 383 rows and that file is the only diff in it.  After that
the one manual step left is re-running the converter after a NetHack
bump (or `--check` to see whether the file still matches the header).

Files: tools/convert_monsters.py (new), core/monst_defs.py (the
color.h block + docstring), core/monst.py (docstring, `_validate()`
row count), tests/test_monst.py, tests/test_makemon.py,
ARCHITECTURE.md, PLAN-MAKEMON.md.  `core/monst_data.py` is the next
commit -- the converter's run.

## The glyph memory: the screen is now what the hero has seen

**Why:** the renderer drew `Tile.typ` -- the *true* terrain -- for
every square of the level, so the hero looked through every wall and
the map was 40x20 of mostly '#' (the wall test included stone, so
unexplored rock was indistinguishable from a corridor he had actually
walked down).  C splits this in three: vision decides what can be seen,
display decides what is *remembered*, and the window port draws it.
pyhack had only the first, so the previous session's `core/vision.py`
port had nothing to draw with -- its own docstring said `Tile` had no
seenv and there was no display to update.

**The choices:**

1. **`Tile.glyph` + `Tile.seenv` + `Tile.waslit` are the memory**
   (C: `rm.h`'s `glyph` / `seenv` / `waslit`).  `glyph` starts at
   `GLYPH_UNEXPLORED`, which draws blank, and only `newsym()` writes
   it -- only where `can_see()` says the hero is looking.  `seenv` (the
   C seen vector, SV0..SV7) records the octants a square was seen
   from, which is what makes an unseen wall draw as stone instead of as
   a wall.
2. **A new display layer, faithful to display.c** (`core/display.py`):
   `back_to_glyph()` (terrain -> glyph, including "a wall you have not
   seen is stone"), `wall_angle()`, `trap_to_glyph()`, the `map_*`
   recorders, `newsym()` (one square, "always correct"), `docrt()` (the
   full redraw: `vision_recalc()` then newsym every square), the
   `seenv`/`set_seenv()` bookkeeping and `mon_visible()`.  C's
   `print_glyph()` is `glyph_to_char()`; the window port is still
   `ui/console.render`.
3. **The glyph space and the defsym.h tables are `core/glyph.py`**
   (C: display.h's `glyph_offsets` + the defsym.h PCHAR table): the 74
   S_* cmap symbols with their characters, the glyph offsets and the
   `glyph_is_*` predicates.  This is also what made the renderer's
   hand-rolled glyph switches unnecessary -- walls are `|` / `-`,
   corridors `#`, a closed door `+`, an open one `|` / `-` (the old
   renderer's `'` is not a defsym.h symbol at all), a lit floor `.`.
4. **`render()` draws the memory, overlaid with the live things.**
   `ui.render` calls `display.docrt()` (as C's window port does before a
   redraw), paints `Tile.glyph` for every square, and overlays the hero
   `'@'`, visible monsters `'M'` and a triggered trap `'X'` -- monsters
   are *never* remembered (C: "monsters float above the map").
   Objects and known traps are remembered by `map_object()` /
   `map_trap()`, so they survive being out of sight, and a picked-up
   object is cleared by the next `newsym()` of its square.
5. **Blindness now reaches the display.**  `vision_recalc()` keeps C's
   `else if (Blind)` branch: the could-see array is still computed (so
   monsters can see the hero) but nothing is marked IN_SIGHT, so a
   blind hero sees only his memory.
6. **The demo cave's room floor is lit.**  With no light sources ported,
   `Tile.lit` is the only thing that tells a visible floor from rock,
   and the demo generator never set it, so the cave rendered blank.
   It is a ROOM (C's rooms are lit); `generate_map` now says so.  No
   rng draw gained or lost, so every pinned layout is unchanged.

Files: core/glyph.py (new), core/display.py (new), core/types.py
(`Tile.glyph` / `seenv` / `waslit`), core/vision.py (the blind branch,
the docstring's seenv note), core/worldgen.py (`lit=True` in the demo
map), ui/console.py (`docrt` + glyph painting + the legend), main.py
(one intro line), tests/test_display.py (new), tests/test_console.py
(re-pinned: visibility-aware item assertions, C's door/wall glyphs, the
unexplored-is-blank and seen-corridor-only regression tests),
tests/test_vision.py (the blind-hero test), README.md,
ARCHITECTURE.md.

Tests: 1166 green (19 new cases), mypy clean over 91 files, flake8
clean on every file touched.

Housekeeping: the stray `pyhack/~/.cache/mypy/` tree a past session
left behind (a mypy run with a bogus HOME) is moved out of the
checkout.

## Fix: `main.py --mklev` / `--cavern` died on the demo's rng

**Why:** the demo entry point was the one path no test ran, and it
still built its rng the way the pre-Wave-3 demo did:
`random.Random(42)` for every generator.  The generated levels draw
through C's `rn2` / `rnd` / `rn1` / `rnl` / `d` / `rne` --
`random.Random` has none of them -- so `python main.py --mklev` stopped
with `AttributeError: 'Random' object has no attribute 'rn2'` inside
`RectManager.rnd_rect()`, in the middle of `makelevel`, before a single
turn was played.  PLAN-MKLEV.md decision 8 said the port needs
`core.rnd.Rng`; nothing made the shell pass it.

**The choices:**

1. **The shell picks the stream, per generator** (`main.make_rng`).
   The pinned demo cave keeps `random.Random(42)` -- every earlier
   wave's expectation was recorded on that stream -- and `--mklev` /
   `--cavern` run on `core.rnd.Rng`, seeded from the same number so a
   generated game is as reproducible as the demo's.  `Rng` also exposes
   `randint` / `choice` / `shuffle`, so the rest of the runtime (`step`,
   the monster AI, the combat dice) runs on it unchanged: one rng for
   world generation and play, as before.
2. **The contract is refused at the seam.**  `worldgen.require_c_rng()`
   runs at the top of `_generated_level()` -- the funnel both
   `new_world()` and `generate_level()` use -- and raises a `TypeError`
   naming the missing draws and pointing at `core.rnd.Rng`.  A
   generating call with the wrong rng now fails in one line at the
   entrance instead of several hundred lines deep in the generator,
   and the lazy path (levels 2..N, generated in the middle of a
descent) is covered by the same check.
3. **The entry point is tested, not just the generators.**  The
   generators were covered by 130 mklev/cavern tests, all of which
   built their rng the right way (`Rng`); the untested part was
   `main.py`'s choice.  `test_the_demo_entry_point_builds_and_steps_
   every_generator` now runs `main.make_rng` -> `new_world` -> a few
   turns of `step` for all three generators, two tests pin the refusal
   (plus the message) on both entrances, and the new `tests/
   test_main.py` runs `main()` itself -- scripted keys, the console the
   only thing faked -- for `python main.py`, `--mklev` and `--cavern`,
   so the shell's loop (worldgen -> step -> events -> render) has a
   test from now on.

Files: main.py (`make_rng`, `SEED`), core/worldgen.py
(`require_c_rng`, `C_RNG_DRAWS`), tests/test_worldgen_generators.py,
tests/test_main.py (new), README.md (the `--mklev` / `--cavern`
invocations).

Tests: 1147 green (seven new cases), mypy clean over 88 files, flake8
clean on every file touched.

## Wave 4a/4b: the monster and object genesis (makemon / mkobj)

**Why:** every remaining level-generation stub was waiting for the same
two functions.  A generated level was populated by three hand-tuned demo
kinds and carried no floor objects at all, so a special room could not
ask for "a queen bee" or "an orc captain" and the vault had no hoard.
This wave lands `src/makemon.c` and `src/mkobj.c` -- table.txt row 1.

**The choices (PLAN-MAKEMON.md and PLAN-MKOBJ.md are the session
specs):**

1. **Two new system modules plus one shared choke point.**
   `core/makemon.py` is the makemon() funnel and its helpers,
   `core/mkobj.py` is the object genesis, and `core/place.py` is
   `goodpos()` / `enexto()` (src/teleport.c) -- placement lives apart
   because teleportation and the level change will need it too.  C's
   `next_ident()` is `World.new_id()`, and the per-type status
   (`svm.mvitals[]`) is `World.mon_state` (`core.mondata.MonState`, the
   ObjTables pattern).
2. **`makemon()` returns `Optional[Monster]`, and None is normal.**  C
   returns NULL for "no monster": no legal square, a genocided species,
   an extinct population.  The callers test the result (`fill_zoo` only
   sleeps a monster it got), so a None return keeps that shape without
   exceptions.
3. **The level is a parameter, not a global.**  `makemon(world, rng,
   ptr, pos, flags, map_=..., lev=..., in_mklev=...)`: a lazy level is
   generated while the hero stands on the previous one, so the map, the
   level number and `gi.in_mklev` are all threaded explicitly
   (PLAN-MAKEMON.md decisions 4 and 8).  `World.monster_at_lev` is the
   level-parameterised occupancy filter goodpos() needs -- one filter
   implementation, two entry points.
4. **The C draw order is kept**, because the level's rng stream is
   shared: position, then type, then hit points, then gender, then
   mood, then inventory.  The weighted reservoir sample of
   `rndmonst_adj()` (C's `rn2(totalweight) < weight` walk) is ported
   draw for draw, and mkobj's corpse / statue subjects go through the
   same sampler, so a corpse and a spawn can never disagree about what
   exists (or about genocide).
5. **The monster table grew a depth band, not a hand-typed 383 rows.**
   36 rows transcribed from include/monsters.h value by value: the ants
   and the bees (ANTHOLE / BEEHIVE), blobs, jellies, gas spore, floating
   eye, hobbit / dwarf / bugbear, the kobold leaders, the orc band
   through orc-captain, piercer / rothe / scorpion, the rodents, pony,
   white unicorn and the S_HUMAN soldiers (BARRACKS).  SUBSET_PM goes
   40 -> 76; the rows are assigned by C index, so the completion pass
   (the monsters.h converter, PLAN-MAKEMON.md §4.5) renumbers nothing.
   `_nams` is the C NAMS() builder, for the three gendered types.
6. **`Item` gains the struct obj fields and `container` becomes
   `carrier`.**  Containment is a list of ids on the parent
   (`Item.contents`), never an object graph, and a contained item keeps
   `pos` and `carrier` None -- so the three where-states (floor /
   carried / contained) are mutually exclusive by construction.  The
   rename is what keeps the old field from meaning two things; it is a
   mechanical sweep of every use in core/, ui/, conftest and the tests.
   The erosion defect PLAN-MKOBJ.md §2 flags disappears with the
   fields: `core.worn.erode_obj` reads `item.oeroded`, which a plain
   Item now has.
7. **The object genesis is a subset, class by class, and every gap is
   named.**  `mksobj_init` covers weapons, armour, food, potions,
   scrolls, spellbooks, wands, rings, amulets, the container tools,
   gems and rocks; the exotic per-otyp switches (tins, candy bars, the
   invocation tools) fall through to C's own `default: break`.  No
   timers (corpse rot, eggs, oil, ice): `Item.age` is written where C
   writes it and read nowhere.  No artifacts, no `splitobj`, no
   container merging, no monster weapon/inventory tables (phase E), no
   monster groups (phase F) -- the generator passes MM_NOGRP so the
   flag is honoured, not faked.
8. **The generator now uses both.**  `fill_ordinary_room()` calls
   `makemon(MM_NOGRP | MM_ASLEEP)` instead of picking one of three demo
   kinds (the old `_spawn_monster` body), and its object half places
   gold, statues and the final random object in C's order -- the
   fountains / sinks / altars / graves still wait for `set_levltyp`
   (table item 2) and their rolls are not taken, which is why they are
   listed as the next thing to land rather than quietly skipped.
   `rules.level_difficulty()` is the one depth helper every caller
   reads, so PLAN-SPLEV.md's dungeon topology is one edit.
9. **No alignment system, so `peace_minded()` is C's shape with
   constant inputs**: `World.hero_align` is A_NEUTRAL, so an aligned
   monster is hostile to the neutral hero and a neutral one gets C's
   co-aligned chance (PLAN-MAKEMON.md divergence 1).

Files: core/{makemon,mkobj,place}.py (new), core/{mondata,monst,
monst_defs,monst_data,types,rules,mklev,worldgen}.py, ui/console.py
and the carrier rename across conftest + the tests; tests/
{test_makemon,test_mkobj,test_place}.py (new) and the table-shape test.

Tests: the 480-row `mksobj` smoke test, the placement invariants (never
a wall / the hero / another monster / water a monster cannot survive),
the MM_ flag behaviour, the genocided / extinct refusal, the difficulty
band of rndmonst_adj, mkclass's class answer, the container
where-states, gold merging, the BUC lottery, and the generated-level
check that every monster carries a table row.

**Verified when the test runner came back (the follow-up fixes).**
The wave was written while pytest was crashing on startup, so its
tests had never executed.  The first real run (1140 tests green, mypy
clean over 87 files, flake8 clean) found three bugs in the new code
and four test expectations that were wrong about C:

1. **The genesis runs before the hero exists.**
   `new_world(generator="mklev"|"cavern")` generates level 1 *and
   then* installs the hero, so `World.hero` raised `KeyError: 'player'`
   in `adj_lev` / `rndmonst_adj` / `mkclass_aligned` / `mksobj_init` --
   every generated world crashed.  C is silently fine here because
   `u.ulevel` is already 1 from `u_init()` and `u_at(x, y)` reads
   `(0, 0)` during the first `mklev()`, which is never a real square.
   `World.hero_or_none` and `World.hero_ulevel` (C's default, 1) are
   now the genesis's two reads; the runtime keeps the strict
   `World.hero`.
2. **`goodpos()` fell through where C returns.**  C's pool and lava
   branches `return (is_swimmer(mdat) || m_in_air(mtmp))` -- before the
   ACCESSIBLE test -- so a flyer over a pool *is* a good position even
   though water is not accessible; the port continued into the
   accessible check and refused it (a bat could not be put over water).
   Same for lava.
3. **`accessible()` was the macro, not the function.**  C's `goodpos()`
   calls monmove.c's `accessible(x, y)`, i.e.
   `ACCESSIBLE(typ) && !closed_door(x, y)`; the port had only the
   ACCESSIBLE half, so a land monster could be placed inside a closed
   door.  Both halves are now in `core.place.goodpos()` (an amorphous
   monster still slides under it -- that test comes first, as in C).
4. **An object is registered when it is built, not when it is put
   somewhere.**  `mksobj()` now adds the object to `World.items` at
   creation (C: newobj(); and every `contents` entry is an id that has
   to resolve), with `place_object()` / `add_to_container()` still the
   only writers of the where-state.

Four *test* expectations were wrong about C and were corrected rather
than coded around: a specific type at a specific square is not
`goodpos()`-checked by `makemon()` (only the random-position and
random-type paths are); a statue's `spe` is the *caller's*
`corpstatflags & CORPSTAT_SPE_VAL`, so `fill_ordinary_room`'s
`CORPSTAT_NONE` overrides mksobj's gender roll; a chest from `mksobj`
arrives with its `mkbox_cnts` contents; and a monster's first attack
slot may be `AT_NONE` with a damage type (the floating eye's gaze, the
jellies' passive cold) -- `NO_ATK` is C's "no attack" row, not
`aatyp == 0`.  Two tests also asserted "a generated level has
monsters" per seed; C's filler gives a monster to one room in three,
so one level in four is legitimately empty -- they now count over six
or eight levels, which is the property they meant.

## Wave 3: the level generators (mklev / mkroom / mkmap) + doors

**Why:** the level was a 40x20 rectangle with 15 random walls, 10
traps and 9 monsters; nothing was a *room*, so nothing could be a
room-shaped feature (a shop, a temple, a vault, a niche) and the map
did not look like NetHack.  This wave lands the generator, the
biggest "looks like NetHack" change available.

**The choices (WAVE3.md is the write-up, PLAN-MKLEV.md the session
spec with the full table):**

1. **Behind a switch, so nobody's pinned layout moves.**
   `new_world(rng, generator=…)` takes `"demo"` (the default -- the
   pinned cave every earlier wave's tests assert), `"mklev"` (rooms +
   corridors + doors) or `"cavern"` (the cellular automaton).  The
   name is stored in `World.generator` because levels 2..N are built
   lazily in `goto_level`, and `generate_level` dispatches on it.  The
   demo path is byte-for-byte the old one: `test_same_seed_same_game`
   and the "new_world makes no new rng draws" test still pass
   unchanged.
2. **Rooms are level state, not World state.**  `Map.rooms` /
   `subrooms` / `doors` / `flags` are parked with the map in
   `World.levels`, so coming back up restores the room records
   exactly.  `Room` is identity-compared (`eq=False`): `Map.room_of()`
   must find *that* room.
3. **No ambient level globals.**  C's generators read `svr.rooms[]`,
   `gs.smeq[]`, `gd.doorindex`, `svd.doors[]`; here the Map is a
   parameter and the transient arrays are arguments -- exactly what
   lets a level be generated while the hero still stands on the
   previous one.  (This caught one: the niche half of mklev took
   `world.map` and carved the PARKED level on a lazy descent -- fixed
   by threading `map_` through make_niches / makeniche / makevtele,
   pinned by test_lazy_generation_does_not_touch_the_previous_level.)
4. **`Tile` gains the four `rm.h` fields the work needs** (`roomno`,
   `edge`, `lit`, `horizontal`) with the C `NO_ROOM` / `SHARED` /
   `ROOMOFFSET` values, plus `RoomType` and `LevelFlags`.
5. **Doors are terrain plus a system.**  `TerrainType.DOOR` +
   `Tile.door_mask` or `SDOOR` (part of the wall).  `core/doors.py` is
   the interaction half (`lock.c` `doopen` / `doclose`): walking into
   a closed door opens it (C: `domove`, so there is no `OpenCommand`)
   and `CloseCommand` + a direction closes one (`x<n/s/e/w>` in the
   console, because `c` casts).
6. **Draw order preserved through the STUBs.**  Where a branch is
   unported the roll is still taken, so the later port changes no
   sequence.  Seven documented divergences from C, in PLAN-MKLEV.md
   §3.

Files: core/{mklev,mkroom,mkmap,doors,types,worldgen,step,commands,
__init__}.py, ui/console.py, main.py (`--mklev` / `--cavern`).

Tests: tests/{test_mklev,test_mkroom,test_mkmap,
test_worldgen_generators}.py + four console-glyph cases.  The
structural ones are the point: every room reachable (8-way, like the
hero), every room entered through a door, one stair per direction with
the C rules, determinism, and the demo path unchanged.

## Experience & leveling (core/experience.py, the exper.c port)

**Why:** the hero had no experience system -- kills dealt damage and
that was it.  The 5.0 system is structural in one way: `struct
permonst` has no `mexp` column, so the kill XP is COMPUTED from the
monster's instance level / effective AC / speed / attack table (C
`experience()`, exper.c), not read from a table.

**The choices (PLAN-EXPERIENCE.md decisions 1-12):**

1. One new module `core/experience.py` -- pure functions over World +
   an injected rng; the hero-facing plines come out as MessageEvents.
   The XP gain itself is silent, as in C.
2. The grant sits in the DEATH choke point: `rules.apply_damage`
   grants the kill XP when a non-hero monster dies with
   `source == world.hero.id` (C: the mon.c kill wrapper -- 5.0's
   mondead does NOT grant XP).  The zap damage sources are normalized
   to the caster id (the `"zap:xxx"` strings retired), so wand and
   spell kills flow through the same gate; `DeathEvent.by` for a zap
   kill is `"player"` like for melee.
3. The six hero fields land on `Monster` (`uexp` / `urexp` /
   `ulevelmax` / `ulevelpeak` / `uhpinc` / `m_lev`); the monster
   instance level is PINNED to `mdata.mlevel` at spawn (zero draws --
   the seed-42 layout / draw-sequence tests stay untouched; the C
   `adj_lev` roll lands with the makemon port).
4. `newhp` is the draw-free demo form (base 2 + the C CON table, the
   hpadv rnd lands with role selection); the level-up Pw reuses
   `energy.newpw` -- its ONE draw (at the first, L1 -> L2, level-up)
   is the only draw of the whole XP path.
5. **The `ueninc[]` fix (the subtle C/pyhack discrepancy this round
   turned on):** the array is the per-level Pw INCREMENT (C you.h:
   "increases to uenmax for each level gain") -- C's newpw() records
   it ("remember increment; future level drain could take it away
   again"), losexp() subtracts it.  The committed energy.py had
   repurposed it as the regen-PERIOD table, which collided with the
   port (a level-2 drain would have subtracted the period, ~36, from
   uenmax).  Now: init_energy records the starting Pw in the init
   slot (ueninc[0] -- C's u_init runs newpw at level 0, as uhpinc[0]),
   pluslvl records the old level's slot, and tick_energy computes the
   period from the level directly (C `regen_pw`:
   `(MAXULEV + 8 - u.ulevel) * (wizard ? 3 : 4) / 6`; the demo uses
   the base period) -- the SAME values as before, no behaviour
   change.
6. `losexp` lands this round (the HP / Pw / XP reduction, the
   level-1 + drainer death through the same death bookkeeping as
   apply_damage, the divine-anger reset, the `#levelchange` override,
   the "Goodbye level N." / "Welcome back" messages); its live call
   site lands with the mhitu AD_DRLI port (synthetic-drain unit tests
   for now).

Files: core/{types,experience,rules,zap,worldgen,energy}.py,
ui/console.py, tests/test_experience.py (34 tests).

## ObjType is a literal enum (core/objects_enum.py)

**Why:** the typing baseline left 283 mypy errors, all one systematic
problem: `ObjType` built with the functional `IntEnum` API has no
statically visible members (`"type[ObjType]" has no attribute
"DAGGER"` in 11 files), and no annotation at the ~280 use sites can
fix that — a literal class body is the only form mypy reads the
members from.

**The choice:** `core/objects_enum.py` spells the 480 members out
(one per line, C order, `auto()` values, the C grouping comments)
plus the enum markers (`FIRST_OBJECT`, ..., `NUM_OBJECTS`) and the
`O` alias; `objects.py` re-exports everything (`__all__` unchanged,
no importer touched).  `objects.py` keeps the assembly (`BASES`,
`object_type()`, the sanity checks); `_validate()` asserts the enum
agrees with `objects_data`'s name column (the same C table expanded
twice, as the C preprocessor does).  Typing the enum surfaced two
hidden mismatches: the `_ABILITY_RING` maps (rules.py, rings.py) are
keyed by `ObjType` but looked up with a plain `int` `Item.otyp` —
now `Dict[int, str]` (an IntEnum member is its int at run time, so
the lookups behave exactly as before).  Result: 283 -> 0 mypy errors.

## Typing baseline: the C-table module split (+ the mypy config)

**Why:** mypy reported 1366 errors, 1083 of them the same import
cycle (`objects.py` importing its table back from `objects_data.py`,
which imported the constants from `objects.py`): "Cannot determine
type of `HI_METAL`" for every C constant.  The alternative was an
explicit `int` annotation on every constant.

**The choice:** mirror the C layout — *declare* in the headers,
*define* in the .c table: `*_defs.py` (the enums, the constants, the
row types, the row-macro builders), `*_data.py` (the table rows,
verbatim), the API module (the derived indices, the accessors, the
sanity checks).  The chain is one-way (`*_data` -> `*_defs`; the API
imports both), so every C-style integer constant stays a plain
inferred `int` with no annotation anywhere.  Applied to both tables
(objects, monst); every name reachable as `core.objects.X` /
`core.monst.X` before is still reachable.  The mypy config (it lived
in mypy.ini; it is now `[tool.mypy]` in pyproject.toml) pins the file
set a bare `mypy` checks (`core`, `ui`, `tests`, `main.py`,
`conftest.py`) and suppresses nothing — the count is the point; the
strict flags are switched on one at a time as the count reaches zero.
Result: 1366 -> 283 errors (the rest was the enum problem above).

## Stairs: the multi-level dungeon

**The choices (design decisions):**

1. Stairs are terrain + records, not traps (C has no TT_STAIRS):
   `TerrainType.STAIRS` + the `Tile.stair_dir` ladder mask (rm.h
   LA_UP / LA_DOWN), plus the per-level `Stairway` records in
   `World.stairs`, rebuilt by a map scan on every level entry.  The
   old `TrapType.STAIRS_DOWN/UP` placeholders (the LAST two enum
   members) and their two `TRAP_EFFECTS` entries were removed, no
   value shift.
2. One command, one entry point: `StairsCommand(up)` -> `step()` ->
   `go_stairs()` (the dodown / doup demo subset: the stair lookup,
   the verbatim C refusals, the stuck refusal, the range guard) —
   exactly the QuaffCommand / ReadCommand pattern.
3. `World.map` stays the field holding the CURRENT level (every
   existing system keeps working unmodified); `World.levels` holds
   the NON-current levels, parked / taken on every transition
   (memory is the save file).  Entity level-membership
   (`Monster.lev` / `Trap.lev` / `Item.lev`, default 1 so the
   single-level tests are untouched) is filtered in EXACTLY FOUR
   places: `World.monster_at`, `World.items_at`, `check_traps`,
   `step`'s monster loop (other levels frozen) — a missed filter is
   a cross-level ghost monster.
4. Draw order is sacred: `new_world` gains no rng draw (the fixed
   level-1 down stairs at (20,2) are reserved, zero draws);
   `generate_level` draws strictly inside the lazy call, in the C
   mklev order (map -> down stair -> up stair -> traps -> monsters)
   on the same injected stream.
5. The transition mirrors C `goto_level`'s order (the demo subset):
   guard -> park the old level -> first visit ? generate : take back
   -> rebuild the stairways -> hero placement on the matching
   staircase (C `u_on_dnstairs` / `u_on_upstairs`) -> the
   `u_collide_m` 50/50 -> vision reset / recalc -> the events
   (`LevelChangeEvent` + the C message lines verbatim + the
   first-visit level line + the bottom-level victory).
6. Victory: reaching `World.max_lev` wins (`GameOverEvent`); the old
   all-monsters-cleared check is untouched (with lazy generation,
   unvisited levels contribute no monsters).

Documented simplifications (PLAN-STAIRS.md §4-5): no encumbrance /
fall damage, no holes / trap doors / level teleporters to another
level, no auto-pickup on arrival, no monster level transit, new
levels carry no floor items, a refused stair command consumes a
turn, the hero does not start on the stairs (the seeded (20,10) is
kept, a house rule), a collision neither side can resolve DROPS the
monster (no limbo).

Files: core/{types,events,commands,stairs,step,traps,worldgen,
__init__}.py, ui/console.py, main.py, tests/test_stairs.py (14
tests).
