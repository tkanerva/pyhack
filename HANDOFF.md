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

**Current tree state (Wave 103, the `named skip`-prose marking pass,
BATCH 2 -- `throw.py` DONE): a COMMENTS-ONLY wave -- 149 `SKIP:`
markers now in `core/throw.py` (125 docstring-level, 24 code-site; 145
new), spanning TWO C files (dothrow.c ×143, dungeon.c ×6 -- the
ceiling / surface helpers' special-level arms), every span read against
the `../NetHack` clone.  The audit's ~12-site estimate GREW ~12× (the
Wave-99/100/101/102 lesson holding again): the module docstring's
"named skips inside the ported spans" bullet list folded whole arm
chains into single bullets (throw_obj's Mjollnir / u_wipe_engr /
cockatrice / welded / Stunned / Fumbling / role / race /
quest-artifact / encumber_msg arms; the multishot block's
multishot_class_bonus role table / weakmultishot role terms / race-bow
switch / gnome crossbow threshold; throw_ok's bknown and Mjollnir
gates; autoquiver's dknown / oartifact / uslinging gates;
find_launcher's bknown arms; dofire's uwep_Throw_and_Return opening,
flags.autoquiver-off branch, fireassist arms; endmultishot's
mon_moving half; hitfloor's uinwater / uswallow / doaltarobj / HOLE
arms; toss_up's potionhit and the artifacts / shade / blessed /
silver / udaminc / half-phys / stone-missile / petrify arms;
sho_obj_return_to_u; throwit_mon_hit's shopkeeper-catch /
snuff_candle / hot_pursuit; throwit's impaired terms, stamina drop,
four uswallow arms, steed potion, boomerang branch, uball caps,
levitation recoil, Mjollnir range, underwater cap, addinv_before's
oldslot, newsym, the Blind / Levitation message pick, artifact_hit /
Maybe_Half_Phys, ship_object, the Deaf splash gate, the shopkeeper
snatch, container_impact_dmg, check_shop_obj, drop_ball,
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
dungeon.c's ceiling / surface special-level arms).  The `needs`
vocabulary grew with: addinv-before, altars, blessings, boomerang,
caitiff, command-queue, deafness, discovery, encumber-msg, engrave,
fumbling, hit-inc, hmon, hole-trap, kicked, levitation, luck,
makemon, mon-moving, special-rooms, stamina, stun, udaminc, weldmsg,
sling (artifacts, beliefs, candles, ceiling, display, exercise,
half-damage, item-destruction, mimic, options, passive-objects, poly,
potions, punishment-ball, quest-artifacts, quests, roles, shades,
shop-billing, shop-sellobj, shop-shipobj, silver-haters, steed,
stoning, swallow, throw-food, underwater, unicorns, vision, wake,
water, zap-explode reused).  **STALE PROSE CLAIMS CORRECTED (C wins):**
the module docstring's named-skip list called the breaktest / breakobj
landing (1836-1849), the splash lines (1850-1859) and
should_mulch_missile (2278-2283) "phase F" -- all three are PORTED;
`autoquiver`'s AKLYS continue (C 424-425) claimed "until phase H's
tether" -- it IS ported; `thitmonst`'s docstring (and the function
map) claimed the egg / pie / venom / potion arms "land with phases
E/F ... until then they take C's final else" -- they ARE live with
C's dex gate (only befriend / guaranteed_hit take the final else);
`throwit_mon_hit`'s "hot_pursuit (the shop police, §5.3)" implied
hot_pursuit is unported -- it IS ported in core.shk (rob_shop calls
it), what is missing is the call site's in_rooms / u.ushops gate;
`breaktest`'s "phase F builds breakobj / breakmsg / the BREAK_EFFECTS
registry" -- they exist.  **SPAN CORRECTIONS:** throw_obj's Mjollnir
117-127 -> 122-132 (split into the wielded arm 122-126 and the
STR19(25) half 127-132), u_wipe_engr 151 -> 138, the cockatrice arm
152-163 -> 139-149, the welded check 165-168 -> 150-154, the Stunned /
Fumbling terms 148-150/171 -> 168 / 174, the quest-artifact bonus
211-216 -> 220-222, the gnome crossbow threshold 228-232 -> 230,
encumber_msg 285 -> 271, the multishot_class_bonus call 194 -> 190,
the race-bow switch 197-220 -> 193-214, the skill bonus 180-192 ->
177-188, `_multishot`'s whole span list (the entry gate 173-178 ->
163-168, the final rnd 234 -> 233, the clamps 235-236 / 237-238 ->
234-235 / 236-237), special_obj_hits_leader 2157 -> 2160.  Suite
2705 -> 2705 green (no code change), mypy 180 files, flake8 + black
clean; the `tests/test_skip_markers.py` tripwires gate the grammar
(whole ledger 718 rows, 0 malformed).  No mutation check --
comments-only (the batch-1 rule).  The remaining BIG modules for
later rounds: `kick.py` (~25 -- the suggested next), `scrolls.py`
(~30), `mhitm.py`, `shk.py` (SKIP_AUDIT §3).

**Previous round (Wave 102, the `named skip`-prose marking pass,
BATCH 2 -- `zap.py` DONE): a COMMENTS-ONLY wave -- 93 `SKIP:` markers
now in `core/zap.py` (84 docstring-level, 9 code-site), spanning EIGHT
C files (zap.c ×85, muse.c ×2, trap.c ×1, mcastu.c ×1, priest.c ×1,
timeout.c ×1, music.c ×1, apply.c ×1), every span read against the
`../NetHack` clone.  The audit's ~15-site estimate GREW ~6× (the
Wave-99/100/101 lesson holding again): the module docstring's
Simplifications list folded whole arm chains into single bullets (the
dobuzz air-level / fireball / gas-cloud / swallow-head / strategy /
riders / wake / grab arms, the six unwired dobuzz call sites, the
unported weffects() wand cases, the zhitm per-damage arms, the zhitu
arms, the zap_over_floor TERRAIN_ZAPS rows + the door-block arms + the
two tail arms, the shop billing, the spell_hit_bonus ladder, the force
bolt's own hit check, unturn_dead, the monster reflection arm and the
defended(mon, AD_x) disjuncts).  The `needs` vocabulary grew with:
air-levels, item-destruction, spell-skill, sleep-duration, riders,
monster-blind, bhit, weffects, mcastu, priest-ranged, instruments,
polyself, rebound, monflee, corpses, exploding-wands, acid-damage,
flashburn, wake, ugolemeffects, burn-away-slime (zap-explode,
shop-billing, mon-worn-gear, resistances, monster-items, gas-clouds,
strategy, grab, revival, artifacts, exercise, display, poison, poly,
steed, movement-multipliers, swallow, rogue-level,
occupation-interrupt, water, ironbars, muse reused).  **STALE PROSE
CLAIMS CORRECTED (C wins):** the module docstring's "no flee AI" (and
`_zap_undead_turning`'s "The monflee() flee is message-only") --
`Monster.mflee` / `mfleetim` and the flee walk EXIST (monmove's appr
-1; `scrolls._monflee_untimed` is the untimed subset), only monflee
itself is unported; "no mac" -- `find_mac` is live, the missing piece
is bhitm's own `rnd(20) < 10 + find_mac` check for the force bolt; the
`ubreatheu` span is 3031-3036 (3030 is the `void` line).  **NEW
deferrals the verification FOUND (never prose-marked):** the dobuzz
`u.uswallow` head (4816-4834), the `mstrategy &= ~STRAT_WAITMASK`
write (4882), `slept_monst` (4959-4960), the `wakeup` after a hit
(4961-4962), `disintegrate_mon` (4737-4770), the `newsym` refresh
(4835-4836), the `cansee` / `tmp_at` animation (4852-4862), the zhitu
nonliving / is_demon ray arm (4507-4510), the "played" killer-text
verb (4579-4581), the lightning blind (4366-4376), the
defended(mon, AD_x) disjuncts (4266 etc.), the spell_hit_bonus ladder
(3523-3558), unturn_dead (1170-1236) and its call (246), the nomul(0)
pair (4972 / 5005), the acid_damage(uwep) / twoweap rolls, the
iron-bars arm's W_NONDIGGABLE + shop record, the exploding-wand
zapverb block (5392-5409), the striking wand's shieldeff + "Boing!"
(196-200).  Suite 2705 -> 2705 green (no code change), mypy 180 files,
flake8 + black clean; the `tests/test_skip_markers.py` tripwires gate
the grammar.  No mutation check -- comments-only (the batch-1 rule).
The remaining BIG modules for later rounds: `throw.py` (~12 -- the
suggested next), `kick.py` (~25), `scrolls.py` (~30), `mhitm.py`,
`shk.py` (SKIP_AUDIT §3).

**Previous round (Wave 101, the `named skip`-prose marking pass,
BATCH 2 -- `monmove.py` DONE): a COMMENTS-ONLY wave -- 209 `SKIP:`
markers now in `core/monmove.py` (184 docstring-level, 25 code-site;
3 pre-existing: the dog.c 714-719 row re-verified, the two mon.c
1427-1436 / 1437-1445 code-site rows split and re-spanned), spanning
NINE C files (mon.c ×112, monmove.c ×76, muse.c ×10, trap.c ×4,
dog.c ×3, dogmove.c ×1, makemon.c ×1, mondata.c ×1, vault.c ×1),
every span read against the `../NetHack` clone.  The audit's ~20-site
estimate GREW MASSIVELY (the Wave-99/100 lesson holding, and then
some): the module is the biggest in the tree and its prose folded
whole C arm chains into bullet lists (the selection block's worm /
boulder / dig / garlic / bars / region / sanctuary arms, every
mfndpos gate, mon_allowflags's ten missing arms, the meat-system
arms, the appr computation's arms, wake_nearto_core's five, and the
seventeen mmove markers).  The `needs` vocabulary grew with:
paralysis, zombies, worms, monster-ranged, leprechauns, sanctuary,
water, poison-gas, grid-bugs, garlic, tight-squeeze, teleport-traps,
cold, revival, gift, typed-eggs, elbereth, rogue-level, migration,
monster-items, minvis+mspeed, large-stacks, pets, invisibility,
frozen, strategy, move-context, hiding, finish_meating, mail,
shortsighted, gas-clouds, unicorns, pet-trap-sense, cursed-items,
trap-sense, punishment-ball, mb_trapped, bear-traps, rust-traps,
flying (poly, vision, artifacts, steed, mspeed, noteleport,
kicked-location, region, boulders, dig, ironbars, sokoban, mimic,
stoning, opoisoned, mon-stun, display, mon-worn-gear, conflict
reused).  **STALE PROSE CLAIMS CORRECTED (C wins):** the can_track
"no port tracking state" note (the tracking wave landed it, Wave 91);
the mfndpos / mmove "monster-occupied square is not a candidate"
sentences (ALLOW_M / ALLOW_MDISP are live since Wave 62); the
statue / magic-trap arms claimed LIVE and the rolling-boulder arm
claimed vacuous (C verified: the port's TrapType has NO statue /
magic-trap member, while ROLLING_BOULDER IS a member and its
trap.c 1131-1135 arm is unported); the mon_allowflags isshk arm
listed dead although the port PORTS it; the meatmetal / meatobj /
meatcorpse "a pet's eating is dog.c's, unported" notes (dog_eat
landed Wave 82).  **NEW deferrals the verification found (never
prose-marked):** searches_for_item's AMULET / TOOL / TIN / EGG arms,
mmove's hider rn2(10) gate (1753-1756), `m_postmove_effect` (2049),
`maybe_unhide_at` (2062), the unicorn rloc fallback (2066-2069), the
meating head's own decrement (1747-1752), the shortsighted appr arm
(1938-1940), the fixed-tele-trap `hastrack` ALLOW_TRAPS arm
(mon.c 2366-2367), the peaceful dig avoidance (mon.c 2222-2226), the
mfndpos diagonal gate (mon.c 2250-2259).  Suite 2705 -> 2705 green
(no code change), mypy 180 files, flake8 + black clean; the
`tests/test_skip_markers.py` tripwires gate the grammar.  No mutation
check -- comments-only (the batch-1 rule, CHANGES.md Wave 101).  The
remaining BIG modules for later rounds: `zap.py` is DONE in Wave 102
(see above); `throw.py` (~12 -- the suggested next), `kick.py` (~25),
`scrolls.py` (~30), `mhitm.py`, `shk.py` (SKIP_AUDIT §3).

**Previous round (Wave 100, the `named skip`-prose marking pass,
BATCH 2 -- `mthrowu.py` DONE): a COMMENTS-ONLY wave -- 73 new
machine-readable `SKIP:` markers in `core/mthrowu.py` (61
docstring-level, 12 code-site), spanning two C files (mthrowu.c ×61,
weapon.c ×12), every span verified against the `../NetHack` clone --
the audit's ~20-site estimate GREW again (the Wave-99 lesson holding):
the full verification found deferrals the prose had folded into bullet
lists (every hero-branch catch / potion / poison / stoning arm of
`m_throw`, the thitu specials one row each, ohitmon's marcher /
vision / mimic / sound heads, the boulder arms of `linedup` /
`m_lined_up`, the propellor / silver / weld guards of `select_rwep`).
The `needs` vocabulary grew: marcher, monster-targets, hero-catch,
ironbars, unwield-states, shades, boulders, rock-throwers,
sound-effects, opoisoned, stoning, rolling-boulders, resistances,
potions, roles, half-damage, cancellation, annoyance-throttle, candles,
passive-objects, silver-haters, likes_gems, propellor,
movement-multipliers, hero-position-memory, display (poly, vision,
artifacts reused).  **THREE STALE PROSE CLAIMS CORRECTED (C wins):**
`mwepgone` (weapon.c 938) and `possibly_unwield` (weapon.c 747) are
weapon.c functions, NOT "the mon.c wave" as the deferred list claimed;
`setmnotwielded` was listed as deferred although the module PORTS it
(its own helper, riding `wield.setuwep` at C's 607 call site); the
spitmm docstring's "REACHABLE NOW" pet-hunger note was stale (landed
Wave 94).  Suite 2705 -> 2705 green (no code change), mypy 180 files,
flake8 + black clean; the `tests/test_skip_markers.py` tripwires gate
the grammar.  No mutation check -- comments-only (the batch-1 rule,
CHANGES.md Wave 100).  The remaining BIG modules for later rounds:
`monmove.py` (~20 -- the suggested next), `zap.py`, `throw.py`,
`kick.py`, `scrolls.py`, `mhitm.py`, `shk.py` (SKIP_AUDIT §3).

**Previous round (Wave 99, the `named skip`-prose marking pass,
BATCH 2 -- `dogmove.py` DONE): a COMMENTS-ONLY wave -- 55 new
machine-readable `SKIP:` markers in `core/dogmove.py` (34
docstring-level, 21 code-site), spanning three C files (dogmove.c
×44, dog.c ×8 -- the dogfood heads / royal-jelly / polyfood / garlic
arms, steal.c ×1 -- mdrop_obj's saddle-billing arm), every span
verified against the `../NetHack` clone -- the audit's ~15-site
estimate GREW because the full verification found deferrals the prose
had folded into bullet lists (dog_goal's mleashed head 506-510, the
cursed-skip's starving disjunct 538-540 and the hungry follow
disjunct 570 -- the new `hunger-goal` need, `can_reach_location`
543, the dog_invent fetch exclusions 431-436, the droppables
artifact preference 77-125, every dog_move dead arm one row each:
steed / swallow / conflict / leash ×5 / minions / kicked-location /
region; plus the dog_nutrition `eaten_stat` halving 193-196, the
dog_hunger `beg` arm 384-385 and the dogfood opoisoned / quest-
artifact heads).  The `needs` vocabulary grew: hunger-goal, mon-stun,
eaten-food-tables, quest-artifacts, minions, quests, reflection,
kicked-location, portal, swallow, conflict, beg (throw-food,
growth_tables, shop-billing, poly, vision, leash, steed, region,
sokoban reused).  The one pre-existing marker OUTSIDE the module
(types.py's finish_meating, dogmove.c 1453-1458) re-verified CORRECT
-- no prose claim turned out stale.  Suite 2705 -> 2705 green (no
code change), mypy 180 files, flake8 + black clean; the
`tests/test_skip_markers.py` tripwires gate the grammar.  No mutation
check -- comments-only (the batch-1 rule, CHANGES.md Wave 99).  The
remaining BIG modules for later rounds: `mthrowu.py` (DONE in Wave
100, see above), `monmove.py` (DONE in Wave 101, see above), `zap.py`,
`throw.py`, `kick.py`,
`scrolls.py`, `mhitm.py`, `shk.py` (SKIP_AUDIT §3).

**Previous round (Wave 98, the `named skip`-prose marking pass,
BATCH 2 -- `invent.py` DONE): a COMMENTS-ONLY wave -- 37 new
machine-readable `SKIP:` markers in `core/invent.py`, ALL
docstring-level (the module's deferrals live in docstrings, so there
are no code-site markers), spanning three C files (invent.c ×30,
hack.c ×4 -- the weight_cap arms, pickup.c ×3 -- the allow_category
arms), every span verified against the `../NetHack` clone -- and TWO
CORRECTIONS CAUGHT ON THE WAY (C wins): tool_being_used's lamplit /
LEASH arm is invent.c 4761-4762 (the prose's 4749-4763 is the whole
function), and a drafted "addinv_core0 fumble lottery (1059-1070)"
claim was DROPPED after reading C -- there is no lottery there; the
real deferred addinv arms are the quiver-preference merge (1098-1106)
and the thrown-ammunition setuqwep tail (1128-1140).  The `needs`
vocabulary grew: timers, menu, poly, airlevel+steed, wounded-legs,
globby, burning, rotting, beliefs, tools+leashes, uskin, justpicked,
options, quiver (shop-billing / roles reused).  Suite 2705 -> 2705
green (no code change), mypy 180 files, flake8 + black clean; the
`tests/test_skip_markers.py` tripwires gate the grammar.  No mutation
check -- comments-only (the batch-1 rule, CHANGES.md Wave 98).
**RECOVERY NOTE:** the Wave-98 work was left UNCOMMITTED by a dead
round; the follow-up round re-verified it from scratch (flake8 +
mypy 180 files + the whole suite, 2705 green, no edits needed) and
committed it here -- no unfinished debris was found beyond the wave
itself.

**Previous round (Wave 97, the `named skip`-prose marking pass,
BATCH 2 -- `lock.py` DONE): a COMMENTS-ONLY wave -- 19 new
machine-readable `SKIP:` markers in `core/lock.py` (7 docstring-level,
12 code-site), the first of the BIG modules, every C span verified
against the `../NetHack` clone -- and THREE STALE SPANS CORRECTED
(C wins): the resume branch is lock.c 380-403 (the docstring claimed
405-425), the magic-key arm is 101-135 (claimed 118-146) and
doapply()'s other branches are apply.c 4244-4309 (claimed
4235-4310).  The `needs` vocabulary grew: resume-context, autounlock,
apply-branches, exercise, shop-billing, box-knowledge, chest-trap,
mimic, vision, roles, hero-terrain.  Suite 2705 -> 2705 green (no
code change), mypy 180 files, flake8 + black clean; the
`tests/test_skip_markers.py` tripwires gate the grammar.  No mutation
check -- comments-only (the batch-1 rule, CHANGES.md Wave 97).

**Previous round (Wave 96, the `named skip`-prose marking pass,
BATCH 1): a COMMENTS-ONLY wave -- 38 new machine-readable `SKIP:`
markers (ARCHITECTURE.md's skip ledger) across the 14 SMALL modules
(`stairs.py`, `tame.py`, `types.py`, `rules.py`, `traps.py`,
`step.py`, `makemon.py`, `mondata.py`, `mkobj.py`, `worn.py`,
`track.py`, `mhitu.py`, `priest.py`, `teleport.py`), converting
SKIP_AUDIT §3's docstring-level `named skip` prose into the ledger
grammar (`SKIP: <c file> <span> — needs <machinery> — <what is
deferred>`), every C span verified against the `../NetHack` clone.
The `needs` vocabulary grew (throw-food, grab, anger,
scroll-discovery, roles, unaware, revisit-stream, mimic, vision, dig,
zap-explode, lined-up-stand-in, shop-room-tracking, displacement,
noteleport, save-format, wizard, underwater, artifacts, ceiling).
One stale fact corrected on the way: track.py's `initrack` claim
(the World's allocation default IS C's initrack).  Suite 2705 -> 2705
green (no code change), mypy 180 files, flake8 + black clean; the
`tests/test_skip_markers.py` tripwires are the marker validator (no
shell-execution tool exists -- see §4's tooling notes).  The BIG
prose modules stay for later rounds: `monmove.py`, `mthrowu.py`,
`dogmove.py`, `kick.py`, `zap.py`, `throw.py`, `scrolls.py`,
`lock.py`, `mhitm.py`, `invent.py`, `shk.py` (SKIP_AUDIT §3 lists
them with site counts).  **Previous round (Wave 95, the kick
encumbrance-clumsy computation): the SKIP_AUDIT §1 #5 row is
CLOSED -- THE LAST "reachable NOW" row.  `core/kick.py` gained
`_encumbrance_clumsy`
(dokick.c 225-248, C's band table verbatim: `i = -inv_weight()` /
`j = weight_cap()` (the Wave-26 invent group, the same
negative-below-cap convention -- C's `i` is POSITIVE below capacity,
the band fixtures carry a POSITIVE filler); over 70% of the capacity
the no-damage lottery `(i < j/10) ? 2 : (i < j/5) ? 3 : 4` (a 0
spends the kick with C's "Your clumsy kick does no damage." line and
C's RETURN -- no damage), then the clumsy coin: the `i < j/10` band
is ALWAYS clumsy (no die), the others `!rn2((i < j/5) ? 2 : 3)`.  The
`martial()` rescue (`goto doit`) and `passive()` stay named skips.
**`kick_monster` threads the flag:** the block draw's modulus is C's
`rn2(clumsy ? 3 : 4)`, `_can_block` gained C 257's
`(clumsy || !bigmonst)` disjunct (a clumsy hero's kick is blockable
even by a BIG monster), the block line carries C 262-264's
`"clumsy "` prefix, and `kickdmg` gained the `clumsy: bool = False`
parameter with C 45-46's `dmg //= 2` (the default keeps the
world-free direct-call shape).  **Draw discipline:** the wave ADDS
dice only above the 70% line (the band gate is draw-free); every
existing pinned `SeqRng` budget is below the line or unencumbered --
byte-identical, no re-grounded pin.  Suite **2700 -> 2705 green**
(5 new pins in tests/test_kick.py: the no-damage spend, the
per-band loss rows, the j/10 BOUNDARY pair (i=64 always-clumsy /
i=65 coin-runs), the clumsy big-monster block (the ogre, MZ_LARGE),
the 70%-gate boundary (i=195 = j*3/10, one draw only)); mypy 180
files, flake8, black clean.  Five mutation checks each turned
exactly their pins (the 70% `<` -> `<=`, the j/10 `<` -> `<=`, the
bigmonst disjunct dropped, the halving zeroed, the no-damage return
dropped) and were restored; the block-modulus `rn2(3 if clumsy else
4)` -> `rn2(4)` mutation turned NOTHING -- a DOCUMENTED MASKED gate
under `SeqRng` (`_rnl` goes through `randint(0, n-1)` and SeqRng
pops WITHOUT clamping, so the modulus never changes the returned
die; a real `random.Random` would see it -- CHANGES.md Wave 95).
**Fixture fact:** the goblin fixture is FLAT (no PerMonst row) so
the block check spends no die (the flat-monster pin's shape) -- the
clumsy-block pin carries a real row.

**Previous round (Wave 94, the breamm pet-hunger arm): the
SKIP_AUDIT §1 #4 row is CLOSED -- `core/mthrowu.py`'s `breamm`
gained C's pet-hunger arm (mthrowu.c 1138-1144): the write rides
the Wave-88 `EdogEvent` intent (`field="hungrytime"`, applied by
`core.rules.apply_edog`, which asserts the pet extra), gated
`mon.mtame and has_edog(mon) and edog(mon).hungrytime >= 10` --
C's gate is `>= 10` with the `-= 10` INSIDE (a hungrytime below 10
is left ALONE, not clamped; the audit table's "floored at 10"
shorthand means the same end state).  **THE BUG THE WAVE FOUND:**
the port's `if not utarget: return M_ATTK_HIT` early-out (the
Wave-64 monster-target short-circuit) sat WHERE C's cooldown block
ends -- but C's hunger arm is a SIBLING of the cooldown block and
runs on BOTH target shapes; the port now gates the cooldown block
(`if utarget and _rn2(rng, 3):`) instead of early-returning the
tail (the draw stream is byte-identical -- the `!utarget` arm spent
no draw in either shape).  **Draw discipline:** the arm is
DRAW-FREE (C's EDOG read is a pointer chase); no pinned `SeqRng`
budget moved.  Suite **2694 -> 2700 green** (6 new pins in
tests/test_breathhunger.py: the drop, the below-10 leave-alone,
the `>= 10` BOUNDARY gate, the mtame gate, the cooldown-locked
sibling shape, the monster-target shape); mypy 180 files, flake8,
black clean.  Three mutation checks: the arm neutered -> the 4
positive pins red; `>= 10` -> `> 10` -> exactly the BOUNDARY pin
red; the `mtame` gate dropped -> exactly the wild pin red, each
restored.  **Fixture facts (CHANGES.md Wave 94):** dobuzz has NO
caster skip -- a bounced beam re-hits its caster and the caster's
negative ac spends an `ac_value` draw on the return pass; a target
OUTSIDE the default 12-wide map is unreachable; the `run_effects`
driver CONSUMES batches, so a pin reads the applied clock, not the
intent.

**Previous round (Wave 93, the mon_would_consume_item dogfood
arm): the SKIP_AUDIT §1 #3 row is CLOSED --
`core/monmove.py`'s `mon_would_consume_item` gained C's second arm
(monmove.c 1044-1047): `mtame && has_edog` -> `ftyp =
dogmove.dogfood(world, mon, item, rng)` -> `ftyp < MANFOOD` ->
`ftyp < ACCFOOD || edog(mon).hungrytime <= world.turn` -- C's
`has_edog()` is `dogmove.has_edog(mon)` ("not guardian angel"),
C's `svm.moves` is `world.turn`, C's `ftyp` short-circuit order is
verbatim (the MANFOOD rejection costs no die beyond dogfood's own
obj_resists lottery; the hungrytime test runs ONLY for an ACCFOOD
rank).  `world` / `rng` are OPTIONAL parameters (the defaults keep
the world-free corpse-eater caller shape) and the search's pile test
(C 1423-1426) threads the turn's rng.  The module docstring's
named-skip bullet is gone; the SKIP_AUDIT row #3 is marked fixed.
**Reachability fact (pinned in the docstring):** in C the arm is
reachable through `m_search_items` only for a NON-pet -- C's own
`m_move` routes a pet to `dog_move` (1774-1777) BEFORE the search
gate, and the port keeps that routing -- so the arm changes NO
pinned walk stream (a pet never reaches the search in either
version) and every pinned `SeqRng` budget is byte-identical.
Suite **2689 -> 2694 green** (5 new pins in tests/test_monmove.py:
the meatball CADAVER arm, the MANFOOD apple refusal, the
hungrytime `<=` BOUNDARY gate, the mtame+edog gates, the
m_search_items consume-half pin); mypy 179 files, flake8, black
clean.  Three mutation checks: the arm neutered -> the 3 dogfood
pins red; `ftyp >= MANFOOD` -> `>` -> exactly the MANFOOD pin red;
the caller threading dropped -> exactly the search pin red, each
restored.  **Fixture fact:** the `<=` gate needs a BOUNDARY fixture
(hungrytime == turn) -- an interior hungrytime turned the `<`
mutation green the first time (CHANGES.md Wave 93).

**Previous round (Wave 92, the check_capacity close): the
SKIP_AUDIT §1 #2 row is CLOSED -- `core/throw.py`'s `ok_to_throw`
gained C's third gate, `check_capacity((char *) 0)` (dothrow.c 310;
hack.c 4399-4409): `near_capacity(mon) >= EXT_ENCUMBER` -> "You
can't do that while carrying so much stuff." (the `You_cant` form),
after the notake / nohands arms in C's order, serving BOTH `dothrow`
and `dofire` (C's dofire 498).  The gate is DRAW-FREE; no pinned
`SeqRng` budget moved.  **The re-grounded pin (C wins):** the old
refusal-order pin carried a 6000-unit boulder through `dothrow` and
pinned "It's too heavy." -- a PORT-ONLY artifact of the missing gate:
C's dothrow runs `ok_to_throw` (368) BEFORE getobj / throw_obj (371),
and the boulder busts EXT_ENCUMBER on its own in C TOO (weight_cap
tops out at 25*36+50 = 950 at STR/CON 18/18).  The pin now carries
the boulder through the capacity gate, pins the too-heavy arm through
a DIRECT `throw_obj` call and keeps the self-check order (127 < 133)
on the light ROCK row.  Suite **2687 -> 2689 green** (2 new pins);
mypy 179 files, flake8, black clean.  Three mutation checks (the gate
neutered -> the 2 capacity pins; `>=` -> `>` -> the level-4 pin; the
gate moved before the notake arm -> the order pin), each turned
exactly its pins and was restored.  Docs: CHANGES.md Wave 92, PLAN-
THROW.md status header + §7 row + the §3 item-2 note, SKIP_AUDIT
row #2 marked fixed.

**Previous round (Wave 91, the tracking wave): PLAN-TRACK.md is
LANDED -- C's tracking system landed end to end: the new
`core/track.py` (`settrack` / `gettrack` / `hastrack`, track.c
14-72) over the new `World.utrack` (newest LAST) + `World.utpnt`
(C's NEARDATA globals become World state); `Monster.mtrack` (C's
`mtmp->mtrack`, monst.h 116-118, MTSZ 4 -- the backtracking memory,
newest FIRST) with `core.monmove`'s `mon_track_add` /
`mon_track_clear` / `can_track` (mondata.c 621-628 -- the Excalibur
arm dead, the eyes test live).  The WRITERS are wired: `settrack` at
the step's round block (C's allmain.c 243 -- the POST-action square,
the ring-of-stealth gate reads the worn rings); `mon_track_add` at
BOTH walk tails (m_move 2064, dog_move 1315); `mon_track_clear` at
the `monflee` tail (the scare-monster flee, C 528-529), `rloc_to`
(C teleport.c 1683) and the petcall wake (C 4403).  The READERS are
wired: the `m_move` goal rewrite (C 1882-1890 -- a tracker that did
not see the hero walks toward the hero's last FOOTPRINT; C's arm
rewrites the SAME `ggx/ggy` the search gate reads, so the port
threads it through `monster_search_hook`'s new `goal` parameter and
`m_search_items`'s incoming-goal parameter -- the hero's square
stays the `mux/muy` stand-in), the m_move backtracking lottery
(C 1961-1967, `rn2(4 * (cnt - j))`), the `dog_goal` gettrack head
(C 613-643 -- the track square becomes the goal and clears `ogoal`,
the miss falls through to the Wave-80 reuse arm) and the dog_move
backtracking lottery (C 1248-1254, `rn2(MTSZ * (k - j))`).  Named
skips (each with its C span): `initrack` / `save_track` /
`rest_track` (track.c 74-105 -- no save format), `can_track`'s
Excalibur arm (mondata.c 625 -- no artifacts), the `mtrack`-slot
OVERLOADS of the migration system (dog.c 453-459 / 915-927 --
`mon_arrive` stays unported), the wizard-mode readers (wizcmds.c
1596-1599).  **The bug the mutation checks caught:** the first port
of both backtracking lotteries signalled the skip with a `break`
inside the MEMORY loop -- which only exited the memory loop, never
the candidate loop (C's `goto nxti` skips the WHOLE candidate); the
mmove mutation check turned NOTHING and the pin exposed it (the port
now rides a `skip_sq` flag + `continue`, PLAN-TRACK.md §4).
**Draw discipline:** the two lotteries are C's own and gated (only a
remembered square spends a die); `gettrack` / `hastrack` / the
writers are draw-free; no pinned `SeqRng` budget moved.  Suite
**2669 -> 2687 green** (18 new pins in tests/test_track.py); mypy
179 files, flake8, black clean.  Seven mutation checks, each turned
exactly its pins and was restored.

**Previous round (Wave 90, the catchup wave): PLAN-CATCHUP.md is
LANDED -- the `mon_catchup_elapsed_time` / `mon_catchup` machinery
(dog.c 630-727) landed in `core/monmove.py`: `Monster.lastmove`
(C's `mlstmv`, the move clock) + the catchup trio
(`set_mon_lastmove` / `update_mlstmv` / `mon_catchup_elapsed_time` --
the FULL arm chain: the LARGEST_INT clamp, the blind / frozen
(`stuck` stand-in) / fleetime floor-at-1 counters, the three escape
lotteries, the meal + `mspec_used` drops, the tameness decay
(`wilder = (imv + 75) / 150` with the decay / untame / hostile chain),
the pet starvation pre-check (the +500 / +750 clocks -- the pet goes
WILD instead of dying on the next `dog_move`), the `imv / 20` heal).
The writers are wired: `set_mon_lastmove` at the step's monster turn,
`update_mlstmv` in `goto_level` BEFORE the map is parked (C's do.c
1649).  The REVISIT HOOK is `core/stairs.py`'s getlev half (C:
restore.c 1238-1254): taking a parked level back runs every monster
of it through the catchup for the elapsed time, with C's pet
hunger-clock shift (restore.c 1252-1253) riding first.  Named skips
(each with its C span): the DEBUG / impossible heads (636-645), the
leashed-monster arm (714-719), `finish_meating`'s mimic disguise reset
(dogmove.c 1453-1458), C's restore_cham half + the hider's re-hide
lottery (restore.c 1256-1261 -- a `rnd(10)` per monster per revisit
would move every pinned stream).  `mon_arrive` (dog.c 418-627) stays
UNPORTED as a whole (its only live caller path is the migration
system -- no migrating monsters, no limbo).  **Draw discipline:** the
chain's ONLY die is the untame arm's `rn2(wilder)`; C's `rn2(0)` at
wilder 0 is UNREACHABLE (the arm is gated on `mtame` truthy) -- the
port's `_rn2` raising on n <= 0 is the C-faithful reading.  Suite
**2655 -> 2669 green** (14 new pins in tests/test_catchup.py); mypy
177 files, flake8, black clean.  Mutation checks: the tameness decay
gate -> exactly the 4 tameness pins red; the starvation pre-check ->
the 2 wild pins; the heal tail -> the 2 heal pins; the `update_mlstmv`
writer -> exactly the stamp pin (the revisit pins stay green -- a
stale clock still produces a catchup, just the wrong size); the
revisit hook -> exactly the 2 revisit pins.  **Fixture facts the wave
forced (PLAN-CATCHUP.md §5):** the demo's TWO win stand-ins bite a
level-crossing fixture -- the bottom-level victory ends the game on
the first descent (the fixtures carry depth 3) and "all monsters
cleared" ends it when the only monster is parked elsewhere (the
revisit fixtures carry a flat-stat, ASLEEP level-2 watcher --
draw-free through the refill and the walk).

**Previous round (Wave 89, the typed-food-rows wave):
PLAN-DOGFOOD-FULL.md is LANDED -- the FULL `dogfood` (src/dog.c
999-1138) replaced the Wave-73 stand-in: the LIVE starving / mblind
heads (C 1038-1042: `Edog.mhpmax_penalty` + the pet's own blind
counter), the ghoul arm (the aged-corpse DOGFOOD / stale-egg CADAVER
rows; `Item.age` for `peek_at_iced_corpse_age`, obj.h's `stale_egg`
= `world.turn - item.age > 400`), the full per-otyp switch (the meat
rows, EGG + the pyrolisk arm, CORPSE + the aged / acidic / poisonous
POISON arms + the vegan / humanoid-cannibal / generic rows, the
green-slime / garlic / tin / apple / carrot / banana arms, the
`> SLIME_MOLD` default with the starving ACCFOOD upgrade) and the
non-food default tail (the strangulation-amulet / slow-digestion
TABU, the silver / cube-organic / metallivorous arms, the UNDEF
tail); the killer-bee royal-jelly arm's queen-bee TEST is live
through the new `_find_monster` world scan.  `core/mondata.py` gained
`same_race` (C 771-871) -- the full arm chain MINUS the growth-table
walk (849-857, a SKIP marker; the gargoyle / bee / long-worm pair
arms 859-866 are explicit and carry the pair behaviour).  Named skips
(each with its C span): the `opoisoned` head (1006),
`is_quest_artifact` (1008), the royal jelly's `grow_up` half (1033),
the polyfood MANFOOD arm (1078), the garlic arm's `is_vampshifter`
disjunct (1094).  **The re-grounded pins (C wins):** the Wave-73
stand-in ranked a carrot / pancake DOGFOOD for ANY carnivore; C's
real arms (1099-1113) rank them MANFOOD for a plain carnivore (the
ACCFOOD upgrade only when starving) -- the eat-path pins in
test_apport / test_dogeat / test_dogmove / test_petmemory now carry a
MEATBALL (C 1059-1064) where the fixture needs an eaten food; the
carrot pins became MANFOOD pins (+ a blind-dog DOGFOOD pin, C
1041-1042); the cursed-carrot pin answers ONE die.  **Draw
discipline held:** no new lottery sites, no `SeqRng` budget moved.
Suite **2638 -> 2655 green** (17 new pins in
tests/test_dogfood_full.py); mypy 176 files, flake8, black clean.
Mutation checks: the ghoul arm gate neutered -> exactly the ghoul pin
red; the CORPSE POISON arms neutered -> exactly the 3 corpse pins
red; the strangulation / slow-digestion TABU arm neutered -> exactly
the TABU pin red.  The garlic arm's undead TABU arm is a DOCUMENTED
MASKED GATE (C 1035's diet gate runs first; no ported undead row
carries a diet flag).  **C facts pinned: C has NO pancake arm in
dogfood (the default's SLIME_MOLD split takes it -- AFTER slime mold
-> the carnivore side); C's `same_race` S_ZOMBIE arm is per-MLET (two
zombies of different bases match; a living human does NOT match its
zombie form); C's goblin vs orc is TRUE (both rows carry S_ORC); the
gelatinous-cube corpse is BOTH vegan and acidic (C 1073 fires first);
every ported metallivorous / undead row carries NEITHER diet flag
(the tin ACCFOOD answer and the garlic TABU arm are
fixture-unreachable).**

**Previous round (Wave 88, the pet-hunger purity wave):
PLAN-DOG-PURE.md is LANDED -- `dogmove.dog_hunger` / `dog_starve`
(dogmove.c 364-396 / 349-360) are the tree's LAST effect-yielding L1
producers: GENERATORS whose writes are intents -- the NEW
`EdogEvent(target, field, value)` (C 368 / 374-375: the edog clock /
penalty AND the halving's `mhpmax` -- `field` names
`Edog.hungrytime` / `Edog.mhpmax_penalty` OR `Monster.max_hp`,
applied by `rules.apply_edog`, which asserts the pet extra for the
edog fields), the REUSED `StatusEvent(effect="confusion", duration=1,
message=False)` (C's bare `mconf = 1` through `apply_confusion` -- the
setter speaks NOTHING on a >0 duration) and `DamageEvent` (the hp
clamp -- a DamageEvent of the overshoot, the driver's apply clamps to
0 -- and the `mondied` forced kill).  The halving arm yields mconf +
penalty + mhpmax as ONE batch (C's order), then reads the APPLIED
`mon.max_hp` / `mon.alive` (C's shape).  `dog_move`'s head DRIVES
`dog_hunger` with `run_effects`; the alive re-read is unchanged (C's
TRUE-on-starvation return has no port counterpart).  TWO behaviour
notes (deliberate): C 388's `stop_occupation` became a NAMED SKIP (the
call WRITES `world.occupation`, a producer may not write; no pin
carried an occupation and the port's framework prints its own stop
line -- an occupation-interrupt intent is a later wave's item); the
hp clamp is now applied damage (identical end state, but a clamp that
KILLS now runs the death hook -- C's clamp cannot kill).  The gate is
`tests/test_dogpurity.py` (4 AST tests); the six direct calls of
`tests/test_doghunger.py` go through a `_hunger` driver helper.
Suite **2633 -> 2637 green**; mypy 175 files, flake8, black clean.
Mutation checks: `apply_edog` neutered -> 3 pins red (the halving /
clock-reset / walk pins -- the max_hp AND the edog halves); the hp
clamp dropped -> exactly the clamp pin red; the `dog_move` drive
replaced by an undriven `list(...)` -> the MMOVE_DIED pin (the
empty-SeqRng tripwire) + the walk pin + the gate's bare-call pin red.
All restored.  **Draw discipline:** the pair stays DRAW-FREE; no
pinned `SeqRng` budget moved.  **The producer-conversion analysis is
now EXHAUSTED** (the L3 trampoline stays deliberately deferred).

**Previous round (Wave 87, the explode-purity wave):
PLAN-EXPLODE-PURE.md is LANDED — the scroll explosion loops are the
tree's FOURTH effect-yielding producer family.**  `core/scrolls.py`'
`_seffect_fire` / `explode_fire` / `explode_monster` / `mon_explodes` /
`monster_death_effects` (the last RETURNS C's corpse_chance answer —
the AT_BOOM mattk or None) are EFFECT-YIELDING GENERATORS; each walk
yields its caught-in / resists lines and `DamageEvent`s separately, so
a later square's reads see the earlier victim's APPLIED world (C's
shape, explode.c 454-456's monsters-first / hero-last).  The entry
points DRIVE: `read_scroll`'s SCR_FIRE arm and `rules.apply_damage`'
death hook run them with `run_effects` (the scroll's `useupall`, C
1866's before-the-effect consumption, stays a direct write — the
item-movement channel exception).  **No new intents**: the conversion
reuses `SeenResEvent` / `BurnArmorEvent` / `DamageEvent` / the wake
`StatusEvent` (the appliers the trap / zap waves built); `_seffect_fire`'
's inline `monstseesu` / `monstunseesu` / `process_events` and
`_hero_fire_injury`'s inline `burnarmor` are GONE (`_hero_fire_injury`
became the pure `_hero_fire_intents`; the list-shaped
`_hero_blast_injury` wrapper is RETIRED).  The latent shape the wave
ends: a gas spore killed by ANOTHER monster's blast applied its own
blast through the death hook as a list-on-list (`events +=
List[List[Event]]`) — pinned by the new chain test (two "Boom!"s on
one driven stream; C's death hook runs for ANY killer, mon.c
3184-3268).  **Draw-order fact (why no pin re-grounded):** the applied
batches draw NOTHING on the pinned paths (the fire / spore fixtures
sit at uexp 0 < newuexp(2) = 40; the burnarmor walk and the seen-res /
wake arms keep their stream positions), so every pinned `SeqRng`
budget is byte-identical; the only test change is the direct
`mon_explodes` pin (now driven, ONE rng shared with the driver).
Suite **2626 -> 2633 green** (2 new intent pins + the 5-test gate
`tests/test_scroll_purity.py`); mypy 174 files, flake8, black clean.
Mutation checks: `apply_seen_res` neutered -> the pretty-fire pin +
the zhitu seen-res pin red; the `BurnArmorEvent` emission neutered ->
the new burnarmor pin red (a LEATHER cloak erodes — the demo's elven
mithril-coat is MITHRIL and would NOT burn, `is_flammable`'s WAX..WOOD
band); the death-hook drive neutered -> the spore pin + the new chain
pin red.  All restored.  **Fixture fact the chain pin forced:**
`make_monster`'s default id is `{kind}_0` — two monsters of a kind
COLLIDE; `make_spore` now passes an explicit `id` through.

**Previous round (Wave 86, the zap-purity wave): PLAN-ZAP-PURE.md
is LANDED — the beam engine is the tree's THIRD effect-yielding
producer family.**  `core/zap.py`'s `dobuzz` / `zap_over_floor` (it
RETURNS C's rangemod — the walk applies it) / `zhitu` / `_buzz_hero` (it
RETURNS `(hero_hit, reversed)`) and EVERY `ZAP_EFFECTS` entry are
EFFECT-YIELDING GENERATORS; the walk `yield from`s the registry and
`_buzz_hero`, so a later square's reads (`monster_at`, the tiles, the
hero's hp) see the APPLIED world — C's shape.  Seven new intents in
`core/events.py` + their appliers in `core/rules.py`:
`PolymorphEvent` (the `_zap_polymorph` name write), `CancelItemsEvent`
(`cancel_items`), `TeleportEvent` (ends the PRE-WAVE DOUBLE-TELEPORT:
the old `_zap_teleport` returned `teleport_to_floor`'s list and the
closing `process_events` applied its StatusEvent a second time — the
move happened twice), `SeenResEvent` (monstseesu / monstunseesu),
`UnwornEvent` (`setnotworn` — zhitu's disintegration arms),
`SecretDoorEvent` (`cvt_sdoor_to_door`), `DoorDestroyEvent`
(`destroy_door`); the burning web reuses `TrapDestroyedEvent`, the
acid corrosion `ErodeArmorEvent`.  The entry points (`zap` / `use_wand` /
`_zap_immediate` / `cast_spell` / `breamm`) stay list-returning and
DRIVE with `run_effects` (C's dozap / spelleffects apply; the walk is
pure).  `core/spells.py`'s cast-line/beam split ended a REAL
double-apply the corridor pin exposed (the closing `process_events`
re-applied the driver's applied `DamageEvent`s — the goblin took 8
instead of 5); `_fireball` now emits `DamageEvent` intents instead of
calling `apply_damage` inline.  `breamm` yields the breath line first
then `yield from dobuzz(...)`.  **Draw-order fact (why no pin
re-grounded):** the applied batches draw NOTHING on the pinned paths
(the kill-XP / AT_BOOM draws, the erode walk and the occupation throw
keep their stream positions), so every pinned `SeqRng` budget is
byte-identical; the only test changes are the direct producer calls
(now driven) + 12 new pins (`tests/test_zap_intents.py` — the four
stateful registry entries through `use_wand`, the seen-res arms,
the single-move teleport — and the AST gate `tests/test_zap_purity.py`).
C facts pinned: the secret door's reveal is applied BEFORE the door
block reads the tile (C 5415-5416's same-pass order — the driver's
apply-before-resume is what makes the read see it); zhitu's
disintegration arms apply their `setnotworn` writes before the walk
continues.  Suite **2614 -> 2626 green**; mypy 172 files, flake8,
black clean.  Mutation checks: `apply_polymorph` neutered -> the
polymorph pin red; `apply_cancel_items` neutered -> the cancellation
pin red; `apply_teleport` neutered -> BOTH teleport pins red;
`apply_seen_res`'s learn arm neutered -> the seen-res pin red; the
reflection reversal dropped -> the breathc reversal pin red;
`apply_secret_door` neutered -> the breathd secret-door pin red.
All restored.  **Tooling note:** the pytest runner works again this
round (the Waves 52-54 "XPC connection error" did not recur).

**Previous round (the hp-regeneration bug fix): the missing `regen_hp`
tick is wired in.**  A bug report said the demo hero's hit points never
regenerated -- not even after 200 turns: C's `regen_hp` (allmain.c
631-686, the moveloop's "maybe heal" block at 288-296) had never been
ported.  `core.rules.regen_hp(world, rng)` is that function -- the
caller gate `u.uhp < u.uhpmax` (291), `encumbrance_ok = wtcap <
MOD_ENCUMBER || !u.umoved` (636) via `near_capacity` plus the new
`World.hero_moved`, `heal = (u.ulevel + ACURR(A_CON)) > rn2(100)`
(666), `U_CAN_REGEN()` = `Regeneration || (Sleepy && u.usleep)` (628)
adding a guaranteed +1 (668-669) and the Sleepy && asleep second +1
(670-671), then `heal(..., message=False)` -- called from `step`'s
upkeep after `tick_actor` and before `tick_energy` (C's order: nh_timeout
-> regen_hp -> regen_pw).  `step._do_move` sets `hero_moved` on a
successful hero step (hack.c 2968); the upkeep clears it after
regen_hp has read it (allmain.c 514).  `rings.tick_rings` no longer
heals: its RIN_REGENERATION arm would double-count C's ring (the ring
is regen_hp's U_CAN_REGEN half and now heals 1 or 2 hp a turn), so it
keeps only the teleport ring.  `SKIP: allmain.c 684-685 — needs
multi` for `reached_full`'s `interrupt_multi` line.  Suite **2604 ->
2614 green**; mypy 171 files, flake8, black clean.  Mutation checks:
the `return heal(...)` neutered -> the 7 regen pins red; the
`!u.umoved` half dropped -> the encumbrance pin red; the `can_regen`
+1 dropped -> the 3 property / ring / sleepy pins red.

**Previous round (the TRAP-PURE wave): PLAN-TRAP-PURE.md is
LANDED — the `core/traps.py` trap chain is the SECOND effect-yielding
producer.**  `check_traps` / `mintrap` / `_trigger_trap` /
`_explode_generic` and EVERY `TRAP_EFFECTS` entry are GENERATORS that
yield intent batches (the driver `core.rules.run_effects` applies each
before the producer resumes); the chain writes nothing.  New intents +
appliers: `TrapTriggeredEvent` / `TrapSeenEvent` (applied now: the
`Trap.triggered` / `Trap.seen` flag writes, still passed through),
`TrapDestroyedEvent` (C's deltrap), `TrapChangeEvent` (C 3788's
ttyp = PIT), `TrapKnowledgeEvent` (C 3819-3820's two writers),
`BurnArmorEvent` (trap.c 88-160) and `MeatingEvent` (C 3789);
`StatusEvent` gained `message: bool = True` (the intent's message flag
-- the pit's silent stuck).  `scrolls.explode_generic` is a generator
too (`_hero_blast_intents` / `_wake_nearto_intents` split out; the
list wrappers stay for explode_fire / explode_monster, still L1).
Eight `run_effects` drives: monmove (mintrap + 3 check_traps), dogmove
(1), step (3).  `core/mhitu.mattacku`'s local `hero_hp` shadow
projection is GONE (the loop reads the applied `hero.hp` -- the drift
the mhitm plan's §2 rejected: a resisted DamageEvent was swallowed but
the ledger still subtracted the damage).  New gate:
`tests/test_traps_purity.py`.  Suite **2588 -> 2604 green**; mypy 170
files, flake8, black clean.  Mutation checks: `apply_trap_triggered`
neutered -> 8 pins red; the trapped head's `not mon.alive` arm
neutered -> the new MMOVE_DIED pin red; the old `hero_hp` projection
restored -> the new live-read pin red.
**C facts pinned: the trap chain's reaction is the CALLER's
(`mmove`'s trapped head reads `mon.alive` / `is_stuck(mon)` after the
driven `mintrap`); a resisted DamageEvent leaves `hero.hp` untouched
(the driver's apply swallows it), so no shadow ledger can stand in for
the applied hp.**

**Previous round (the MHITM-PURE phase 4 wave): PLAN-MHITM-PURE.md
is LANDED — all phases.**  The RANGED arms landed: `core.mthrowu`'s
`breamm` / `breamu`, `spitmm` / `spitmu`, `m_throw`, `ohitmon`
(returns its bool), `monshoot`, `thrwmu`, `return_from_mtoss`, plus
`core.traps.minstapetrify` and `core.mhitu.mattacku` are
EFFECT-YIELDING GENERATORS (same protocol as mattackm).  `mattackm`'s
AT_BREA / AT_SPIT arms `yield from _apply_now(events)` (flush FIRST --
the stream order) then `yield from breamm(...)` / `spitmm(...)`.  The
new intent `CooldownEvent(target, turns)` (breamm's `mspec_used` write)
+ `core.rules.apply_cooldown`; the reused `StatusEvent(effect="wake")`
(ohitmon's C 382 wake), `WieldEvent` (thrwmu's wield gate through the
pure `decide_wield`) and `MonsterStoneEvent` (the egg arm).  The one
remaining write of the arm: the item-movement channel (the venom's
`mksobj` / `delobj`, freeinv / splitobj / place_object / stackobj /
addinv / setuwep) -- named in the mthrowu docstring.  Callers drive
`run_effects`: step (mattacku in `_melee_combat`, the PHASE FOUR
thrwmu / mattacku arms), shk, priest, dogmove.  Tests: `_drive` /
`_attacku` helpers in test_mthrowu / test_breathe / test_mhitu; new
pin `test_ohitmon_wakes_a_sleeping_target`; the purity gate's
`REMAINDER` ledger is RETIRED (two new tests: the ranged arms are
`yield from`-delegated and `breamm` / `spitmm` are generator
functions).  **Stream changes:** the breath's line + dobuzz's beam
intents now ride the caller's stream (the old direct `process_events`
inside breamm dropped them); ohitmon's non-lethal `DamageEvent` is
exposed (the §4.4 shape); `minstapetrify`'s "turns to stone." line is
in its yielded batch.  Suite **2586 -> 2588 green**; mypy 169 files,
flake8, black clean.  Mutation checks: `apply_cooldown` neutered ->
5 breath-cooldown pins red; the ohitmon wake yield dropped -> the new
wake pin red; the breamm breath yield dropped -> 7 pins red (hero- and
monster-target breath paths).
**C facts pinned: ohitmon reads `mtmp.alive` after the damage yield
(hence the driver must apply before the resume); `omon_adj` reads the
sleep bonus BEFORE the C 382 wake; `thrwmu`'s wield gate is the pure
`decide_wield(world, mon, NEED_RANGED_WEAPON)` + a `WieldEvent`.**

**Previous round (the MHITM-PURE phases 0-3 + 5): PLAN-MHITM-PURE.md
phases 0-3 + 5 LANDED — the `core/mhitm.py` loop is an EFFECT-YIELDING
PRODUCER.**  `mattackm` / `mdisplacem` (and `_mdamagem` / `_hitmm` /
`_melee_arm` / `_explmm` / `_gazemm` / `_gulpmm` / `_passivemm`) are
GENERATORS that yield intent batches; the new driver
`core.rules.run_effects(world, gen, rng)` pumps each batch through
`process_events` before resuming and returns `(StopIteration.value,
applied_events)` — the historical `(result, events)` shape.  New intent
events in `core/events.py` (`MonsterStoneEvent`, `ErodeArmorEvent`,
`DisplaceEvent`, `WieldEvent`, `StatusEvent(effect="reveal")`) + their
appliers in `core/rules.py` (`apply_monstone` — the old `mhitm.monstone`
body, `apply_erode_armor`, `apply_displace`, `apply_wield`);
`core.mthrowu.decide_wield` is the pure half of `mon_wield_item`;
`_mdamagem_events` is GONE (phase 0).  The six core call sites
(monmove ×4, dogmove ×5) drive `run_effects`; `tests/test_mhitm.py`
calls go through `_attack` / `_displace`.  **Phase 4 (the ranged arms:
`breamm` / `spitmm` in mthrowu, and `mhitu.mattacku`'s call into them)
is the OPEN wave** — `tests/test_mhitm_purity.py`'s `REMAINDER` ledger
names those two calls (the AST gate: no Monster-field write, no choke
point call, no module-level mutable global).  Commits: the wave is the
commit on top of `1c05646` (the plan).  Suite **2565 -> 2586 green**;
mypy 169 files, flake8, black clean.
**C facts pinned: the DEF_DIED early exit (577-578) and C 379-381's
"the target no longer there" skip are both live and redundant (a single
mutation of either is MASKED — pinned as such); a generator RETURN
must flush its pending batch first (the mdisplacem final flush's
mutation turned exactly the 3 displacement-line pins red); the
non-lethal mon-vs-mon hit now exposes its applied `DamageEvent` (the
plan §4.4's one sanctioned stream change).**

**Previous round (the Monster split): PLAN-MONSTER-SPLIT.md LANDED
— Phase 0 (the shape ledger `tests/test_monster_shape.py`), Phase 1
(`Edog` behind `Monster.edog` + `core.dogmove.edog(mon)` /
`has_edog(mon)` + the `MM_EDOG` alloc + the `make_monster` keyword
routing), Phase 2 (`You` behind `Monster.you` + `core.types.you(mon)` +
the `_make_hero` / `make_hero` allocation + the `make_hero` keyword
routing + the mechanical rename of all 23 hero fields) and Phase 4
(the frozen You list, the "a plain monster carries no hero field"
check and the tokenizer scan that no source/test file reads a hero
field except through `you(...)`).  Phase 3 (the status block) is
deferred by its own "only if it grows past ~15 fields" rule (it has
10).  Commits: `b5901dc` (Phase 0 + 1 — recovered from a dead round's
uncommitted tree: types/makemon/tame/the shape test were there, the
rename was not), `1713175` (Phase 2 + 4).  Suite **2558 -> 2561 ->
2565 green**; mypy 167 files, flake8, black clean.
**C facts pinned: C's `struct edog` is `mextra.h` 172-184 and C's
`EDOG(m)` / `has_edog(m)` are its macros (the port's `edog(mon)` /
`has_edog(mon)`); C's `u.twoweap` is the HERO's global even inside
`setworn` (which serves monsters too), so `worn.setworn` clears it
only when `mon.you` exists; C's `is_fainted()` reads `u.fainted`
only (a monster never faints); `current_ability`'s `getattr` needed
the `you(mon)` receiver after the split (`getattr(mon, "ustr")` was
the one dynamic read the tokenizer codemod could not see).**

**Previous round (the dog_eat wave): Wave 82 landed —
HANDOFF §5's first writable candidate after the pet-ranged wave: the
REMAINING named skip of the dog wave, the FULL `dog_eat` (dogmove.c
216-347).  `core/dogmove.py`'s `_m_consume_pet_food` stand-in is
REPLACED by `dog_eat`: the hungrytime floor (230-231), the nutrit
(232), the clock / confusion / penalty bookkeeping (240-246), the
FLEETIME halving (247-248 — LIVE, C's own arm), the `mtame++` below 20
(249-250, the Wave-78 truthy guard kept), the newsym pair (251-254 —
the display no-op), the food-stack split (262-263 — a FOOD_CLASS stack
is eaten ONE at a time, `splitobj(obj, 1)`), the pool arm (266-268 —
no message on water, C's own TODO), the cansee message ladder
(274-297 — the tunnels "digs in" variant, C's own shape "The \<name\>
eats \<item\>.", the pool-suppressed square reads `is_pool` of the
pet's CURRENT square), the rust-monster oerodeproof spit-out arm
(302-313 — the item SURVIVES, C's consume is in the ELSE; the
`mstun = 1` write a named skip), the DOGFOOD reward arm (315-333 —
`apport += 200 // (dropdist + moves - droptime)` on a dogfood-ranked
item WITH an invlet, the `<= 0 -> 1` clamp) and the Wave-70
`_m_consume_obj` (343).  Named skips (each with its C span): the
`devour` halving (234-239 — the only TRUE caller is the unported
thrown-food path, dog.c 1269), the shop-billing halves (264-265,
298-301, 334-342), the killer-bee royal-jelly arm (255-259 — needs
`grow_up`) and the `objnambuf` / `xname` pre-call (299).  C's message
ladder's SECOND arm (293-295, "It eats ...") is UNREACHABLE in the
port (the standing vision divergence: `sawpet` / `seeobj` fold into
one `can_see` of the pet's square).  `Monster.dropdist` (default
10000) / `Monster.droptime` (default 0) landed in `core/types.py` —
C's edog drop memory; the dataclass defaults ARE initedog's seeds
(dog.c 58-59); the `dog_invent` drop arm now WRITES them (C 425-426 —
the old "only reader is the dead leash arm" note was STALE: dog_eat's
reward arm is the live reader).  `core/tame.py`'s initedog half seeds
`meating = 0` (C 57) + the drop memory (C 58-59).  The `dog_move`
tail's `wasseen` pre-read (C 1297) died with the stand-in.  Suite
**2537 → 2554 green — the whole-suite run; mypy 165 files + flake8 +
black clean; the mutation checks on the reward-arm gate (`if False
and ...`: exactly the apport pin red), on the spit-out gate (`and
False`: exactly the spit pin red — the fall-through to the consume arm
trips the empty-SeqRng tripwire), on the pool arm (`if False and ...`:
exactly the pool pin red) and on the drop-memory write (`if False:`:
exactly the drop-memory pin red), each restored, re-verified**.  17
new tests in `tests/test_dogeat.py` + the re-grounded eat pins in
test_dogmove / test_doghunger / test_apport.
**C facts pinned: C 317's `dogfood(...) == DOGFOOD && obj->invlet`
runs the lottery BEFORE the invlet test — the reward arm spends its
`obj_resists(0, 95)` die on EVERY eaten item (the eat path now costs
an EXTRA lottery: dog_invent's eat arm = TWO dice, dog_move's
walk-onto tail = THREE), the invlet only gates the bonus; C's
spit-out arm (302-313) does NOT consume the item (the consume is in
the ELSE — a rustproof meal leaves the item on the floor with its
rustproofing gone); C's food-stack split (262-263) eats ONE unit of a
FOOD_CLASS stack; C 247-248's fleetime halving is live; C's initedog
seeds `droptime = 0` / `dropdist = 10000` (dog.c 58-59).**

**Previous round (the pet-ranged wave): Wave 81 landed —
HANDOFF §5's first writable candidate after the per-monster-memory
wave: the pet-ranged wave, the REMAINING named skip of the Wave-73
dog arm (`best_target` / `pet_ranged_attk`).  `core/dogmove.py` gained
the five C functions (dogmove.c 651-969): `find_targ` (651-693 — the
outward walk along (dx, dy) with the `m_can_see` sight gate and the
hero / monster returns), `find_friends` (695-737 — the behind-the-target
walk), `score_targ` (739-837 — the live subset: the confused
`!rn2(3)` safe-breathing gate 750, the alignment / faith heads
755-766, the quest-friend / coaligned-peaceful / adjacent / tame-hero /
find_friends -3000 / -5000 aversions, the hostile +10, the passive
-1000, the 801-804 "wasting breath on lichens" -25, the 823-824
vastly-stronger -20/lev, the 828 beefiest `m_lev * 2 + mhp / 3`, the
832 `rnd(5)` fuzz, the confused -1000 tail), `best_target` (839-887 —
the 3x3 direction sweep with the blind-pet early return and the
883-884 negative-score filter) and `pet_ranged_attk` (889-969 — the
hunger head, the `!rn2(5)` hungry breath-skip, the hero arm through
`mattacku` + `process_events` with C's "treat as initiated"
M_ATTK_HIT, the monster arm through `mattackm` with the AGR_DIED exit
and the `rn2(4)` return-attack coin behind the cansee / haseyes gate,
the MMOVE_DONE tail).  The `dog_move` tail (C 1275-1276) now calls it
BEFORE the move: any result other than MMOVE_NOTHING ends the turn.
The named skips (each with its C span, in the module docstring): the
`isminion` / `ispriest` alignment heads keep `Monster.epri.shralign`
for the priest half and are FALSE for a minion (no emin),
`is_vampshifter` / `Is_qstart` / `max_passive_dmg` / `mon_reflects`
are dead, `domonnoise` (967) is a named skip (the forced caller —
cmd.c 947's steed — is dead).  Suite **2515 → 2537 green — the
whole-suite run; mypy 164 files + flake8 + black clean; the mutation
checks on the `dog_move` tail gate (`if False and
ranged_status != MMOVE_NOTHING`: exactly the tail pin red), on the
`pet_ranged_attk` attack gate (exactly the 3 attack pins red) and on
the `best_target` negative filter (exactly the 3 filter pins red),
each restored, re-verified**.  22 new tests in
`tests/test_petranged.py`.
**C facts pinned: C's `score_targ` reads the INSTANCE levels
(`mtmp->m_lev` / `mtarg->m_lev`, NOT the row's mlevel — the standing
rule); the 801-804 "wasting breath on lichens" arm scores a low-level
target -25 against a strong pet, which drives the score negative and
`best_target` FILTERS it (a m_lev-6 naga never breathes at a m_lev-0
goblin on the normal path — the fixture must carry a real target level);
C's `dog_move` selection loop spends SEVEN `rn2(12)` wander dice on the
j > 0 squares before the tail's `pet_ranged_attk` (the diagnostic-
counted shape — a `mmove`-level fixture's SeqRng must carry all of
them); C's 964-965 MMOVE_DONE tail fires on any non-M_ATTK_MISS
result, and the hero arm's M_ATTK_HIT is C's deliberate "not entirely
fair" initiated-attack fiction (915-920).**

**Previous round (the pet memory): Wave 80 landed — HANDOFF §5's
first writable candidate after the apport wave: the per-monster-memory
wave, the REMAINING named skips of the Wave-73 dog arm.  The
`whistletime` whappr arm is LIVE: `dog_move`'s head computes it (C
1040 — `world.turn - whistletime < 5`), `dog_goal` gained C's
`whappr` parameter and its follow arm now carries C's full
short-circuit disjunction (576-580 — IS_ROOM / whappr /
`dog_has_minvent && rn2(apport)` / `rn2(4)`; a whappr pet approaches
through a room spending NO die, the apport die only for a CARRYING
pet — the port's `dog_has_minvent` is the Wave-79 `droppables`), and
the selection loop's `j > 0` wander dice are guarded by `!whappr`
(1258 — a freshly-whistled pet never steps away on a lottery win and
spends no die on the arm).  The `ogoal` memory is LIVE: `Monster.ogoal`
(`Optional[Pos]` — C's (-1, -1) error-forcer is the port's None) and
the `dog_goal` tail (612-646) reuses the remembered square ONCE when
the goal IS the hero's square and the hero is OUT of the dog's sight
(`could_see` on the dog's own tile, C's `couldsee`) and clears it on
use (628) or whenever the goal is not the hero's square (644-646); C's
`gettrack` head (616-621) and the `do_clear_area` FARAWAY walk
(630-641 — the memory WRITER) are named skips (the port's vision
`do_clear_area` caps its radius at MAX_RADIUS where C asks for 9, and
a sight-based walk would invent signal), so the memory is never
WRITTEN in the port — the reuse / clear arms are live for any memory
set elsewhere.  The LIVE writer of `whistletime` landed with
`core/monmove.py`'s `wake_nearto_core` (mon.c 4383-4408 — the
squared-distance wake with the `distance == 0` wakes-everyone arm, the
wake StatusEvent through `process_events`, the STRAT_WAITMASK
meditation clear with C's G_UNIQ guard, and the PETCALL arm 4397-4404:
`whistletime = world.turn` for every non-minion `mtame` monster in
range; C's `svc.context.mon_moving` guard is dead in the port, the
caller's `petcall` flag IS the C-faithful reading — the whistle
caller itself (apply.c 491/505) is unported).  `tamedog`'s initedog
half seeds both fields (dog.c 61 / 63-64).  `core/makemon.py`'s
STRAT_* constants CORRECTED to C's monst.h 179-186 values (the old
0x1/0x2/0x4 were mis-attributed to hack.h; no STRAT reader exists,
the change is unobservable).  Named skips (each with its C span):
the `mfrozen` carve-out (mon.c 4391-4392), `wake_msg`'s display line,
`mon_track_clear` (4403), `disturb_buried_zombies` (4407), the APPORT
goal arm's `in_masters_sight` disjunct (552-561 — the port's food
rows rank nothing APPORT yet).  Suite **2505 → 2515 green — the
whole-suite run; mypy 163 files + flake8 + black clean; the mutation
checks on the petcall stamp gate (`if False and petcall and
other.mtame`: exactly the stamp pin red), on the `dog_move` whappr
head (`whappr = False`: NOTHING red — the DOCUMENTED MASKED gate: no
walk fixture can tell a stale-whistletime dog from a non-whappr one
without an IS_ROOM-false hero tile + a carry + a die budget — the
`dog_goal`-level whappr pins in test_petmemory carry the gate) and on
the `!whappr` selection guard (dropped: exactly the draw-count pin
red — under the `pet` keyword, NOT the `dog` one: the standing
keyword lesson, re-confirmed), each restored, re-verified**.  10 new
tests in `tests/test_petmemory.py` + ONE re-grounded walk pin in
tests/test_dogmove.py (the C quirk below forced it).
**C facts pinned: C's fresh-pet init (`whistletime = 0`, dog.c 61)
makes whappr TRUE for the first 5 turns OF THE GAME — a C fixture pet
is whappr by default, the port's walk fixtures must set an ANCIENT
whistletime (the hungrytime-0 fixture lesson's mirror); the whappr
arm SHORT-CIRCUITS both readers (no rn2(4) die, no wander die at all);
the ogoal memory is reused ONCE then cleared (628), a remembered
square equal to the dog's OWN square is not a goal (625); C's STRAT
values live in monst.h 179-186, NOT hack.h; the petcall stamp fires
only on a petcall wake (4397) and only for a NON-minion pet (4400).**

**Previous round (the apport): Wave 79 landed — HANDOFF §5's
first writable candidate after the pet-hunger arm (the `u.uswallow`
head stays deferred per §5's own note): the apport wave.  The
apport half of `core/dogmove.py`'s named skips is now LIVE:
`droppables` (dogmove.c 28-136 — the pack pick with the dummy-
sentinel keep rule (an animal / mindless pet's pack pick / horn / key
is the KEPT one, never droppable — the keep arm fires against the
dummy) and the owornmask / wielded-weapon filters), `mdrop_obj`
(steal.c 814-846 — freeinv → flooreffects → place_object →
stackobj) and the full `dog_invent` (402-480 — the helpless head,
the drop arm (`!rn2(udist+1) || !rn2(apport)` + the
`rn2(10) < apport` coin + the debt), the fetch arm (the nofetch
BALL/CHAIN/ROCK classes, the dogfood eat arm, the
`rn2(20) < apport + 3` lottery, `rn2(udist) || !rn2(apport)`, the
split, the cansee line, addinv, the AT_WEAP re-wield)).  The
`dog_move` head now calls it: j == 2 → MMOVE_DIED, j == 1 → the
PLAIN MMOVE_MOVED (`goto newdogpos` with nix/niy unchanged, 1358 —
the Wave-73 MMOVE_DONE reading RE-GROUNDED, with the two eat pins in
test_dogmove / test_doghunger re-grounded); the old
`_dog_eat_on_square` stub removed.  `Monster.apport` landed in
`core/types.py` and `tamedog`'s initedog half seeds it with
`ACURR(A_CHA)` (dog.c 60).  Named skips (each with its C span):
the SCR_MAIL / mines / sokoban fetch disjuncts (431-436),
`check_gear_next_turn` (473), the dropdist / droptime debt (425-426).
Suite **2486 → 2505 green — the whole-suite run; mypy 162 files +
flake8 + black clean; the mutation checks on the `dog_move` head's
`j == 1` translation (`if False and ...`: exactly the three eat-path
pins red) and on the fetch lottery gate (`if False and ...`:
exactly the fetch pin red), each restored, re-verified**.  19 new
tests in `tests/test_apport.py` (the round RECOVERED the previous
dead round's uncommitted wave: its red fetch test re-fixed, the
diagnostic stray retired, then the full verification).
**C facts pinned: the fetch arm's `rn2(udist) || !rn2(apport)`
SPENDS BOTH dice when the first is 0 (0 is false in C too — C's
`||` runs the second disjunct) — four dice with the lottery; the
drop arm's `!rn2(udist+1)` short-circuits on the first die being 0
(the `!` flips it); j == 1 → plain MMOVE_MOVED, C's postmov gates its
tail on MMOVE_MOVED (monmove.c 1472); initedog seeds
`apport = ACURR(A_CHA)`, its `<=0 → 1` clamp is the FALSE arm (never
called by the port).**

**Previous round (the pet hunger): Wave 78 landed — HANDOFF §5's
first WRITABLE candidate after the unlock arm (the `u.uswallow` head
at monmove.c 1853-1854 stays deferred to the swallow wave — the port
has NO swallow state; porting just the gate would be dead code):
the pet-hunger wave, the first named follow-up of the Wave-73 dog
arm.  `core/types.py` gained the live edog half —
`Monster.hungrytime` + `Monster.mhpmax_penalty` (C's edog extra's
hunger fields; the apport / whistletime / ogoal / drop fields stay
unported).  `core/dogmove.py` gained `dog_hunger` (dogmove.c
364-396 — the `moves > hungrytime + DOG_WEAK` head, the
non-carnivore / non-herbivore clock reset, the `mhpmax / 3` halving
with the penalty debt + `mconf = 1` + the hp clamp, the seen
"confused from hunger." / couldsee `beg()` (NAMED SKIP — no beg
port) / worried ladder, `stop_occupation` (events collected and
DROPPED — C's "You stop eating." prints once through the
framework) and the `moves > hungrytime + DOG_STARVE || dead`
starvation arm), `dog_starve` (349-360 — the cansee "<name> starves."
line or the hallucinated / plain "You feel (bummed|sad) for a
moment." arm, then C's `mondied` as the port's forced-kill shape —
the `_explmm` / `monstone` idiom) + `dog_nutrition` (155-214 — the
FOOD arms with the CORPSE species row and the msize multiplier table,
the COIN arm, the generic arm; the `oeaten` eaten_stat halving a
named skip) and the `dog_move` head (1013-1014 — a starving pet
reports MMOVE_DIED through the alive re-read, the walk never runs).
`_m_consume_pet_food` carries C's `dog_eat` bookkeeping (230-250:
the hungrytime floor, `+= nutrit`, `mconf = 0`, the penalty
restoration, the `mtame++` below 20; the fleetime halving and the
shop-billing tail named skips).  `core/tame.py`'s `tamedog` tame arm
now raises the clock (`initedog`'s live half, dog.c 44-77:
`hungrytime = max(hungrytime, turn + 1000)`; C's minimumtame floor
10 / 5 stays a named skip — the Wave-68 `mtame = 1` pin holds).
Suite **2472 → 2486 green — the whole-suite run; mypy 161 files +
flake8 + black clean; the mutation checks on the `dog_move` head
(`if False and ...`: exactly the two head pins red) and on the
`dog_hunger` DOG_WEAK gate (`if False and ...`: exactly the noop pin
+ the Wave-73 walk pin red — a hungrytime-0 fixture starves every
pet walk), each restored, re-verified**.  14 new tests in
`tests/test_doghunger.py`.
**C facts pinned: the DOG_WEAK halving is the RAW `mhpmax / 3` (no
msize term — the msize table belongs to dog_nutrition alone); the
starvation arm's gate is `moves > hungrytime + DOG_STARVE ||
DEADMONSTER` (an already-dead pet past the penalty starves on the
next hungry turn); C's `mondied` is the forced kill; the initedog
clock is a MAX (an earlier taming's higher clock survives); NO
ported monster row carries neither CARNIVORE nor HERBIVORE (the
omnivore rows carry M1_OMNIVORE = both) — the non-carnivore reset
arm is fixture-reachable only by clearing the row's flags.**

**Previous round (the unlock arm): Wave 77 landed — HANDOFF
§5's first named candidate after the tengu arm: the monster-key
unlock machinery.  `core/monmove.py` gained `monhaskey` (monmove.c
94-103 — the locking/unlocking-tool test: the skeleton key and the
lock pick count either way, the credit card ONLY for_unlocking; the
pack scan is C's `m_carrying` through the local mthrowu import, the
standing cycle idiom; DRAW-FREE) and the `can_unlock` disjunction of
C 1768-1769 / mon.c 2073-2074 inside `mon_allowflags` — `(can_open
and monhaskey(mon, TRUE)) or is_rider(ptr)` -> UNLOCKDOOR (the
iswiz disjunct is DEAD: the port's Monster has no iswiz field; the
is_rider disjunct is LIVE for a real Rider — no pack needed).  The
`mfndpos` locked-door gate (C mon.c 2236-2243) now reads the live
flag (a keyless monster is still refused the locked square; the
key-holder is offered it), and `_postmov_door`'s postmov door arm
gained C's UNLOCK arm (monmove.c 1554-1575): a locked door the
monster can unlock is UNLOCKED AND OPENED (D_ISOPEN; a TRAPPED door
is removed, D_NODOOR — C's mb_trapped explosion after it is a named
skip: no monster explosion / mstun / monster wake_nearto) with
C's message ladder ("The <name> unlocks and opens a door." /
"You see a door unlock and open."); the arm sits BEFORE the
open (1576) and smash-down (1593) arms in C's order, so a key-holder
NEVER spends the doorbuster `rn2(2)` die.  Named skips (each with
its C span): the MKoT disarm head (1538-1547, `has_magic_key` —
artifact.c 2790, no artifacts), the `mb_trapped` sub-arms of all
three door arms (1560-1562 / 1578-1580 / 1602-1604), the
iswiz disjunct.  Suite **2464 → 2472 green — the whole-suite run;
mypy 160 files + flake8 + black clean; the mutation checks on the
`mon_allowflags` UNLOCKDOOR gate (`if False and (...)`: 3 pins red —
the allowflags pin, the unlock walk and the rider walk both fail at
the mfndpos refusal, MMOVE_NOMOVES) and on the `_postmov_door` arm
gate (`if False and ...`: the two walk pins red through the
empty-SeqRng tripwire — the fall-through to the smash arm spends the
`rn2(2)` die), each restored, re-verified**.  8 new tests in
`tests/test_monmove.py`.
**C facts pinned: C's `monhaskey` is DRAW-FREE (a pack walk); C's
UNLOCK arm has NO lottery — the `rn2(2)` die belongs to the
doorbuster arm alone and a key-holder never spends it; C's
`can_unlock` disjunction credits a Rider WITHOUT any pack.**

**Previous round (the tengu teleport arm): Wave 76 landed —
HANDOFF §5's first named candidate after the shk/gd/pri arm: the LAST
of the C special-move arms of `mmove` (the MAIL_DAEMON arm is dead —
MAIL_STRUCTURES off).  The new `core/teleport.py` carries the
monster-relocation half of teleport.c: `rloc_pos_ok` (1575-1633 — the
goodpos-with-GP_CHECKSCARY test; the shk / priest room arms and
`tele_jump_ok` dead), `rloc_to` (1645-1768 — the move + C's message
shape: "vanishes!", "appears!" with the " next to you" / " close by"
suffixes, the combined "vanishes and reappears" line with the closer /
farther suffixes, the blind "arrives" arm), `rloc` (1799-1895 — the
50-draw random phase, then the full-level fallback: the port's
deterministic floor scan, the documented reduction of C's candy
shuffle) and `mnexto` (mon.c 3963-3991 — enexto around the hero +
rloc_to; `deal_with_overcrowding` reduces to doing NOTHING — no
limbo).  `core/monmove.py`'s `mmove` gained the arm at the recorded
skip site (1843-1851): the `PM_TENGU` test SHORT-CIRCUITS first (a
non-tengu spends NO draw), then the `rn2(5)` lottery, then `mcan`; on
the win a weak / peaceful / half-the-time tengu runs `rloc` and a
strong angry one `mnexto` (the `rn2(2)` destination die is spent ONLY
on the strong-angry tengu — C 1845's short-circuit order); the turn
ends through the port's postmov shape (check_traps, the door arm, the
pickup tail — the xm==1 arm's shape).  Named skips (each with its C
span, in core/teleport.py's docstring): the steed / iswiz /
wizard-mode heads, the worm arms, the u.ustuck arms, the tracking /
region / concealment bookkeeping, the resident-shk angry tail, the
shop-bill tail, the occupation stop, the trapped-monster mintrap tail
(the port's `stuck` counter is not C's `mtrapped`), `tele_restrict`
(no noteleport_level).  Suite **2449 → 2464 green — the whole-suite
run; mypy 160 files + flake8 + black clean; the mutation check on the
arm gate (the whole gate neutered: exactly the 6 teleport pins red,
the goblin short-circuit pin green) and on the `mcan` gate (neutered:
NOTHING red — a cancelled tengu falls through to the SAME generic
walk, so no pin can tell; documented masked gate), restored,
re-verified**.  15 new tests in `tests/test_tengutele.py`.
**C facts pinned: C's `rloc` random phase CAN land on the monster's
own square (goodpos accepts it; rloc_to's 1658 same-square test makes
the move a silent no-op); the 1845 destination die is the
strong-angry-tengu's alone; C's `mcan` test runs AFTER the `rn2(5)`
draw.**

**Previous round (the shk / gd / pri special-move arm): Wave 75
landed — HANDOFF §5's first named candidate after the covetous arm:
`core/monmove.py`'s `mmove` gained the shk/gd/pri dispatch (monmove.c
1808-1829) at the recorded site — a shopkeeper or a priest runs its
own move code and C's return translates: -2 → MMOVE_DIED, -1 →
MMOVE_NOTHING with a BREAK (the keeper followed the hero outside its
shop — the generic walk takes over), 0 / 1 → postmov with MMOVE_NOTHING
/ MMOVE_MOVED (C's postmov mintrap 1509 runs ONLY for the MOVED case —
C 1472's gate; the port's postmov shape for it: check_traps, the door
arm, the pickup tail).  The gd (vault guard) disjunct is DEAD: the
port's `Monster` has no `isgd` field and there are no vaults.
`core/priest.py` gained `move_special` (priest.c 41-139 — the shared
shk / priest walk: the goal-already-here gate, the confused
`!rn2(++chcnt)` per-candidate die, the IS_ROOM / in-his-shop candidate
filter, the nearer selection, the ALLOW_M attack arm through
`m_move_aggress`, the MON_AT / u_at no-move arms) and `pri_move`
(priest.c 176-216 — the `!histemple_at` -1 deferral, the TWO altar-mill
`rn1(3, -1)` draws (BOTH axes), the monnear attack head through
`mattacku` + `process_events` INSIDE the arm, the in-temple-and-sees-hero
chase arm).  `core/shk.py` gained `shk_move` (shk.c 4901-5015 — the
udist < 3 attack head, the following / holetime target arm, the -1
deferral (`udist > 4 && following && !billct`), the ANGRY-sees-hero
arm, the GDIST < 3 rest rule with the `!onlineu` test, then
`move_special`); the Wave-4d greedy `shk_target` stand-in is superseded
(kept as the documented target reduction) and `core/step.py`'s isshk
branch now runs `mmove` (the C-faithful arm), with a new ispriest
branch beside it.  Named skips (each with its C span): the chase lines
of shk_move (4925-4954, INCLUDING their rn2(9) rile roll — no die
spent), the door-stance logic (4985-4996: uondoor / badinv / satdoor —
the keeper's `avoid` stays FALSE), `shk_fixes_damage`,
`after_shk_move`, the ALLOW_ROCK boulder arm, the ispriest lined-up
re-approach arm (95-101 — the port's `onlineu` stand-in would loop
it), the isshk `check_special_room` re-entry (125-126), the dead `ib`
block.  Suite **2433 → 2449 green — the whole-suite run; mypy 158
files + flake8 + black clean; the mutation checks on the arm gate
(`if False and (mon.isshk or mon.ispriest)` turned exactly the two
mmove-arm pins red) and on the -1 translation (the early return turned
exactly the deferral pin red), each restored, re-verified**.  16 new
tests in `tests/test_shkpri.py`.
**C facts pinned: C's `pri_move` spends TWO `rn1(3, -1)` draws per
turn (194-195, BOTH axes) and the `!histemple_at` deferral runs BEFORE
them; C's `strchr(u.urooms, temple)` (204) tests the HERO's room, not
the priest's; C's move_special selection is a THREE-way disjunction
where the ALLOW_M arm applies EVEN on the confused (!appr) path (85-87's
short-circuit order); mattacku's AT_WEAP slots take the MELEE hit test
only at range2 false — a 2-square-away hero routes the attacks to
thrwmu (kitless: no draws, no damage).**

**Previous round (the covetous attack arm): Wave 74 landed — the
covetous special-move arm (HANDOFF §5's first named candidate after
the pet arm): `core/monmove.py`'s `mmove` gained the covetous head
(monmove.c 1780-1805) — after the pet arm, `_covetous_intruder(world,
mon)` finds a monster on the covetous monster's goal square within
`dist2 <= 2` (C's 5.0 fix — the old `< 2` disallowed the diagonal
adjacency) and runs `mattackm`; the aggressor's death reports
MMOVE_DIED (C 1798-1799), otherwise MMOVE_MOVED through the postmov
shape (the door arm + the pickup tail; C's postmov mintrap 1509
deliberately does NOT run — the monster never moved, the walk-onto
trigger).  The new `_covetous_intruder` (1783-1793) carries the
`is_covetous` gate, the goal read (`mon.mgoal`, falling back to the
hero's square — the standing mux/muy stand-in), the `monster_at` +
`is_hero` + `is not mon` filters and the `dist2 <= 2` gate; C's
`gb.bhitpos` / `gn.notonhead` writes are dead (the long-worm tail
case).  `Monster.mgoal` landed in `core/types.py` (C's `mtmp->mgoal`,
the per-monster goal memory the leprechaun's gold search writes — NO
writer yet; the gold-search memory is a later wave).  The remaining
named special-move arms: shk/gd/pri (1808-1829 — the shopkeeper keeps
its own core.shk target walk), MAIL_DAEMON (dead) and tengu (1843).
Suite **2426 → 2433 green — the whole-suite run; mypy 157 files +
flake8 + black clean; the mutation check on the covetous gate
(`if False and is_covetous(...)`) turned exactly 5 pins red (the two
head gates, the attack arm, the death exit, the postmov tail),
restored, re-verified**.  8 new tests in `tests/test_covetous.py`.
**C facts pinned: C's covetous arm reads `mtmp->mgoal` (the gold a
leprechaun covets, never the hero's square); the port's only
M3_COVETOUS row is the Wizard of Yendor and it carries NO M2_GREEDY
(monst_data 9458-9466) — `likes_gold` / `likes_objs` are false and
`searches_for_item` wants NOTHING on the floor (the postmov pin is
the CLOSED door on the wizard's square, draw-free — C 1598's `rn2(2)`
is LOCKED-only); C's postmov mintrap (1509) does not run in an attack
arm.**

**Previous round (the dog_move pet arm): Wave 73 landed — the
pet special-move arm (HANDOFF §5's first named candidate after the
mintrap head): `core/monmove.py`'s `mmove` gained the pet arm
(monmove.c 1774-1777) — a `mtame` monster runs the new
`core.dogmove.dog_move` (dogmove.c 979-1360) instead of the generic
selection loop, and the result goes through C's `postmov` shape (the
walk arms carry the postmov mintrap / door / pickup tail themselves).
The new module carries `dog_move` (the udist head, the `dog_invent`
eat head, the `dog_goal` call, the `mfndpos` scan with the pet's
ALLOW_M / ALLOW_TRAPS flags, the `uncursedcnt` pre-count, the
selection loop with C's balk weight (1121), the floating-eye / cube /
petrifying skips (1132-1143), the ALLOW_M attack arm through
`mattackm` with the port's return-attack accumulator gate, the
ALLOW_MDISP displacement arm, the seen-trap avoid arm with C's
`rn2(40)` coin (1208), the dogfood eat-and-move arm (1216-1236), the
cursed-item avoid arm (1239-1241), the C 1256-1266 selection
disjunction, and the newdogpos tail — the ALLOW_U attack, the move +
the deferred eat + the postmov tail), `dog_goal` (485-649 — the food
scan over the SQSRCHRADIUS window with C's gtyp ranking, the
follow-player arm with the IS_ROOM / rn2(4) gate, the stairs /
dog-food-in-pack closers, the `mconf -> appr = 0` tail) and `dogfood`
(dog.c 999-1059 — the live subset: the `obj_resists(0, 95)` lottery,
the Rider / flesh-petrifies corpse arms, the carnivore / herbivore
gate, the corpse / carrot / pancake rows).  **The port shape is the
documented model:** C's `edog` structure has no port state —
`dog_hunger`'s starvation, `dog_invent`'s apport lottery, the
`whistletime` whappr arm and the `ogoal` memory are named skips (each
with its span); C's `mtrack` backtracking, leash and steed arms are
dead; `dog_eat` is the port's `_m_consume_obj` stand-in; `best_target`
/ `pet_ranged_attk` are named skips (no pet kit).  Suite **2414 →
2426 green — the whole-suite run; mypy 156 files + flake8 + black
clean; the mutation check on the pet arm gate (`if False and
mon.mtame`) turned exactly the three pet pins red, restored,
re-verified**.  12 new tests in `tests/test_dogmove.py`.
**C facts pinned: C's `dogfood_types` enum (mextra.h 161-170) ranks
UNDEF at 6 — a non-food item is WORSE than TABU, so dog_goal's
`otyp > gg.gtyp || otyp == UNDEF` skip rejects it; C's `IS_ROOM(typ)`
is the TERRAIN test `(typ) >= ROOM` (rm.h 126), not the `roomno`
field; the port's `M1.OMNIVORE` IS `CARNIVORE | HERBIVORE` (monst_defs
475) — an omnivore passes C's 1035 gate; a pet's `mon_allowflags`
carries ALLOW_TRAPS (C 2086), so the seen-trap coin in dogmove's loop
is the ONLY trap gate a pet meets.**

**Previous round (the trapped-monster mintrap head):
Wave 72 landed — the monster mintrap head (HANDOFF §5's first named
candidate after the `lined_up` skip): `core/traps.py`'s `check_traps`
trigger body refactored into `_trigger_trap` (the shared half of C's
mintrap tail — the flag write, the TrapTriggeredEvent, the C 3819-3820
knowledge writers and the registry effect) + the new `mintrap`
(trap.c 3736-3843, the monster head): the `t_at` head with the
already-triggered / disarmed skips, the metallivorous arm's
spiked-pit half (C 3784-3790 — the spikes are MUNCHED, the trap
DOWNGRADES to a PIT, `meating = 5`, the munch line) and the trigger
through `_trigger_trap`.  `mmove`'s head (monmove.c 1735-1744) is
LIVE: a STUCK monster (the port's `mtrapped` stand-in) runs `mintrap`
before the walk — a death reports MMOVE_DIED (C 1738-1740) and a
still-caught monster returns MMOVE_NOTHING (C 1742-1743's
Trap_Caught_Mon arm; the port reads the outcome off the stuck counter
the effect set).  **The postmov mintrap (C 1509) moved INSIDE
`mmove`'s move arm** (the port's walk-onto trigger IS `check_traps`;
C's order: trap at 1509, door arm at 1519+) — step.py's duplicate
call for MMOVE_MOVED is gone (the event order is unchanged: trap →
door → pickup).  **The port shape is the documented model:** C's
`mtrapped` is a persistent flag with the `rn2(40)` / `m_easy_escape_pit`
escape lottery (3754-3775); the port's `Monster.stuck` is a COUNTER,
so the head's gate IS the counter and the escape is the counter
itself (no escape draw).  C's head has NO trigger roll (the trap
already holds the monster); the port keeps its 30% stand-in — a MISS
leaves the un-triggered trap alone and the walk follows (C 1989's
itsstuck gate then holds a still-stuck monster).  Named skips (each
with its C span, in `mintrap`'s docstring): the escape lottery,
`m_easy_escape_pit` (3727-3733 — PM_PIT_FIEND or msize >= MZ_HUGE;
its readers are ALL in the dead lottery), the `seetrap` display arm
(3745-3752), the steed / Sokoban / forcetrap / check_in_air arms,
the madeby_u setmangry tail and the maybe_unhide tail.  **C's
BEAR_TRAP eat-arm (3777-3783) is DEAD for the port** — the TrapType
enum has no BEAR_TRAP (the standing unrepresented-row rule).  Suite
**2410 → 2414 green — the whole-suite run; mypy 154 files + flake8 +
black clean; the mutation check on the head gate (`if False and
is_stuck(mon)`) turned exactly the two head pins red, restored,
re-verified**.  4 new tests in `tests/test_monmove.py`.
**C facts pinned: C's head has NO trigger roll; the rust monster's
spiked-pit munch sets `meating = 5` WITHOUT a trigger roll (3784-3790
runs before the lottery); the port's `stuck` counter ticks ONLY in the
step's mon_regen arm — `mmove` never decrements it.**

**Previous round (the `lined_up` combat skip):
Wave 71 landed — the search hook's in_line gate (monmove.c
1894-1906, HANDOFF §5's first named candidate after the meat system):
`monster_search_hook` gained C's combat skip — after the
`(!mpeaceful || !rn2(10))` draw, an APPROACHING monster (`appr == 1`)
that is LINED UP on the hero within throwing range SKIPS the search
(the hook returns None; C's `getitems` stays FALSE — "Monsters in
combat won't pick stuff up").  The new `_in_line` reads C
1894-1897: `m_lined_up(mon)` (the mthrowu gate — `linedup` /
`m_lined_up` had lived in core/mthrowu.py since the throw waves; the
local import breaks the mthrowu ↔ monmove cycle at the call site)
AND the range term `distmin(mon, hero) <= (throws_rocks ? 20 :
ACURRSTR / 2 + 1)`.  **C quirk kept verbatim: C's throws_rocks arm
reads `gy.youmonst.data` — the HERO's row, not the monster's** (the
port's `hero.mdata`; the plain arm reads the hero's flat `ustr`, the
standing ACURRSTR rule, the default 12 → limit 7).  The gate is
DRAW-FREE (C's `linedup` hero arm runs `clear_path`, no die; the
boulder arms are mthrowu's own named skips), so no draw stream moved
— the whole suite stayed green across the gate.  Named skips
unchanged: the Upolyd-concealment arm of `m_lined_up` (1385-1388 —
no polymorph disguise) and the boulder-ignoring arms (1381-1392).
Suite **2407 → 2410 green — the whole-suite run; mypy 154 files +
flake8 + black clean; the mutation check on the `appr == 1` gate
(dropped to `if _in_line(...)`) turned exactly the skip test's
fleeing counter-pin red, restored, re-verified**.  3 new tests in
`tests/test_monmove.py`.
**C facts pinned: C's in_line range term reads the HERO's
throws_rocks (monmove.c 1896 — the rock-throwing hero's longer
throwing range is the arm's intent); C's `appr != 1 || !in_line` gate
lets a FLEEING or confused monster search even while lined up; the
default test map is 12 wide — a distmin-10 fixture needs
`make_map(width=16)`.**

**Previous round (the meat system):
Wave 70 landed — the meat system (HANDOFF §5's first named candidate:
postmov's meatmetal / meatobj / meatcorpse arms, monmove.c
1662-1690 — the named skip of Waves 60-69, reachable now that a PET
exists): `core/monmove.py` gained `meatmetal` (the pet early return,
the rust-monster is_rustprone / strangulation / slow-digestion skips,
the metallic / `!obj_resists(5, 95)` gate, the oerodeproof spit-out
arm — the `mstun = 1` write a NAMED SKIP, no monster-stun field — the
eat arm with `meating = owt / 2 + 1`, the DEADMONSTER → 2 re-read and
the `rnd(25) < 3` rock tail), `meatobj` (the untouchable list — the
petrifying corpse / ROCK_CLASS / scare-monster scroll; the engulf arm
with C's `||` SHORT-CIRCUIT, so the obj_resists draw is spent ONLY on
an organic candidate; the ecount buffer lines), `meatcorpse` (the
vegan / flesh-petrifies skips, the `quan > 1` split, ONE corpse per
call), `_m_consume_obj` (the non-pet UNIT-weight heal — C 1403's
`objects[otyp].oc_weight`, the table row, NOT the stack's owt; the
mhealup full heal + the carrot / mhealup blind cures; the mstoning arm
— `!resists_ston` + the "turns to stone!" line + `monstone`, which
KILLS) and `_meatbox` (the cube engulfs the contents, the rest spill).
`monster_pickup_hook` now returns `(events, status)` and runs the three
meat arms BEFORE `mpickstuff` (C's order); a meat arm's death reports
`MMOVE_DIED` (the postmov early returns).  `mmove` gained C's meating
head (monmove.c 1747-1752 — a feeding monster stands still, MMOVE_DONE)
and its search-hit caller now runs the tail too (C 1662's
`MMOVE_MOVED || MMOVE_DONE`).  `Monster.meating` landed in
`core/types.py` (the counter; `finish_meating` itself stays a named
skip) and `core/step.py`'s monster loop got the mon_regen digest tick
(monmove.c 313-318 — `--meating`, clamped at 0).  Named skips (each
with its C span): `revive_corpse` (the Rider arms — C's `!revived_it`
continue is the faithful reading, so a Rider corpse is SKIPPED), the
polyfood / mlevelgain / slimer / deadmimic / quickmimic arms of
m_consume_obj (no polymorph, no grow_up, no mimic), `mon_givit`, the
pyrolisk-egg explode (typed eggs are later), `touch_artifact` (always
True), the ICE_BOX rot arm, the YUM YUM scroll arm.  Suite **2374 →
2407 green — the whole-suite run; mypy 154 files + flake8 + black
clean; the mutation checks on the meatobj organic gate (exactly its
two draw-budget pins red) and on the postmov metallivorous wiring
(exactly its pin red) each turned their pins, restored, re-verified**.
33 new tests in `tests/test_meat.py` + the two re-grounded hook pins
in `tests/test_monmove.py`.
**C facts pinned: C 1403's heal is the UNIT weight (`oc_weight`), not
the stack's owt; C's meatobj engulf arm SHORT-CIRCUITS (a non-organic
candidate spends NO obj_resists draw); the Rider rows keep C's
capitalisation in PM_NAMES ("Pestilence"); the port's "rock" row is a
GEM-class row (objects_data 3963) — the ROCK_CLASS arm needs the
fixture to set the class by hand; the port's `obj_resists` lottery is
C's `chance < ochance` — a roll of 0..4 RESISTS at the 5% chance (the
first live reader with a real chance; the docstring's inversion claim
was stale, the code was faithful).**

**Previous round (the trap-knowledge writers):
Wave 69 landed — the trap-knowledge writers (HANDOFF §5's first named
candidate: `Monster.mtrapseen` existed since Wave 60 with live readers
— the mfndpos harmful-trap gate, the `m_search_items` trap skip, the
`_undesirable_disp` arm — and no writer): `core/traps.py` gained
`mons_see_trap` (mondata.c 1641-1657, the live subset — the fmon walk
over `world.actors.values()` with the hero skipped, the
`is_animal || mindless || !haseyes` skip, the `m_can_see` line-of-sight
gate; the lit-radius walk (`maxdist = lit ? 7*7 : 2`, C 1645) and the
`dist2 > maxdist` cutoff (1651-1652) are NAMED SKIPS — the port's
vision has no light-source STUB, a radius model would invent signal)
and `check_traps`' trigger arm now runs BOTH writers (the triggering
actor's `mon_learns_traps` — C 3819 runs it for ANY actor, the hero
included, his bit inert because the port's hero-side knowledge is the
`Trap.seen` flag — and the watchers' `mons_see_trap`).  `TRAP_TTYPS`
(the ttyp bit table) MOVED from `core/monmove.py` to `core/traps.py`
(the writers need it; monmove re-exports it for its three gates — no
new import edge either way).  Named skips: the `madeby_u && rnl(5)`
setmangry anger arm (C 3825-3826 — the standing no-anger skip), the
bat arm (C: a bat's mcansee is blindsight; the port's `m_can_see`
reads the clear_path line for it — a named divergence pinned by
observation).  Suite **2369 → 2374 green — the whole-suite run; mypy
153 files + flake8 + black clean; the mutation checks on the learn arm
and on the watcher gates each turned exactly their pin red, restored,
re-verified**.  5 new tests in `tests/test_traps.py`.
**C facts pinned: C's `mons_see_trap` gates on the M1_NOEYES / M1_MINDLESS
/ M1_ANIMAL FLAGS (mondata.h 46/64/66) — the floating eye is NOT
eyeless (eyecount 1 is a SEPARATE reader; the eye LEARNS in C), the
acid blob (M1_MINDLESS) is the mindless skip; C 3819 runs for any
triggering actor; the lit-radius cutoff is the square's `levl.lit`,
which the port's vision cannot model yet.**

**Previous round (the scroll of taming):
Wave 68 landed — the tameness writers (HANDOFF §5's first named
candidate: `Monster.mtame` existed since Wave 60 with live readers and
no writer): the new `core/tame.py` carries `tamedog` (dog.c 1146-1286,
the scroll subset — C's NULL obj: the Medusa / M3_WANTSARTI upfront
refusal, the frozen halving on the `stuck` stand-in, the own-square
wake, `mpeaceful = True` + `set_malign`, the flee clears, the
already-tame-below-10 `rnd(10)` lottery with the blessed +2 capped at
10, the shopkeeper pacify arm — make_happy_shk's events collected and
DROPPED, the structure gate (stuck / is_human / is_covetous /
demon-vs-demon), `mtame = 1` (the edog extra stays unported), the
AT_WEAP re-wield tail) + `maybe_tame` (read.c 1043-1064 — the cursed
arm's `setmangry` a NAMED SKIP, so its -1 arm is DEAD; the
`resist(SCROLL_CLASS)` -> SLEEP_RES gate with the isshk exception) +
`seffect_taming` (read.c 1680-1720 — the bd=1/5 neighbourhood walk, x
outer / y inner, the `is_hero` filter on every `monster_at` hit, the
four tail lines).  `core/scrolls.py`'s `read_scroll` gained the
SCR_TAMING arm (C's seffects() 2237-2240).  A scroll of taming now
TAMES the adjacent monsters — `mpickstuff`'s shop skip, `can_carry`'s
peaceful-untame gate and the pet ALLOW_M arm are LIVE reads of the
new field.  Named skips (each with its C span): the food / dog_eat /
edog-hunger halves, the full-moon lottery, the u.ustuck release, the
setmangry anger bookkeeping, the `gk.known` scroll discovery.  Suite
**2346 → 2369 green — the whole-suite run; mypy 153 files + flake8 +
black clean; the mutation check on the structure gate (`if False and
(...)`) turned exactly its two pins red (the human + the stuck
refusals), restored, re-verified**.  24 new tests in
`tests/test_tame.py`.  **C facts pinned: C's `is_human` reads M2_HUMAN
and ONLY the true humans carry it in 5.0 (the orc / kobold TAME); C's
`is_covetous` reads M3_COVETOUS; maybe_tame's first disjunct fires on
the peace conversion ALONE (+1 with nothing tamed); the gray dragon
row carries NO MR_SLEEP.**

**Previous round (the stoning heads):
Wave 67 landed — the stoning heads (mon.c 3291-3378 + the mhitm.c
1032-1057 / 224-244 heads + mthrowu.c 444-449's petrifying-egg arm,
HANDOFF §5's first named candidate after `ohitmon`):
`core/mhitm.py` gained `monstone` (the live subset — the `mtrapped =
0` write (the `stuck` stand-in), the statue-vs-rock gate (`msize >
MZ_TINY` OR the `rn2(2 + (geno & G_FREQ) > 2)` lottery), the
inventory split (BOULDER / `obj_resists` items to the floor through
`flooreffects` + `place_object`, the rest into the statue through
`add_to_container`), the corpstatflags (female / `!is_neuter` →
FEMALE/MALE, `G_UNIQ` → the new `CORPSTAT_HISTORIC`), `mkcorpstat` /
`mksobj_at(ROCK)`, `stackobj` and the `mondead` forced-kill (the
`_explmm` shape); the `vamp_stone` / `lifesaved` heads are DEAD —
named) + `attk_protection` (mhitm.c 1474-1512, whole).  The mdamagem
stoning head (1032-1057) and the mdisplacem stoning head (224-244)
are LIVE: the `touch_petrifies(pd) || (adtyp == AD_DGST && pd ==
PM_MEDUSA)` gate on `!resists_ston(magr)`, the `attk_protection`
worn-slot test (the wielded weapon counts as gloves, C 1039-1040;
mdisplacem's is the bare-hands `which_armor(W_ARMG)`), the "turns to
stone!" line, `monstone(magr)` and `M_ATTK_AGR_DIED` (the lifesaved
arm is dead; the `poly_when_stoned` arms stay named skips — no
polymorph).  `core/mkobj.py` gained `obj_resists` (zap.c 1471-1487 —
the invocation-tool / Rider-corpse arms TRUE without the lottery, the
rest `rn2(100) < chance` = false at monstone's 0/0 call shape) and
`CORPSTAT_HISTORIC` (0x04).  `core/traps.py` gained `minstapetrify`
(trap.c 3861-3883 — the `resists_ston` early return, the "turns to
stone." line, the `byplayer` xkilled arm (the forced-kill shape) and
the FALSE arm's `monstone`; the `mon_adjust_speed` head and the poly
arm named skips).  `core/mthrowu.py`'s petrifying-egg arm (444-449)
is LIVE: a petrifying-species egg runs `minstapetrify(mtmp, FALSE)`
(C's `!munstone(...)` head reduces to the bare call — no stoned
monsters exist) and the `resists_ston → damage = 0` zero stays (C's
own shape).  A petrifying touch now TURNS THE ATTACKER TO STONE; the
hero-target stream is untouched (pinned).  Suite **2340 → 2346 green
— the whole-suite run; mypy 151 files + flake8 + black clean; the
mutation checks on the mdamagem stoning head, the mdisplacem
petrifying-defender head, the mdisplacem glove gate and the egg arm
each turned exactly their pin red, restored, re-verified**.  6 new
tests (5 in `tests/test_mhitm.py`, 1 in `tests/test_mthrowu.py`).

**Previous round (the `ohitmon` wave):
Wave 66 landed — the monster-target missile stop (mthrowu.c
316-502, HANDOFF §5's first named candidate: the wave that unblocks
the monster-target spit AND the thrwmm ranged arm's flight):
`core/mthrowu.py` gained `ohitmon` (the live subset — the
`5 + find_mac + omon_adj` to-hit with the `rnd(20)` die (the m_lev /
artifact `spec_abon` arms are DEAD: both read `gm.marcher`, the
hero-path global the monster-target callers never set); the miss
line (C's `miss()` shape, the module's vision divergence: always
spoken); the `!range` landing at the monster's square (357-359);
the damage arm — `dmgval`, the ACID_VENOM resistance zero
(374-375), the wake (382), the hit line (C's `hit()` shape), the
silver-sear line (418-432), the acid-venom "burns" line
(433-443), the damage through `apply_damage` (the mhitm `_mdamagem`
contract: the applied events are DROPPED on a non-death), the
blinding arm (470-489: the `can_blnd` reduces to the target's own
blind state, the `rnd(25) + 20` blindinc rides the StatusEvent), and
the `drop_throw` landing.  Named skips, each with its C span: the
potion arm, the poison arm (no `Item.opoisoned`), the petrifying-egg
arm (no stoning), `setmangry`, the mimic head, the `range == -1`
re-free arm (the rolling-boulder dead code)).  `m_throw`'s per-tile
monster branch (679-686) now calls it: a nonzero return BREAKS the
flight, a FALSE return (the miss with range left) FALLS THROUGH to
the flightcheck tail (no `continue` — C's own flow; C's `forcehit`
die (798) stays a named skip — its only reader is the dead IRONBARS
arm).  `spitmm` gained the `mtarg` arm (C's `gm.mtarget`:
`m_lined_up_mon`, the `sgn(mtarg - mon)` direction, the
`rn2(BOLT_LIM - dist)` gate against the target's distance); the
global itself is DEAD in the port (its only readers are the
marcher-gated m_lev bonus and the `verbose && !gm.mtarget` message
arms — all named skips).  `core/mhitm.py`'s AT_SPIT arm now runs the
monster-target `spitmm` (the events ride the caller's list, the loop
pretends the hit — C 552-559 — and re-reads the deaths directly, the
breamm arm's shape).  A monster's missile now STOPS at another
monster; the hero-target stream is untouched (pinned).  Suite
**2332 → 2340 green — the whole-suite run; mypy 151 files + flake8
+ black clean; the mutation checks on the ohitmon stop, the silver
gate and the blinding gate each turned exactly their pin red,
restored, re-verified**.  7 new tests (5 in `tests/test_mthrowu.py`,
2 in `tests/test_mhitm.py`) + the re-grounded wall-stop pin.

**Previous round (the AT_WEAP wield round):
Wave 65 landed — the `select_hwep` wield arm of the AT_WEAP arm
(mhitm.c 406-411, HANDOFF §5's first named monmove follow-up):
`core/mthrowu.py` gained `select_hwep` (weapon.c 705-741's live
subset — the giant→CLUB and balrog→BULLWHIP preference arms (PM_BALROG
through `mondata_data`, the hero's wielded weapon for C's `uwep`),
the HWEP table scan with C's three gates (the CORPSE row needs bare
hands + no stone resistance; the bimanual gate through the live
W_ARMS slot; the silver gate through `hates_silver`), first pack hit
per table row wins (C's Oselect returns) — PURE, no path draws; the
artifact loop is a named skip), and `mon_wield_item` gained the
NEED_HTH_WEAPON case (C 810-812; the pick / axe states still raise —
they need digging machinery, named not silent).  `core/mhitm.py`'s
AT_WEAP arm now runs the wield gate (NEED_WEAPON or no wielded weapon
→ NEED_HTH → `mon_wield_item`; nonzero return → `return M_ATTK_MISS`
— the wield spent the attack slot, NO draw spent); C's
`possibly_unwield(magr, FALSE)` is a named skip (it only resets
`weapon_check`, which `mon_wield_item` already sets).  An armed
monster now takes a weapon-first turn; the empty-pack bare-handed
stream is UNTOUCHED (pinned).  Suite **2325 → 2332 green — the
whole-suite run; mypy 151 files + flake8 + black clean; the mutation
checks on the wield spent-return gate, the silver gate and the
bimanual gate each turned exactly their pin red, restored,
re-verified**.  7 new tests in `tests/test_mhitm.py`.

**Previous round (the monster-target special-attack round):
Wave 64 landed — the AT_GAZE / AT_ENGL / AT_BREA monster-target arms
of `mattackm` (mhitm.c 492-564, Wave 62's dead `continue` arm):
`_gazemm` (736-803's live subset — the `mundetected` clear, the
"X gazes at <defender>..." line, the mcan / blind / asleep gate →
"but nothing happens.", then `_mdamagem`; the port's `is_blind`
reads each monster's own blind counter for C's per-monster
`mcansee`) + `_engulf_target` / `_gulpmm` (the size / trapped /
terrain gates; the "X swallows / encloses / engulfs it." line and
the both-alive restore shape WITHOUT C's position swap — the swap +
`mswallower` are the display bookkeeping of an internal swallow the
port never enters, no `u.uswallow`) + the AT_BREA arm through the
monster-target `breamm` half (mthrowu.py: `breamm` gained the
optional `mtarg` + `m_lined_up_mon`; C's three `utarget` gates —
the seen-resistance short-circuit is hero-only, the cooldown
SHORT-CIRCUITS for a monster target, no draw no cooldown).  The
AT_SPIT arm STAYS deferred with `ohitmon` (C's spitmm flies
`m_throw`, which stops at the target through `ohitmon` — a
monster-target spit would waste its venom).  Suite **2318 → 2325
green — the whole-suite run; mypy 151 files + flake8 + black clean;
the mutation checks on the gazemm gate, the engulf size gate and
the breamm cooldown short-circuit each turned exactly their pin red,
restored, re-verified**.  7 new tests in `tests/test_mhitm.py`.

**Previous round (Wave 63, the speed round):
Wave 63 landed — the speed wave: `mcalcmove` (mon.c 1126-1168 — the
`m_moving` random-rounding arm ported exactly: `mmove_adj = mmove %
12`, the remainder survives on `rn2(12) < mmove_adj`; the die is
C's UNCONDITIONAL draw, kept as the tripwire; the MSLOW/MFAST and
steed arms named-skipped — no `Monster.mspeed` state, no steeds) +
`refill_movement` (the allmain.c 231-235 `fmon` walk, wired into
`step()` at the turn tail after the monster phase: the HERO is
skipped — C's fmon never holds the player — flat-stat monsters
(mdata None) are skipped DRAW-FREE, dead monsters still draw).  The
`Monster.movement` accumulator is now STOCKED, so the
`m_move_aggress` return-attack gate (monmove.c 2105-2117) is LIVE.
C runs the refill only when nobody can act; the port's
every-monster-acts-every-turn model (test_step.py's header) makes it
unconditional — the documented port model.  Suite **2313 → 2318 green
— the whole-suite run; mypy 151 files + flake8 + black clean; the
mutation check on the rounding gate turned exactly its pin red,
restored, re-verified**.  4 new tests in `tests/test_mhitm.py` +
the Wave-62 dead-gate pin re-grounded into a fires/blocked pair +
~15 step-level pins across 8 files re-grounded with the trailing
ration die (the empty-SeqRng tripwires that now carry one die per
typed monster).

**Previous round (Wave 62, the mon-vs-mon combat round):
Wave 62 landed — the mon-vs-mon combat: the new `core/mhitm.py`
(`mattackm` mhitm.c 293-592, `mdisplacem` 179-267, `hitmm` / `mdamagem`
/ `missmm` / `passivemm` / `explmm` / `mswingsm` / `noises` /
`failed_grab` — the loop APPLIES its damage in place (C's
death-reactive early exits; the producer-defer pattern does NOT fit)
and returns `(result, events)`); `m_move_aggress` (monmove.c
2089-2119) + the mmove ALLOW_M / ALLOW_MDISP arms (2023-2039) + the
mfndpos monster-square arms (mon.c 2304-2321) + `_mm_displacement`
(2456-2477, live) + `_should_displace` / `_undesirable_disp`
(monmove.c 1070-1103 / 2279-2314 — the selection loop's C 1958-1960
last-resort gate, replacing Wave 61's unconditional skip); and
`Monster.movement` (types.py — the accumulator; NO refill loop yet,
`mcalcmove` unported at the time, since landed by the speed wave).
A confused monster now ATTACKS the monster in its target square; a
displacer beast shoves smaller monsters out of its way.
Suite **2292 → 2313 green — the
whole-suite run; mypy 151 files + flake8 + black clean; the mutation
checks on the mdisplacem 1-in-7 gate and the confused +4 each turned
EXACTLY their pin red, restored, re-verified**.  21 new tests in
`tests/test_mhitm.py` + one re-grounded pin in `tests/test_monmove.py`.

**Previous round (Wave 61, the full-mmove round):
Wave 61 landed — the full `m_move()` (monmove.c 1716-2077), the
first writable act of HANDOFF §5: `core/monmove.py` now carries
`mon_allowflags` (mon.c 2068-2131 — the live flag subset; UNLOCKDOOR
dead, no monster keys), `mfndpos` (mon.c 2144-2387 — the 3x3 scan
with the door gate + the `mconf -> ALLOW_ALL` arm + the
trap-knowledge gate through `_mon_harmless_trap`'s live subset —
trap.c 1106-1190), `_appr_computation` (monmove.c 1859-1874 — the
mflee / confused / blind / peaceful / bat-draw arms;
`m_balks_at_approaching` named-skipped, it needs
`ranged_attk_available`), `mmove` (the selection loop with C's exact
draw structure — the FIRST candidate unconditional (C 1976), the
confused `!rn2(++chcnt)` PER CANDIDATE — the `u_at ->
MMOVE_NOTHING` gate, the MMOVE_* return codes) and `_postmov_door`
(postmov's door arm 1519-1621 — the amorphous flow-under, the open,
the doorbuster's `rn2(2)` smash; the unlock arm dead).
**Monsters now open and smash doors** (core/doors.py's documented
skip is closed), flee and walk confused.  `step._monster_turn` runs
`mmove` for typed monsters (MMOVE_MOVED -> check_traps; the other
codes END the turn — C's dochug switch, monmove.c 917-933); the
flat-stat demo monster (no `mdata`) keeps the wave-60 greedy step
(the pinned demo draw streams untouched).  `monster_search_hook`
now returns `(done, goal, appr)` — C's out-parameters; `mmove`
computes appr BEFORE the gate (C's order) and the finish tail may
rewrite it (a fleeing monster that finds loot marks appr = 1, C
1441-1449).  The 8 scroll STUBs still each need their machinery.**
What landed (suite **2275 → 2292 green — the whole-suite run; mypy
149 files + flake8 + black clean; the mutation check on the mfndpos
OPENDOOR gate turned exactly its pin red, restored, re-verified**):

1. **`core/monmove.py`**: the five functions above + the MMOVE_* /
   ALLOW_* constants.  Named skips (module docstring): mattackm /
   mdisplacem (mon-vs-mon combat), the dog / covetous / shk-gd-pri /
   tengu special arms, the worm / boulder / dig / garlic / bars /
   region / sanctuary arms, the trapped-monster mintrap head,
   `msg_mon_movement` (the a11y option), `m_balks_at_approaching`.
2. **`core/step.py`**: the chase arm's `mmove` wiring (above).
3. **Tests**: 17 new in `tests/test_monmove.py` + one re-grounded
   pin in `tests/test_detect_find.py`.

**C facts the round pinned:** (1) C 1976's `mmoved ==
MMOVE_NOTHING` makes the FIRST candidate unconditional — the nearer
arm (1971) replaces it only while a candidate beats the running best
(the scan order x outer, y inner); (2) the confused `!rn2(++chcnt)`
draws PER CANDIDATE (the pre-increment at draw time — every confused
candidate spends exactly one die); (3) the appr computation runs
BEFORE the search gate (1859-1880 then 1893) and `finish_search`'s
tail rewrites appr only when the radius shrank and the hero is > 3
squares (1441-1449); (4) the doorbuster's `rn2(2)` is spent ONLY on
a LOCKED door (C 1598's `D_LOCKED &&` short-circuit); (5)
monster-occupied squares are never candidates (the ALLOW_M arms are
dead until mattackm); (6) `monster_at` answers the HERO — every C
`m_at` / `MON_AT` site in the new code filters `is_hero` (the
standing lesson, applied twice).

**Previous round (Wave 60, the monster-object-seeking round):
monster searching (`m_search_items` / `mpickstuff`,
PLAN-SEARCH §5 item 4): the new `core/monmove.py` (the future
full-mmove home) carries the carry gates (`curr_mon_load` /
`max_mon_load` / `can_touch_safely` / `can_carry`), the interest
gates (`mon_would_take_item` with C's `practical[]` / `magical[]`
lists, `mon_would_consume_item`, `searches_for_item` — the live
subset), `mpickstuff` (the shop skips, the corpse pass-over, the
cansee-gated line, one object per call), `m_search_items` (SQSRCHRADIUS
5, C's gate order, the `(done, goal, appr)` out-parameter port —
C's TRUE return is ONLY the own-square hit) and the two step hooks
(the caller gate's `(!mpeaceful || !rn2(10))` draw — hostiles spend
none — and postmov's pickup tail).  `Monster.mtrapseen` +
`Monster.mtame` landed in `core/types.py` (no writers yet; both
gates read dead), `resists_ston` in `core/mondata.py`, and
`could_reach_item` in `core/place.py`.  A flat-stat monster (no
`mdata`) skips the search — the pinned demo draw streams are
untouched.  The 8 scroll STUBs still each need their machinery.**
What landed (suite **2251 → 2275 green — the whole-suite run; mypy
149 files + flake8 + black clean; the mutation check on the
peaceful-draw gate turned exactly its pin red, restored, re-verified**):

1. **`core/monmove.py`** (new): the whole pickup / search surface
   above, with the named skips in its docstring (no tameness writers,
   no Elbereth, no mines, no `lined_up`, no meat system, no
   `check_gear_next_turn` state).
2. **`core/step.py`**: `_monster_turn` runs the search gate before
   the move (the goal replaces the hero as the walk target) and the
   pickup tail after every successful move.
3. **Tests**: 24 new in `tests/test_monmove.py`.

**C facts the round pinned:** (1) C's `m_search_items` TRUE return is
ONLY the own-square hit (monmove.c 1430, MMOVE_DONE) — an off-square
find falls through `finish_search` and the FALSE return, the find
riding in `*ggx/*ggy` (the caller initialised it to the hero's
square, 1877); (2) the `(!mpeaceful || !rn2(10))` caller gate
SHORT-CIRCUITS — hostiles spend NO draw; (3) a peaceful UNTAME
monster's `can_carry` refuses everything (mon.c 2040) — the tame
flag is what makes a pet loot; (4) the orc row (M2_STRONG, cwt 850
≤ WT_HUMAN) answers the FULL MAX_CARR_CAP, no halving (1946-1950);
(5) C's `practical[]` = {WEAPON, ARMOR, GEM, FOOD} (991-992).

**Previous round (Wave 59, the exploding traps):** `explode_generic`
(explode.c 199-700, the TRAP_EXPLODE / AD_MAGM subset) +
`MAGICAL_TRAP_TYPES` + the `_explode_generic` trap registry entry +
`check_traps`'s magical-trap arm; the port's explode callers are
THREE — the scroll of fire, the gas spore and the magical traps;
the burning-oil / broken-wand / cancellation-zap callers stay named
skips for their own waves.  What landed there (suite **2247 → 2251
green**):

1. **`core/scrolls.py`**: `explode_generic` (the TRAP_EXPLODE /
   AD_MAGM subset — "Boom!", the monster half first / the hero's
   injury last, the cansee-gated caught-in lines, the magic-resistor
   EXPL_MON shield (no damage, NO "resists" line — C 517-526), the
   `resist()` lottery with alev = u.ulevel (C's TRAP_EXPLODE is a
   non-class olet, zap.c 6144-6146), the halving, the hero's
   caught-in line reading C's `str` — "explosion", 440-442 — NOT
   svk.killer.name, and the noise wake).  `_hero_blast_injury` grew
   the `dmg_type` + `str_name` parameters.  Named skips: the
cold/fire doubling (adtyp-gated — AD_MAGM takes neither),
   zap_over_floor, destroy_items / ignite_items / golemeffects, the
   engulf / grab / steed arms, do_hallu, the engulfer_explosion_msg
   arms, the shop billing, the monstseesu_ad bookkeeping.
2. **`core/traps.py`**: `MAGICAL_TRAP_TYPES` + the `_explode_generic`
   registry entry (C: `20 + d(3, 6)` magical damage, the "explosion"
   str, the killer "caught yourself in a magical explosion" — C
   655-659) + `check_traps`'s magical-trap arm (the blast, then
   `delfloortrap`; the dict is snapshotted because the arm DELETES
   its trap).  The old port's teleport-trap / anti-magic-trap effects
   are REMOVED — C's trapeffect_selector has NO arm for these types
   (the walk-onto was the port's invention; the fidelity rule
   re-grounded it; the cancellation machinery belongs to C's
cancellation zap, zap.c 745, not to the trap).
3. **Tests**: 5 new / re-grounded in `tests/test_traps.py`; the
   magical-trap gate mutation-checked (neutering it turned EXACTLY
   the five magical-trap tests red, restored, re-verified green).

**C facts the round pinned:** (1) C's magical traps have NO walk-onto
trapeffect — they explode only when DESTROYED (dighole, dig.c
918-921; a cancellation zap, zap.c 3625); (2) C's TRAP_EXPLODE `str`
is the generic "explosion" (440-442) while svk.killer.name is "caught
yourself in a magical explosion" (655-659) — the two strings DIFFER;
(3) the die is `20 + d(3, 6)` (23..38), the olet is TRAP_EXPLODE so
`resist()`'s alev is u.ulevel; (4) a magic-resisting monster gets
EXPL_MON — no damage AND no "resists" line (explosionmask 78-81);
(5) C's `is_magical_trap` list carries POLY_TRAP, which the port's
TrapType lacks (it lands with the polymorph wave).

## 3. Files to read first (for the next wave)
0. The marking pass BATCH 2's next module: `core/kick.py` (~25 sites
   per SKIP_AUDIT §3).  The shape is `core/throw.py`'s Wave-103 STUBs
   block (and `core/zap.py`'s Wave-102 one): one verified
   `SKIP: <c file> <span> — needs <machinery> — <what>` row per
   deferred branch, in the module/function docstring or as a
   `# SKIP:` comment at the code site; `tools/list_skips.py` prints the
   ledger and `tests/test_skip_markers.py` gates the grammar.
   SKIP_AUDIT §3's stale-claim notes for kick.py to check first (C
   wins): its "the port's monsters do not move on a kick (no
   mmove())" claim (mmove has existed since Wave 61 -- the
   `maybe_mnexto` skip itself is real).
   The audit's site counts have under-counted every module so far
   (throw.py's ~12 became 149 rows): expect `kick.py`'s ~25 to grow.
1. `core/mhitm.py`'s module docstring — the Wave-64 named skips of
   the new arms (gazemm's reflection / archon / mimic heads, gulpmm's
   swap machinery) and the still-deferred thrwmm arm with its reason;
   `core/mthrowu.py`'s "Deferred, named" paragraph (the `thrwmm`
   decision deferral — the `ohitmon` flight stop LANDED with Wave 66,
   above).
2. `core/scrolls.py`'s module docstring — the ported scroll effects
   with their C provenance, the remaining-STUB note (the 8
   `seffects()` handlers that raise `NotImplementedError`) and the
   Simplifications list.  The STUBs each need machinery the port does
   not have yet (§5 names which system unlocks which); the next
   explode callers (the burning oil, the broken wand, the
   cancellation zap) are named skips with their own waves.
2. `PLAN-SEARCH.md` §5 item 4 (monster searching, `m_search_items`,
   monmove.c) — the other writable act that needs no new machinery.
3. The C clone is at `NetHack/src` RELATIVE TO THE WORKSPACE ROOT
   (`/Users/topik/llm_workspace/NetHack/src`) — `rust__read_source_lines`
   rejects `../NetHack/...` (it escapes the workspace root).  Never
   read a C file whole; the symbol spans are in
   `nethack_index/symbols/*.json`.
4. The mutation-check discipline (§4's house rule) applies to every
   new gate: neuter it, run the keyword, restore, re-run.  **A keyword
   filter can miss the pin that catches the mutation** — run the WHOLE
   new suite's keyword for the check, and finish with the no-paths
   whole-suite run before declaring a round green.

## 4. Key discoveries (lessons that still bind)
- **Tooling notes (the Wave-103 throw marking pass):**
  `simplegrep__grep`'s `max_matches` is a hard cap (it does NOT mean
  "unlimited" when 0 -- pass an explicit 40 / 60 / 120); a regex with
  a capture group still returns whole lines, so read the count off the
  returned rows or use the throwaway-test trick.  The throwaway-test
  counter trick can split docstring-level from code-site markers: import
  `tools/list_skips.py`, filter `s.path == "core/throw.py"`, and read
  the source line at `s.line - 1` (a line whose lstrip starts with `#`
  is a code-site marker; a docstring row does not).  The
  `filesystem__edit_file` JSON payloads take `\u2014` escapes for the
  em dash and `\"` for quotes -- write the big STUBs block with
  escapes and dryRun it once (the preview shows what the file will
  actually get).  One
  bad edit still aborts the WHOLE list (re-send the list with the
  fixed oldText; nothing was written on the failed attempt).
- **Tooling notes (the Wave-102 zap marking pass):**
  `filesystem__edit_file`'s `oldText` must match a line WHOLE -- a
  docstring sentence that continues from an earlier line (e.g.
  "global).  The hero's own rebound ...") fails if only the tail is
  copied; the tool prints the numbered lines plus the first difference,
  so copy the full line from that output.  One bad edit aborts the
  WHOLE edit list (nothing is written) -- the retry is cheap.  black
  leaves a docstring unchanged when the closing `"""` is already on
  its own line (put it there by hand and you skip the Wave-101
  reformat).  The throwaway-test counter trick was reused three times
  (needs list, per-file counts, per-cfile counts: import
  `tools/list_skips.py` from a temp `tests/test_zz_tmp_*.py` and
  `assert False` with the text); move each temp file to
  `/Users/topik/llm_workspace/.trash` right after (the `tests/` dir is
  excluded from the ledger scan, so a forgotten temp file only breaks
  the suite, not the counts).  The `--check` grammar accepts the em
  dash I wrote in the rows (`— needs x — ...`) AND the ASCII `--`
  spelling; keep the note free of line breaks (one marker = one line).
- **Tooling notes (the Wave-101 monmove marking pass):**
  `filesystem__edit_file` with an EMPTY `oldText` inserts at the TOP
  OF THE FILE (the empty string matches at offset 0) -- never keep an
  edit whose oldText is "" as a placeholder; a dryRun catches it.
  After adding `SKIP:` lines to docstrings, run
  `mypy_check__run_black`: black moves the closing `"""` of every such
  docstring onto its own line (a real reformat -- expected, run black
  and move on).  `simplegrep__grep` DOES work on the C clone at
  `/Users/topik/llm_workspace/NetHack/src` -- find a function's head
  with it, then `rust__read_source_lines` (max context_after 200) for
  the body.  Counting the markers without a shell: import
  `tools/list_skips.py` from a THROWAWAY test and `assert False` with
  the counts in the message; move the temp file to
  `/Users/topik/llm_workspace/.trash` afterwards.
- **Tooling notes (the TRAP-PURE wave):**
  `mypy_check__run_pytest`'s `paths=` are resolved inside a sandbox
  mount where the workspace is not visible: `tests/test_traps.py`
  became `/Users/topik/llm_workspace/tests/...` and
  `pyhack/tests/test_traps.py` became a not-found path too.  Pass NO
  paths and select with `keyword=` (e.g. `trap`, `mattacku`,
  `purity`) -- the `project_root` argument works as documented.
  `rust__read_source_lines` is still bound to the other workspace root;
  `filesystem__read_text_file` has only head/tail, so read a middle
  span with `simplegrep__grep` (`before` / `after` around a pattern).
  `filesystem__edit_file` applies its edits in order, so a repeated
  identical (oldText, newText) pair does advance to the NEXT match
  once the first one no longer contains oldText -- but a mis-ordered
  edit list can eat the line the next edit anchors on (restore and
  redo rather than patching a hole).
- **A generator producer's ENTIRE callee chain must be pure, or the
  gate fails**: the trap chain pulled `scrolls.explode_generic` in
  (it had inline `process_events` inside its 3x3 walk); the two intent
  builders `_hero_blast_intents` / `_wake_nearto_intents` are the
  split that left the old list wrappers (`_hero_blast_injury` /
  `_wake_nearto`) working for the unconverted explode callers.
- **The `StatusEvent` intent needs a message flag** when a producer
  speaks its own line: the pit's `apply_stuck(..., message=False)` is
  `StatusEvent(..., message=False)` now -- the flag rides the INTENT to
  the setter, the concrete event keeps the default.
- **`burnarmor` draws even for a bare monster** (its 5-way slot pick
  precedes the `which_armor` scan) while `erode_armor` early-returns on
  `wearing_armor`: an applier test for `BurnArmorEvent` needs one rng
  preset, not an empty SeqRng.
- **`dataclasses.replace` on a `PerMonst` row is the way to build a
  fixture monster with a custom attack table** (the mhitu live-hp pin
  replaces the zruty row's `mattk` with two fire attacks).
- **Tooling notes (the MHITM-PURE phase-4 wave):**
  `rust__read_source_lines` / `rust__cargo_check` are bound to a
  DIFFERENT workspace root (`/Users/topik/llama_ws/...` in this
  session): every call fails with "Unexpected cargo-check failure:
  [Errno 2] No such file ...".  Use `simplefile__read_file` with
  `line` / `context_before` / `context_after` instead -- it does the
  same partial read (200 lines per side is the cap; call it twice for
  a bigger span).  `mypy_check__run_black` REFORMATS the files it is
  given, so run flake8 and the tests AFTER black (a black reflow can
  change a line you just wrote).  `simplefile__edit_file` needs the
  exact text including the indentation of the FIRST line -- a
  hand-typed quote can miss a leading word ("the thrower" vs
  "thrower"); if it says oldText not found, re-read the span instead
  of guessing.
- **A generator that DELEGATES to another generator must flush its
  scratch batch first.**  `mattackm` accumulates a scratch `events`
  list (a pending miss line can ride across a loop slot); a
  `yield from breamm(...)` while that list is non-empty would apply
  the breath's batches BEFORE the pending lines, reordering the
  stream.  The fix is `yield from _apply_now(events)` immediately
  before the `yield from` (an empty batch is free).  The same rule
  holds for any producer that `yield from`s a sub-generator.
- **A generator producer that CALLS a mutating helper is not pure**:
  phase 4 had to convert the whole chain (ohitmon's `apply_damage`
  and `mtmp.sleeping = 0`, breamm's `process_events` and
  `mspec_used`, thrwmu's `mon_wield_item`, `minstapetrify`'s
  `process_events`), and the intents were: `DamageEvent`,
  `StatusEvent(wake)`, `CooldownEvent`, `WieldEvent`,
  `MonsterStoneEvent`.  The item-movement channel (freeinv / splitobj /
  delobj / place_object / stackobj / addinv / setuwep / the venom's
  mksobj) stays a direct write -- named in the mthrowu docstring.
- **A test that re-applies a returned list with `process_events` MUST
  be re-grounded once the producer is a generator**: the driver
  already applied the damage; a second `process_events(w, ev, ...)`
  double-damages.  Three tests in test_mthrowu did exactly that (the
  thrwmu hit, the spit blind, the ohitmon blind).
- **Tooling notes (Dec 16, the MHITM-PURE wave):**
  `simplefile__edit_file` replaces only the FIRST match and does NOT
  advance -- repeating the same (oldText, newText) pair re-edits the
  SAME line (it once duplicated a flush line, and once rewrote the test
  helper's own `mhitm.mattackm` call into a self-call).  For a
  mechanical rename over many call sites either include context to make
  the oldText unique, or first keep the pattern out of the helper you
  wrote (this wave's `_attack` helper binds `produce = mhitm.mattackm`
  so the repeated `mhitm.mattackm(w, ` edit cannot match it).  32
  repeated edits of one unique pattern DO work.  `mypy_check__run_pyflakes`
  runs from the workspace ROOT (no project config): it reports
  pre-existing E203 in untouched files (hacklib_inflection / isaac64 /
  vision / test_breatha) -- always pass the CHANGED file list.  There
  is no shell tool, so a 40-site mechanical test edit is either
  repeated edit_file calls or one read + write_file of the whole file.
- **A generator producer must flush BEFORE every return** (the mhitm
  generator protocol): the scratch `events` list is the only place a
  message can wait, so a `return` with a pending batch drops the line
  silently.  `_apply_now` skips an empty batch (`if not events:
  return`), so `yield from _apply_now(events)` right before a `return`
  is free.  Pinned: dropping the mdisplacem final flush turned exactly
  the 3 displacement-line pins red.
- **A redundant-gate mutation is masked**: the mhitm NATTK loop carries
  BOTH the DEF_DIED early exit (C 577-578) and the C 379-381 "the
  target is no longer there" skip; either alone keeps a pin green, so a
  mutation of one shows nothing (documented in the pin's docstring).
- **The 0-based `randint(0, n - 1)` convention is a house rule.**  For
  `core.rnd.Rng` it *is* C's `rn2(n)`.  Use the module's `_rn2()`
  adapter; a reviewer should grep for `randint(1,` as a bug class.
- **Verified tests are ground truth; a failing test is a core defect.**
  The suite was verified against `../NetHack` (564d1ad / fafe462).
  Tests that were never C-verified are the port's scene; when they
  disagree with a C-faithful core, the tests get re-grounded (documented,
  with the C span), never silently.
- **C's `rnl()` / `rn2()` cannot be called on the demo cave's rng**
  (`random.Random`).  New code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)` (`core.detect._rnl`,
  `core.throw._rnd` precedent).
- **A test that only asserts "a hit happened" tests nothing.**
  `SeqRng` presets are returned verbatim and every positive to-hit hits
  a 1, so `SeqRng(1, …)` hides bugs; pin die boundaries (e.g. 17 hits /
  18 misses).  Every latent fix needs a mutation check — a test that
  never saw a failure proves nothing.
- **An empty `SeqRng` is the tripwire** for draw-free paths (the
  single-throw, the normal crysknife); only gated paths draw.
- **A session can die after writing code but before committing.**
  Recovery pattern: run pytest / mypy / flake8, read every diff, commit.
  Trust the tree, not the docs — a plan header once claimed "landed"
  with no commit, and a verification round once claimed "clean tree /
  already committed" while 10 files sat uncommitted (recovered as
  7e36dbb).  Check for stray files (`.bak`, note files) before a
  recovery commit; `ADDITIONAL_INFO.md` is a known untracked stray.
  The phase E round died in the WORSE state: docstrings and imports
  written, functions not (and an import deleted that live code still
  used) — when a dirty tree shows phase-N docs, grep for the phase-N
  FUNCTIONS before assuming they exist; `python -c "import core.throw"`
  (or a quick pytest run) finds the broken import immediately.
  The phase F round died in the BETTER state: everything written,
  nothing committed, two tests red — the recovery is then verify,
  fix-forward, delete the debug strays, commit.  Two recovery
  lessons from it: (1) **C's `broken = rn2(chance)` breaks on the
  NONZERO** — the dead round's comments inverted it and one test
  preset followed the inversion; when a dirty tree's comments claim a
  semantic, re-read the C line, do not trust the comment.  (2) A
  consume test must go through the REAL command chain (`dothrow`):
  a direct `throwit` on a carried item only pops `world.items`, the
  pack half needs `freeinv` (`throw_obj` runs it before the flight),
  and the arrow's wsdam 1d6 spends a draw between the dieroll and
  the mulch roll — the SeqRng must carry ALL of C's draws.
- **An empty grep result is a fact; never re-issue the same query.**
  One round burned ~100 tool calls re-running an identical search that
  had already answered "no matches" ("`def vtense` is not ported").
  Record the empty result and move on.  **The Wave-82 round re-confirmed
  it the hard way** (~20 identical `def is_hero` greps): there IS no
  `is_hero()` FUNCTION in the port -- the hero is a `Monster` with the
  `is_hero` FIELD (types.py 1104); a C `IS_HERO(mtmp)` call site reads
  `mon.is_hero`.  The same standing fact for the `Monster` dataclass:
  the hp fields are `hp` / `max_hp` (C's mhp / mhpmax), the meal
  counter is `meating`.
- **Tooling notes (Wave-82, the dog_eat round):** the eat path's draw
  stream moved -- C 317's reward arm runs `dogfood` UNCONDITIONALLY
  before the invlet test, so every eat fixture's SeqRng carries one
  MORE preset-99 die (dog_invent's eat arm = TWO lotteries, dog_move's
  walk-onto tail = THREE).  A future wave that touches `dog_eat`'s
  reward arm must re-count the eat-path streams (the standing
  counting-rng diagnostic settles any dispute in one run).
- **Tooling notes (Dec 14, the Wave-81 recovery round):** the dead
  round left the FULL implementation uncommitted with 4 red tests —
  its fixtures were written from the C TEXT, never run against the
  real draw streams (the phase-C-item-4 lesson's mirror: a dead
  round's test table is a hypothesis).  Two recovery facts for any
  future `dog_move`-level fixture: (1) **the selection loop spends
  SEVEN `rn2(12)` wander dice** (one per j > 0 candidate square, C
  1256-1259) BEFORE the tail's `pet_ranged_attk` — a `mmove`-level
  SeqRng must carry the whole stream, and when the exact count is in
  dispute, the counting-rng diagnostic (a `_Dbg` whose `randint`
  appends `(a, b)` and returns 0, then a single `raise
  AssertionError` carrying the call list) settles it in ONE run —
  the round's diagnostic showed 7×`(0, 11)` + `(1, 5)` + `(0, 2)`
  and the whole puzzle fell in one edit; (2) **C's `score_targ` 801-
  804 "lichen" arm FILTERS low-level targets** (a -25 against a
  strong pet drives the score negative, and `best_target`'s 883-884
  arm drops it) — a ranged-attack fixture's target needs a real
  instance level (`m_lev >= 2` for a m_lev > 5 pet), and a fixture
  that swaps the row via `dataclasses.replace` must RE-PIN
  `m_lev` to the new row (the instance level follows the row, C 828
  reads `mtarg->m_lev`).
- **Docs are not evidence — grep the tree.**  A plan row once mapped a
  C function to a same-named port function that didn't exist
  (`obj_no_longer_held`).
- **Damage/state changes go through the producer→event pattern.**
  Producers (`throw`, `kick`, `lock`, `uhitm`/`mhitu`) emit
  `DamageEvent` / `StatusEvent` intents; `rules.process_events` applies
  them.  Draws stay at C's call sites so the SeqRng suites count them.
- **C's `an()` is a real function** (`core.hacklib_inflection.an`,
  objnam.c 2138) — use it for articles, never a hand-written table; it
  reproduces C's quirks ("an xylophone") faithfully.
- **A raised depth default was safe only because level 1 is
  depth-independent**; `tests/test_worldgen_generators.py` generates
  every level for all three generators as the guard.
- **`shotlimit` / the shot counter are values, not globals** (the C
  `gm.m_shot` global becomes data threaded through the call chain).
- **Tooling notes (Dec 9 verification round):** `mypy_check__run_pyflakes`
  ignores E501 only — it does NOT ignore **E203**, so black's slice
  whitespace (`x[a : b]`) trips it in 3 files outside phase C
  (`core/hacklib_inflection.py`, `core/isaac64.py`, `core/vision.py`,
  7 hits total): treat those as pre-existing noise, do not "fix" them
  (black would revert).  `filesystem__search_files` globs match ONE
  path segment unless the pattern starts with `**` — use `**/*.bak` to
  scan for strays at any depth.  And the workspace's flake8 tool has no
  project_root parameter; pass paths relative to the workspace root
  (`pyhack/...`), and a nonexistent path (e.g. `pyhack/rules`) aborts
  the run with E902.  `simplegit__run_git_log` can go STALE: right
  after a successful commit it kept showing the pre-commit log (HEAD
  40383d7) while the repo's `.git/refs/heads/main` held the new sha
  (c1574fe) — when the two disagree, trust `.git/refs/heads/main` (or
  `git show <sha>` on the exact sha) over the log tool.
- **A dead round's docs can be ahead of the tree, or behind it.**  The
  phase G round wrote PLAN-THROW's ticked header but NOT CHANGES.md /
  done/README.md / HANDOFF.md — so this file's "current state" was
  stale while the plan's was right.  Check git status FIRST: the diff
  tells you which half of the docs the dead round touched.  And the
  dead round's numbers may be exact — verify before "correcting"
  anything (the phase G round's "1832 green / 130 files" held to the
  digit; no fixes were needed).
- **Tooling notes (Dec 10, phase H spit round):** the workspace's
  `mypy_check__run_pytest` `keyword=` filter matches SUBSTRINGS across
  the whole suite — `keyword=spit` also ran the throwaway diagnostic
  file (its name contained "spit"); rename diagnostics out of
  discovery BEFORE the final verification run.  The pytest tool's
  failure output truncates at the first failing assert per test, so
  a diagnostic that must report SEVERAL facts has to collect them
  into one list and fail a single assert carrying it (the existing
  lesson, re-confirmed).  `filesystem__edit_file` applies edits in
  order and reports the FIRST failure without applying ANY — a
  malformed edit (this round: a stray `""` fragment in an oldText)
  costs one round-trip but nothing else; copy oldText from the
  tool's own "closest text" echo when it misses.  And a C fact worth
  pinning: **`dmgval` can draw twice for one object** — the base die
  (wsdam/wldam) PLUS the otyp's `_DMG_EXTRA` entry (ACID_VENOM is
  rnd(6) on BOTH arms, weapon.c 245-249 / 292-294); a SeqRng preset
  list for any venom / flail / battle-axe path must carry both dice
  in C's order.
- **Tooling notes (Dec 10, phase H tether round):** the mutation
  check is cheap and worth it — this round removed the `!impaired`
  gate (throw.py) and the monster re-wield (mthrowu.py) one at a
  time and each turned exactly its test red, then both were restored
  (re-run the targeted keyword before trusting the restore).  Two C
  facts the round's tests pinned: C's `!impaired && rn2(100)` catch
  gate SHORT-CIRCUITS, so an impaired hero's miss-return spends ONE
  fewer die than a sighted hero's — the SeqRng preset lists differ
  per branch; and a monster's carried (unwielded) aklys never
  survives a full `thrwmu` decision (C's `select_rwep` picks it and
  `mon_wield_item` wields it, spending the action), so the
  `tethered_weapon == false` arm is only testable through `m_throw`
  direct.  `mypy`'s `Literal[0] | bool` trap: an `int` dataclass
  field combined with `and` infers `Literal[0] | bool`, which is not
  a `bool` — wrap the expression in `bool(...)` at the assignment.
- **Tooling notes (Dec 10, phase F recovery round):**
  `mypy_check__run_pytest`'s `paths` parameter is unreliable — with
  `project_root=pyhack`, both `tests/test_throw.py` (resolved against
  the workspace root, one level too high) and `pyhack/tests/
  test_throw.py` (reported not-found despite existing) failed; the
  reliable invocations are NO paths (full discovery, ~15 s) or
  `keyword=` to select one test.  The tool also does not surface the
  tests' stdout — for a debug script, collect the facts into a list
  and fail an assert whose message carries them.  There is no file
  delete tool: to retire a stray, `filesystem__move_file` it to a
  `*.bak` name (out of pytest's `test_*.py` discovery).
- **Tooling notes (Dec 10, phase C naming round):** the round's cost
  was re-grounding expectations against the C, not the module — four
  lessons.  (1) The first draft's test table was written from the C
  TEXT; several "obvious" renderings were wrong against the real C
  (`Strcat(buf, "potion"); if (!dknown) break;` — an undiscovered
  potion is the BARE word, not "<descr> potion"; the ARMOR / RING
  "uncursed" arm fires EVEN when identified; a known weapon's `+0`
  rides in the prefix — "a +0 short sword", never "a short sword").
  When a naming expectation is in dispute, re-read the C switch arm
  line by line before writing the assertion.  (2) `PM_CLERIC` is NOT
  re-exported by `core.monst` (the anchor set stops short of it);
  the index comes from `core.monst_data.PM_NAMES.index("cleric")` —
  the recorded C ordering is the lookup table.  (3) The pytest tool's
  `keyword=` filter is the reliable selection (the `paths` parameter
  failed again — recorded in the phase F recovery notes; it lost the
  brand-new `tests/test_objnam.py` both times).  (4) A monster's
  `corpsenm`-bearing object needs `dknown` set in the fixture for the
  statue / figurine arms to render at all (C 801's `omndx != NON_PM`
  test is inside the `dknown`-gated statue arm in real NetHack play;
  the port reads it ungated, matching C's code — the fixture is what
  differs).
- **Tooling notes (Dec 10, phase H slip round):** the round's cost
  was test-fixture arithmetic, not core code — three lessons.  (1)
  `SeqRng.randint(a, b)` returns the preset VERBATIM, so a
  `rn2(3) - 1` re-aim needs the preset 2 / 0 / 1 mapped through the
  subtraction BEFORE writing the expectation; the debug script
  (`tests/test_dbg_slip.py.bak`, retired) settled it in one run —
  write the diagnostic early when a landing square is in dispute.
  (2) The volley draw order is the multishot `rnd(multishot)` FIRST
  (throw_obj's block), then per shot the slip roll and its re-aim
  pair — a SeqRng for a slipped volley carries ALL of them.  (3) C's
  weld rule (`canletgo` refuses a cursed WIELDIED weapon before
  throwit ever rolls) means a cursed volley is unrepresentable — the
  per-shot test's stack is greased, not cursed; and a GREASED
  cloak / throwable DOES slip (C 1535's `obj->greased ||` arm — the
  `slipok = FALSE` arm is the cursed-only case).
- **Tooling notes (Dec 10, the phase C item 4 routing recovery
  round):** the dead round left the FULL implementation + the test
  re-grounding uncommitted but had ALREADY applied none of the doc
  edits — CHANGES / PLAN-INVENT / done/README / HANDOFF were all
  stale, so the recovery was: verify the tree (pytest, mypy,
  flake8, black, one mutation check), write the docs, commit.  The
  dead round's code needed no fixes: 1874 green to the digit.
  Mutation-check fact for the next round: neutering a site's routing
  to the stored `item.name` does NOT necessarily turn anything red —
  the pickup / hunger pins survive because those fixtures' stored
  names coincide with the C rendering (the dagger row IS "dagger",
  the apple's xname IS "apple"); only sites where the article /
  BUC prefix DIFFERS (the off_msg / doname pins, "an uncursed chain
  mail") carry observable pins.  A routing wave's mutation check
  must pick a site whose rendering actually changed.
- **Tooling notes (Dec 10, the phase C item 4 map-correction round):**
  (1) **A dead round's prepared handoff is a hypothesis, not a fact.**
  This round's predecessor left a complete HANDOFF update claiming the
  routing was a no-op ("every pinned test stays pinned"); verifying it
  against the C and the fixtures showed the claim FALSE (the fixtures are
  real-otyp, and C uses `xname`/`singular`/`food_xname` at most sites,
  not `doname`).  Always re-derive a dead round's central claim before
  committing to it.  (2) **Never search C with multiline regex** (a `\n`
  in the `simplegrep__grep` pattern) — every such call returns empty or an
  E-format error while burning the call budget (the predecessor spent
  ~200 calls on the pickup line and died).  Use single-line patterns and
  `rust__read_source_lines` spans (the symbol spans live in
  `nethack_index/symbols/*.json`).  (3) `filesystem__read_file` cannot
  take `head` AND `tail` together (error); use `rust__read_source_lines`
  with `context_before`/`context_after` for a span.  (4) There is no
  general Python-probe tool — `python -c` is unavailable, so the only way
  to confirm a `doname`/`xname` rendering is to write a throwaway pytest
  and run it (or read the C and the landed `test_objnam.py` table, which
  already pins "a +0 short sword", "an uncursed chain mail", etc.).
- **Tooling notes (Dec 10, the phase D encumbrance round):** (1) The
  pytest tool's `paths=` parameter failed AGAIN (the new
  `tests/test_encumbrance.py` reported "file or directory not found"
  under both `pyhack/tests/...` and a bare path) — `keyword=` remains
  the only reliable selection; a brand-new test file is only
  discoverable through the full run or its name's keyword.  (2) The
  `mypy_check__run_pytest` failure output shows the FULL repr of a
  large object in the assertion message (the Monster/World dump) —
  keep the collected-facts list small and scalar so the diagnostic is
  readable.  (3) **A plan's "turn on the gated TODO" item can name
  code that does not exist**: PLAN-INVENT D item 3's `mhitu`/`trap`
  "you cannot carry that" paths were never in the tree (grep for
  `near_capacity` in mhitu / traps: empty).  Verify a plan's claimed
  gate with a grep BEFORE hunting for the TODO.  (4) When a new gate
  feeds an existing draw-order discipline (hunger's
  `_accessory_can_burn` zero-draw rule), the gate must be added to
  BOTH the draw predicate and the branch — the first cut added only
  the branch and the overloaded hero still never drew (caught by the
  new test, fixed in the same round).
- **Tooling notes (Dec 10, the phase E gold round):** (1) The C clone
   is `NetHack/src` under the WORKSPACE root — `rust__read_source_lines`
   REJECTS `../NetHack/...` with "source path escapes allowed workspace
   root" (this cost the round one wasted batch of five reads; the old
   HANDOFF §3 text "`../NetHack/src`" is wrong for this tool and was
   corrected above).  (2) `conftest.py` lives at the PROJECT ROOT
   (`pyhack/conftest.py`), not `tests/` — grepping `tests/conftest.py`
   for `make_world` returns empty by design.  (3) The test
   `thing()` helper's `otype` is `core.types.ObjectType` (the COARSE
   enum: WAND..COIN); fine container identity (LARGE_BOX etc.) goes on
   `otyp=int(ObjType.X)` from `core.objects` — the fixtures for the
   container walks set `otyp` only (an `AttributeError: ObjectType has
   no attribute 'LARGE_BOX'` is the symptom of mixing them up).
   (4) A dead round that changed NOTHING still leaves a prepared
   handoff worth verifying — this round re-derived every C span and
   every plan claim before writing code (the previous round's findings
   all held; the `../NetHack` path claim did not).
- **Tooling notes (Dec 11, the phase-C breath round):** (1) **The
   mutation check's keyword must cover the pin that catches it** —
   `keyword=disintegration` ran three tests and the mutation survived;
   the catching test is named `..._takes_the_shield_first`.  Run the
   whole new suite's keyword.  (2) `conftest.make_hero`'s default `ac`
   is 5 and a fine-otyp fixture item DOES carry its `arm_bonus` (the
   `_wear` fixture pattern sets the fine `otyp`), so a worn mithril
   coat can push `uac` NEGATIVE — and a negative-AC hero spends
   `ac_value`'s second draw AND can never be hit by the duck arm
   (`rnd(10) < ac` is impossible).  Raise the fixture's body `ac` when
   a walk test needs a guaranteed one-draw hit.  (3) `monstseesu` /
   `monstunseesu` write only monsters that `m_can_see_u`, which reads
   the could-see matrix — a bare `make_world` has none until
   `vision_recalc(world)` runs (test_breath0's pattern; the phase-E
   `breamm` tests will need it too).  (4) `stop_occupation` needs the
   occupation generator PRIMED (`run_occupation` once, or any path
   that runs the prime point) before it can throw into its suspension
   point — a meal started with `eat_food` and never ticked raises
   `OccupationStopped` out of `stop_occupation` (the exception leaks;
   test_mthrowu's meal test primes the same way).  (5) The C walk
   steps from the NEXT square (4845), so a beam fired from a monster's
   own square never hits that monster on the way out — but the port's
   `monster_at` scans the actor map INCLUDING the hero, so `dobuzz`
   now skips the hero's id explicitly on the monster branch (C's
   `m_at` never returns the hero).
- **Tooling notes (Dec 11, the phase-D breath round):** (1) **The
   range accounting of a bouncing walk must be derived from the walk,
   not guessed** — this round's first three test drafts miscounted the
   `--range` positions (the port decrements at the TOP of the loop,
   C's `while (range-- > 0)`; the bounce spends one MORE at 5020 even
   when the line is suppressed; a hit costs 2).  When the walk shape
   is in dispute, write the generous budget, let it pass, then tighten
   it to the exact draw count (the IndexError tripwire confirms the
   budget).  (2) **A re-grounded pin's docstring may already describe
   C's behaviour the port didn't implement** (`test_spells.py`'s stone
   pin: its docstring spelled out C's bounce-back for two rounds while
   the test pinned the port's stop) — re-read a stale pin's docstring
   against the code before re-grounding; the C facts may already be
   recorded.  (3) The observed double-hero-hit in the re-grounded
   stone pin is C's `u_at && range >= 0` (4971) PER-SQUARE test
   (the carry-through re-steps the hero's square) — pin the OBSERVED
   shape with a comment, don't "fix" the walk to a guessed shape;
   the `>= 0` guard is load-bearing.
- **Tooling notes (Dec 11, the phase-E breath round):** (1) **The
   `m_lined_up` gate reads `clear_path`, which needs the vision
   matrix** — a bare `make_world` has `viz_clear` all-False and the
   gate FAILS (the breath never fires, and the first draw is the
   `rn2(3)` gate, so the failure looks like a bad preset).  Every
   test that expects a ranged attack to FIRE runs `vision_recalc`
   first (the test_breath0 pattern).  This cost the round its first
   six red tests — the diagnostic (`tests/test_dbg_breathe.py.bak`,
   retired) settled it in two runs.  (2) **The breath's draw order
   is: gate `rn2(3)` -> beam range `rn1(7,7)` -> per-square
   `zap_hit` -> damage dice -> cooldown gate `rn2(3)` -> `8 +
   rn2(18)`** — the gate die is spent ONLY when the cooldown is free
   (C 1117's short-circuit), and the cooldown's `rn2(3)` (1131) is a
   SECOND draw after the beam.  Write the budget per position.
   (3) **The `step` PHASE FOUR arm must END the turn after
   `mattacku` UNCONDITIONALLY** — the breath applies its events
   inside `breamm` (decision 5) and returns an EMPTY list to
   `mattacku`, so an `if attack:` gate lets the monster walk after
   breathing (C's PHASE FOUR is the monster turn's LAST phase -- a
   monster that attacks does not move).  (4) **A registry pin can go
   stale when a later phase fills the registry**: `test_breatha.py`'s
   "DISINTEGRATE not in ZAP_EFFECTS" was true in phase B and false
   after phase E's monster-victim arm — re-ground it with the C span
   (zhitm 4329-4352), never silently.
- **Tooling notes (Dec 11, the pickup phase-A round):** (1) **No test
   module may import a sibling test module** — `from
   tests.test_pickup import _dagger` made mypy fail with "Source file
   found twice under different module names" (tests/ has no
   `__init__.py`, so each file maps under two names).  Inline the two
   fixture helpers in the new file (the pattern the whole suite already
   follows — grep `^from test_` in tests/: empty).  (2) The discovered
   name of a scroll is its per-game LABEL ("scroll labeled HACKEM
   MUCHE"), read through `world.obj_tables.descr_of(otyp)` — observe_object
   marks the type ENCOUNTERED, not name-known, so the type name does NOT
   appear until makeknown; pin the label, don't guess the type name.
   (3) The `_dagger` fixture pre-sets `dknown=True` — a blind / not-yet-
   seen pin must reset `it.dknown = False` in the fixture first.  (4)
   `filesystem__write_file` overwrote a hand-edited file twice this
   round because the draft was written before the design settled
   (a stray `__import__` hack, a nonsense swallow message) — draft the
   FINAL shape, or use `edit_file` on the existing module.
- **Tooling notes (Dec 10, the phase-0 breath round):** (1) The
   prepared handoff's audit was almost entirely correct, but one
   anchor it implied did not exist: **`PM_BABY_GRAY_DRAGON` was not
   in `mondata_data.py`** (the `resists_magm` baby-gray-dragon arm
   needed it) — grep the anchor table before assuming a PM_ constant
   is importable, the same discipline as the `PM_CLERIC` lesson.  (2)
   The `MR` IntFlag is exported by `core.monst` but was NOT in
   `mondata.py`'s import block — add it there when porting the
   `resists_*` queries (the import list is long; edit, don't guess).
   (3) `props.has_property` takes `(world, mon, prop)` — a
   choke-point helper that needs the hero's props must thread `world`
   through; `rules.resists`' new third parameter is the established
   shape (optional, defaulted None, passed by the choke points that
   can hit the hero).  (4) `conftest.make_monster` requires hp /
   max_hp / ac for a kind with no MONSTER_STATS row (the fire
   elemental fixture passes them explicitly).  (5) The mutation-check
   discipline paid off again: neutering the `resists` mdata gate with
   `if False and ...` turned exactly the fire-elemental test red and
   nothing else — the four-boolean fallback tests are genuinely
   `mdata is None` fixtures, so the two halves are independently
   pinned.
- **Tooling note (the phase-D `#loot` round):** the pytest tool's
   `paths` parameter failed with "file or directory not found" for a
   test file that had just been written (while normal discovery and
   `keyword=` saw it fine — the runner container's file sync lags the
   workspace for brand-new files).  When a freshly-written test file
   "does not exist" to the pytest tool, run it through the whole
   suite's `keyword=` filter instead of `paths`; the file appears on
   the next full run.
- **Tooling notes (Dec 11, the phase-E `look_here` round):** (1) The
   pytest tool's `paths` parameter failed AGAIN for the brand-new
   `tests/test_pickup_look.py` (the phase-D note's rule held: `keyword=`
   worked, the full run saw it).  (2) **`filesystem__append_file`
   PAIRED WITH NOTHING still leaked its own tool markup into the file**
   (the appended content ended up with a stray `</parameter>` / `<path>`
   tail) — the ADDITIONAL_INFO rule is broader than "don't pair it with
   another call": a trailing-newline append to a file whose last line
   has NO newline can confuse the writer.  Use `edit_file` to fix the
   tail (match the leaked text exactly as the diff shows it, markup
   and all) and end files with a newline through `write_file` or a
   whole-file edit.  (3) **C's look_here arms read in C's display
   order, and the engraving read is NOT always first**: the no-object
   tail reads the engraving BEFORE the "no objects" line (4293 before
   4294), the listing arm reads it AFTER the menu (4364).  When a C
   arm interleaves a window flush with pline calls, port the ORDER as
   written — the first draft got the no-object tail backwards (the
   test caught it).  (4) The discovered-form pins: a dknown scroll's
   doname is "an uncursed scroll labeled <label>" (the BUC prefix +
   the o_init description shuffle's label) — pin through
   `world.obj_tables.descr_of(otyp)` (the phase-A round's rule held;
   the first draft's "a scroll of teleportation" guess was wrong).
- **Tooling notes (Dec 11, the phase-F autopickup round):** (1) The
   pytest tool's `paths` parameter failed for the brand-new
   `tests/test_pickup_autopick.py` (the phase-D / phase-E rule held:
   `keyword=` worked, the full run saw it).  (2) **`filesystem__append_file`
   leaked its own markup AGAIN even as a bare trailing-newline append**
   (the phase-E note's rule was right: do NOT use `append_file` on a
   file whose last line lacks a newline — repair with `edit_file`
   matching the leaked `</parameter>` / `<path>` tail exactly, then
   end the file through `write_file`).  (3) **A hand-built fixture
   item with `oclass == 0` rides autopickup**: C's
   `strchr(otypes, def_oc_syms[0].sym)` matches the NUL placeholder
   (C's `\0`), so `"$" in ""`-style glyph matching accepts it — the
   port's `class_glyph` returns `""` for the placeholder and
   `"" in "$"` is True.  C's floor objects ALWAYS carry a real class
   (mksobj sets it), so the FIXTURE is the bug: give hand-built floor
   items their real `oclass` (test_stairs.py's armor fixture was the
   one re-grounded pin).  (4) The stair-landing test's level-2 map
   needs a STAIRS tile with `stair_dir == STAIR_UP` (goto_level looks
   for the staircase leading BACK) and the planted gold needs
   `lev = 2` (`items_at` filters by level).  (5) The mutation check on
   the selection gate turned 6 pins across 3 FILES (the glyph match is
   load-bearing in test_pickup_look.py and test_stairs.py too) — a
   gate shared by several subsystems mutates into more than its own
   suite.
- **Tooling notes (Dec 11, the phase-G selection round):** (1) The
   pytest `paths` quirk held this round too — only the no-paths
   whole-suite run was used (the keyword filter worked for the
   targeted re-runs).  (2) **A keyword-filtered pytest run DESELECTS
   most of the suite — a fixture bug in a new test can hide behind
   it**: the keyword run passed 9/9 while the full suite found 5 red
   pins in the same new block (the glyph table's '=' is RING not
   WAND, the class_letters walk order, a duplicate `oclass=` kwarg).
   Always finish with the whole-suite run before declaring a round
   green.  (3) A docstring that ENDS in a quoted C line collides
   with the closing `"""` (two syntax errors this round — check the
   closing quote when a docstring's last words are in quotes).  (4)
   A `NamedTuple` field may not be named `count` (it shadows the
   tuple method — mypy catches it; the house fix is `quan`).  (5)
   The `typed()` fixture convention (hand-built over the real
   OBJECTS rows) belongs in test_stacking.py's header; this round
   copied it into test_invent.py's phase-G block with a `kw.pop(
   "oclass")` guard so a stray `oclass=` kwarg cannot collide.
- **Tooling notes (Dec 11, the phase-C detect round):** (1) The
   pytest `paths` quirk held AGAIN for the brand-new
   `tests/test_detect_find.py` (the phase-D / -E / -F / -G rule: the
   `keyword=` filter and the no-paths full run see it, `paths=` does
   not).  (2) **A step()-level test must budget the WHOLE turn's
   draws, not just the new gate's**: the per-turn upkeep (the hunger
   tick's metabolism + accessory dies), the new hook's own draws and
   the monster phase's walk shuffle ALL pop from the same SeqRng —
   the first drafts of the restrap / autosearch step tests failed
   with `IndexError: pop from empty list` until every draw of the
   turn was preset (the `_TurnRng` helper carries a `shuffle` the
   base `SeqRng` lacks — the random-walk fallback calls it).  (3)
   **`vision.can_see` is the IN_SIGHT bit, and the port withholds it
   from a blind hero** — but `m_can_see_u` reads COULD_SEE, which a
   blind hero still gets: the "unwatched" fixture is a WALL between
   hero and monster (C's cansee is line-of-sight), not a blinded hero
   (the first draft's blind-hero fixture made `m_can_see_u` True and
   the restrap gate refused).  (4) C reaches `restrap` ONLY from the
   `is_hider` gate (mon.c 1291) — a M1_CONCEAL (hides_under) monster
   like the cave spider never re-hides through it; the step-level
   hider tests need an M1_HIDE kind (the rock piercer).  (5) A
   hand-built FOOD item needs its real `oclass` (7) for `eat_food`'s
   edibility gate (the phase-F autopickup round's oclass lesson,
   again).  (6) `mfind0`'s C result triple ports as
   `(events, mfres)` — C prints its own lines, and the port's
   producer convention needs them out as events; the dosearch0 call
   site appends them and keeps C's early-return discipline.
- **Tooling notes (Dec 11, the gold-throw round):** (1) The pytest
    `paths` quirk did NOT recur this round — the brand-new
    `tests/test_throw_gold.py` was seen by the `keyword=` filter from
    the first run (the phase-D..-G rule's exception; the no-paths
    full run saw it too).  (2) **`make_monster(kind=...)` needs a
    kind with a MONSTER_STATS row** — a fixture kind like "Leprechaun"
    / "Soldier" has no row, so `Monster(**stats)` raises on the
    missing hp / max_hp / ac; the house fix is `make_monster(kind=
    "goblin", name=<display name>, ...)` (the goblin row supplies the
    vitals, the name overrides the display).  (3) **C's pline_The
    lines read LITERAL strings, not the flyer's doname** — the first
    draft rendered throw_gold's ceiling / floor lines through
    `_doname2` and the test caught it ("The 10 gold pieces hits the
    ceiling" vs C's "The gold hits the ceiling"); when C's pline
    carries a fixed word, port the fixed word.  (4) **A bare test
    world has no vision matrix** — `display.mon_visible` /
    `vision.can_see` answer False everywhere, so a canseemon-gated
    line never prints; the mthrowu no-vision-gating rule applies
    (read the HERO's own `is_blind` instead, or build the fixture's
    sight).  (5) The ghitm hand-off returns `(caught, events)` and
    the caller must append the events BEFORE the caught check — the
    miss / harmless-hit lines ride the FALSE arm, and dropping them
    silently emptied every miss test (the first draft did).
- **Tooling notes (Dec 12, the monster-object-seeking round):**
  (1) **A step-level fixture's sight needs `vision_recalc` FIRST and
  then the `viz_clear` bits forced** — the `m_cansee` / `clear_path`
  gate of `m_search_items` reads `viz_clear`, which `vision_recalc`
  on a bare test map leaves all-False (the breath round's lesson,
  re-confirmed); the `_fill_sight` helper of `tests/test_monmove.py`
  is the pattern.  (2) **A new step hook perturbs the pinned demo
  draw streams unless flat-stat monsters (no `mdata`) skip it** —
  the wall-wander test's first red pin was the random-walk path
  spending one extra `choice`; the whole-suite run caught what the
  keyword runs missed (the standing lesson, again).  (3) The pytest
  `paths` quirk did NOT recur (the brand-new test file was seen by
  the `keyword=` filter from the first run).  (4) `make_monster`'s
  vitals rule holds for table-row kinds too: a kind with no
  MONSTER_STATS row ("orc", "lizard", "soldier", "shopkeeper") needs
  hp / max_hp / ac passed explicitly (the test_monmove `_mon`
  helper derives them from the table row).
- **Tooling notes (Dec 13, the mon-vs-mon combat round):**
  (1) **The pytest runner served a STALE copy of a just-edited test
  file for THREE consecutive runs** (the `id=` kwarg fix in the
  `_mon` helper never took effect; the tracebacks kept showing the
  pre-edit lookups) — a `filesystem__move_file` RENAME of the test
  file forced a fresh load and the next run saw the edits.  When a
  test edit "does not take", rename the file (or touch it) before
  doubting the fix.  (2) **The runner does NOT discover `*.bak` files**
  (a `keyword=` run on a throwaway `.py.bak` returned exit 5, no
  tests) — the diagnostic must carry a `test_*.py` name DURING the
  round and be moved to `.trash` (or renamed `.bak`) BEFORE the
  final whole-suite run.  (3) **A dead round's untracked file can be
  MID-REFACTOR, not broken**: the recovered `core/mhitm.py` had 14
  mypy errors (a wrong return annotation on the tuple-returning
  `mattackm`, an unported `PM_GRID_BUG` constant, mid-edit import
  placement) but the DESIGN was sound — the recovery was a full-file
  rewrite against the C spans, not a patch.  Check `git status`
  first, read the whole file, then decide patch-vs-rewrite.  (4)
  **C's passivemm scan direction is the FIRST AT_NONE slot** (the
  passive lives in a NONE-aatyp row; the all-zero NO_ATK filler
  reads as no passive) — the inverted scan (first NON-none) silently
  ate every passive in the first test draft; the direct-call
  diagnostic (`_passivemm(w, magr, mdef, ...)` with the PASSIVE row
  on `mdef`) settled it in one run.
  (6) **An end-of-turn hook perturbs EVERY step-level tripwire that
  carries a typed monster** (Wave 63's lesson, the speed round): the
  refill added one rn2(12) die per typed monster at the END of the
  turn and ~15 pins across 8 files (the empty-SeqRng tripwires of
  test_demo / test_mhitu / test_uhitm / test_throw / test_breathe /
  test_breath0 / test_detect / test_detect_find) went red at once —
  when adding a turn-tail hook, grep the suites for `step(w,` +
  `SeqRng(` and re-ground the budgets in the SAME wave (the fixes are
  mechanical — one trailing die — but they only surface on the
  whole-suite run; the keyword runs hide them).
  (7) The confused-selection die budget for a specific target square:
  dice `0, 0, 1, 1, ...` select
  the SECOND candidate (the first always selects via rn2(1), the
  second replaces via rn2(2) == 0, the third does not via rn2(3) >=
  1) — write the candidate ORDER (x outer, y inner) out before
  pinning the landing square (the standing lesson, again).

- **Tooling notes (Dec 13, the full-mmove round):** (1) **Derive the
  selection geometry from the C scan order BEFORE writing the
  expectation** — this round's first test drafts mis-derived the
  landing square three times (the port's mfndpos loops `for nx ... /
  for ny` over (x, y) tuples, so the scan order is x outer, y inner;
  the first candidate of (8, 4) is (7, 3), and the nearer arm keeps
  replacing while a candidate beats the RUNNING best, not the own
  square).  Write the C disjunction out on paper (or the debug
  script) before pinning a landing square.  (2) **The confused
  `!rn2(++chcnt)` draws on EVERY candidate** (the pre-increment is at
  draw time; C's `||` short-circuit only stops the LATER disjuncts)
  -- a SeqRng for a confused monster carries one die per candidate,
  not one per turn.  (3) **A door-message test needs `vision_recalc`
  AFTER `_fill_sight`** -- the helper forces `viz_clear` after the
  array was computed, so the hero's IN_SIGHT bits (the `canseeit`
  gate) are stale until a second `vision_recalc` runs (the
  `_fill_sight` + `vision_recalc` pair is the pattern).  (4) The
  pytest `paths` quirk did NOT recur; the `keyword=mmove` filter saw
  the new block from the first run.  (5) **A flat-stat monster (no
  `mdata`) must keep the pre-mmove greedy step** -- routing it
  through `mmove` (which refuses flat monsters) would strand every
  demo-monster turn (the wave-60 lesson, re-confirmed from the other
  side).  (6) `filesystem__edit_file`'s oldText must match the file
  EXACTLY -- two edits this round cost a round-trip each on a
  one-word drift ("short-circuits" vs "short-circits"); copy the
  tool's "closest text" echo when it misses.

- **Tooling notes (Dec 13, the monster-target special-attack round,
  Wave 64):** (1) **An `is None` test on an `Optional` parameter
  does NOT narrow inside a conditional expression for mypy** --
  `m_lined_up_mon(world, mon, mtarg)` still saw `Monster | None`
  after `if utarget:` where `utarget = mtarg is None`; the house fix
  is a narrowed local (`tgt = mtarg if mtarg is not None else
  world.hero`), not an `assert`.  (2) **A gate shared by two tests
  can be MASKED in a mutation check**: the first cut of the engulf
  size-gate mutation SURVIVED because the trapped-gate test's
  defender (the gray dragon, MZ_HUGE) passed the size gate too --
  each gate's pin needs a defender the OTHER gate does not refuse
  (the fix: the size-gate test uses the lurker above, MZ_HUGE but
  stuck-free).  When two gates guard the same function, re-run the
  mutation with BOTH fixtures in mind.  (3) `_msgs` returns FULL
  lines -- a substring assertion like `"misses it." in msgs` checks
  list MEMBERSHIP, not containment; assert the full line ("the
  Trapper misses it.").  (4) C 322-325's pre-loop wake fires for a
  confused OR helpless defender -- a test that wants a status to
  SURVIVE to a gate inside the loop must pick a status the pre-loop
  does not clear (blind, not sleep).

- **Tooling notes (Dec 13, the AT_WEAP wield round, Wave 65):**
  (1) **The previous reconnaissance round died with ZERO code
  written** (the tool-call budget burned on re-issued greps) — the
  recovery round re-derived nothing: the prepared design in its
  "Plan for the next round" section held to the letter (every anchor
  verified, every gate located) and the implementation took a handful
  of edits.  When a dead round leaves a complete design, IMPLEMENT it
  first and verify only as the compiler / tests force.  (2) `S_BALROG`
  does NOT exist as a monster class -- a balrog's `mlet` is `S_DEMON`;
  the row lookup is `mondata_data.PM_BALROG` (the standing PM-names
  lesson, a THIRD instance: PM_CLERIC, PM_GRID_BUG, PM_BALROG).  (3)
  `Item.otype` is the COARSE `core.types.ObjectType` enum (not an
  int) -- a hand-built fixture passing `otype=0` fails mypy; use
  `ObjectType.WEAPON` (the standing phase-E fixture lesson).  (4) The
  `ObjType[...]` enum-name lookup needs SPACES replaced too
  ("two-handed sword" -> TWO_HANDED_SWORD), not just dashes.  (5)
  The bimanual-gate mutation check needed a NEW pin (the kobold
  test): the existing giant / orc / wererat fixtures all pass the
  gate legitimately -- a gate whose every fixture is on the same side
  of it mutates invisibly (the Wave-64 masked-gate lesson, re-run).

- **Tooling notes (Dec 13, the `ohitmon` wave, Wave 66):**
  (1) **A mutation check on a LOOP BREAK can survive a masked
  GEOMETRY**: the first cut of the ohitmon-stop mutation SURVIVED the
  whole suite because every hit fixture placed the monster exactly at
  the END of the range (remaining hits 0 at the monster's square), so
  the fall-through landing dropped the missile at the SAME square with
  or without the break.  The break is only observable when the hit
  lands with range LEFT (the re-grounded pins throw at range 3, the
  monster one square short of the end).  When a mutation on a break /
  continue survives, check whether the fixture's geometry makes the
  two paths indistinguishable BEFORE concluding the pin is missing.
  (2) **The pytest runner serves a STALE copy of a just-edited CORE
  module** (the Dec 13 test-file lesson, re-run on the other side):
  the mutation survived two consecutive runs because the runner's
  `/work/core/mthrowu.py` lagged the edit; an `inspect.getsource`
  diagnostic inside the test run proved WHICH copy was loaded (the
  mutation WAS in the loaded source on the third try -- the first two
  runs were stale).  When a mutation check "survives", dump
  `inspect.getsource` of the mutated function INSIDE a throwaway test
  before re-editing -- it settles stale-vs-real in one run.  The
  `filesystem__move_file` RENAME trick (move the module away and
  back) also forces a fresh load.
  (3) **A C global that its only readers gate on an unset value is
  DEAD, not unported**: C's `gm.mtarget` / `gm.marcher` are set only
  by the HERO's throwing path; every monster-target caller leaves
  them NULL, so ohitmon's m_lev bonus (344-346) and the
  `verbose && !gm.mtarget` message arms (354 / 399 / 429 / 435 / 440
  / 455) never fire for a monster missile -- the port reads them as
  named dead arms, not missing state.  The same shape as the
  `shotlimit` value rule (§4): a global whose value is always the
  default is a constant.
  (4) **C's `forcehit` die (mthrowu.c 798) is spent on EVERY walked
  square but its ONLY reader is the IRONBARS arm of MT_FLIGHTCHECK**
  (562-566) -- and no generator makes IRONBARS (§5.10).  Spending it
  would shift every pinned draw stream for a dead value: the named
  skip is the fidelity-preserving choice (documented at the call
  site), the opposite of the usual "spend the die at C's call site"
  rule -- the rule's premise is that the value is READ.

- **Tooling notes (Dec 13, the stoning-heads wave, Wave 67):**
  (1) **The stoning heads read the DEFENDER's row and stone the
  ATTACKER** (`touch_petrifies(pd)` at mhitm.c 1032 / 224, then
  `monstone(magr)`) -- a test fixture that puts the petrifying monster
  in the ATTACKER slot pins nothing (the head never fires); the
  petrifying monster must be the DEFENDER.  The first draft of the
  mdamagem pin had the roles backwards and burned three runs.
  (2) **The statue paths need a reservoir-shaped rng, never a bare
  `SeqRng`**: `mkcorpstat` -> `mksobj`'s STATUE fixup runs
  `rndmonnum_adj`'s weighted reservoir (one `rn2` per eligible
  species, ~300 draws) plus a possible gender draw BEFORE the caller
  overrides `corpsenm` -- C draws the same (mkobj.c 1200-1223).  The
  house pattern is a `_StatRng` test class: the presets ride the
  `randint` draws, the reservoir tail answers `rn2(n) = 0` (the last
  eligible species wins; the corpsenm is overridden either way, so the
  SHAPE is all the pin reads).  Both test files now carry one.
  (3) **A masked-gate mutation on the mdisplacem glove gate needed a
  NEW unmasking pin** (the Wave-64 / Wave-65 lesson, a third
  instance): the displacer beast's OWN row is a petrifier, so both
  mdisplacem stoning fixtures shared the `touch_petrifies(pd)` gate
  and the glove-gate mutation survived -- the unmasking pin is a
  petrifying ATTACKER against a PLAIN defender (the cockatrice
  displacing a goblin: the head must NOT fire).
  (4) **The `misc_worn_check` worn-slot cache reads as the
  `which_armor` scan over the pack** (the wielded weapon ORs into
  W_ARMG, C 1039-1040) -- the port builds the worn mask from four
  `which_armor` queries; C's cache is the same bits, recomputed.

- **Tooling notes (Dec 13, the trap-knowledge wave, Wave 69):**
  (1) **The stale-runner lesson held a THIRD time** (the learn-arm
  mutation survived two consecutive runs until the rename-away-and-back
  of `core/traps.py` forced a fresh load) — when a mutation survives,
  rename the CORE module before doubting the pin, every time.  (2) **A
  fixture kind's flag bits are C facts — verify them in the TABLE,
  not from memory**: the first draft used the floating eye as the
  `!haseyes` skip and it LEARNED (M1_NOEYES is a separate flag from
  eyecount; the eye's flag is clear).  Before pinning a flag-gated
  skip, grep the kind's `mflags1` row in `monst_data.py` (or the C
  monsters.h row) — the acid blob (M1_MINDLESS) was the correct
  mindless skip.  (3) The bat's mcansee is blindsight in C (vision.c's
  bat arm); the port's `m_can_see` has no bat arm, so a bat watcher
  learns NOTHING where C's would — pinned as observed, a named
  divergence, not a bug to fix until the bat-sight machinery lands.

- **Tooling notes (Dec 13, the scroll-of-taming wave, Wave 68):**
  (1) **The pytest runner served a STALE copy of a just-mutated CORE
  module AGAIN** (the Wave-67 lesson, second instance on the core
  side): the structure-gate mutation (`if False and (...)`) survived
  two consecutive runs; the rename-away-and-back (`move_file` to a
  `.bak` and back) forced a fresh load and the mutation turned its
  two pins red on the third run.  When a mutation survives, rename the
  module before doubting the pin.  (2) **A frozen table row is a
  `dataclasses.replace` target, not a fixture argument**: the
  sleep-resist and covetous pins override `PerMonst`'s frozen fields
  (`mresists` / `mflags3`) through `replace(row, field=...)` -- the
  `PerMonst` dataclass is frozen, so in-place mutation raises; the
  gray dragon row carries NO MR_SLEEP, so a "resister" fixture MUST
  override it (the C row is the ground truth, the test adapts).  (3)
  **C's `is_human` is the M2_HUMAN FLAG, not the S_HUMAN class**
  (mondata.h 101) -- in 5.0's monsters.h only the true humans (human /
  priest / soldier / watchman / wererat) carry it; the orc / kobold
  rows carry M2_ORC and TAME through the taming scroll.  The first
  draft's "orc is refused" expectation was wrong against C AND the
  port's table; the C re-read settled it (the standing fidelity
  lesson, the test-side instance).

- **Tooling notes (Dec 13, the meat-system wave, Wave 70):**
  (1) **The stale-runner lesson held a FOURTH time, in its most
  deceptive shape**: the round spent four diagnostic runs chasing a
  phantom `obj_resists` INVERSION (the runner's copy answering
  `True` at preset 0 where the workspace source reads
  `chance < ochance` = False).  The `inspect.getsource` + `dis`
  probe INSIDE the test settled it in one run — the loaded bytecode
  matched the workspace file all along; the first "inversion"
  reading was the STALE copy, and the rename-away-and-back of
  `core/mkobj.py` forced the fresh load.  When a port function's
  behaviour contradicts its source, probe the LOADED code object
  (`dis.dis(f)` inside a throwaway test) BEFORE believing either
  side.  (2) **A throwaway diagnostic that must PRINT facts has to
  FAIL carrying them** (`assert not facts, str(facts)` — the pytest
  tool shows no stdout); keep the facts list small and scalar (the
  tool truncates long assert messages).  (3) **`SeqRng` has no `rn1`
  / `shuffle`**: the mksobj(ROCK) tail and the step-level random walk
  need a counting stand-in (the `_RockRng` / `_WalkRng` patterns in
  `tests/test_meat.py` — every roll answers 0, the methods are counted
  so an unexpected call is loud).  (4) **The step-level tick test must
  drive the REAL `step()`** (the mon_regen digest tick sits in the
  monster loop of `step()`, not in `_monster_turn` — the first draft
  called `_monster_turn` directly and the counter never moved); the
  per-turn upkeep (the refill's `rn2(12)` per typed monster) draws
  from the SAME rng, so the step-level rng carries everything.
  (5) **C's m_consume_obj heal reads `objects[otyp].oc_weight` — the
  UNIT weight from the TABLE row, not the stack's `owt`** (a long
  sword heals 40 per unit; a corpse row weighs 0, so eating a corpse
  heals nothing).  The port reads `OBJECTS[otyp].weight` at the heal
  site and `mkobj.weight` at the `meating` site (C's `owt` is the
  stack weight there) — the two C fields are DIFFERENT; do not
  conflate them.  (6) **The port's "rock" row is a GEM-class row**
  (objects_data 3963 — C's ROCK row is too; the ROCK_CLASS objects are
  the boulder / statue kinds) — a ROCK_CLASS-gated arm needs the
  fixture to set `oclass` by hand or use the boulder row.

- **Tooling notes (Dec 13, the mintrap-head wave, Wave 72):**
  (1) **The stale-runner lesson held a FIFTH time, and the rename
  dance did NOT save it this time**: the keyword run and the full
  run disagreed for three consecutive runs (the keyword saw the
  edited test, the full run kept the pre-edit copy; renaming the test
  file changed nothing).  The reliable escape is to keep the SOURCE
  of the disagreement stable and re-run until the two views agree —
  or better, settle the dispute from the C / the code and pin the
  OBSERVED shape (this round's `stuck == 1` expectation was right all
  along; the runner was simply serving an older copy).
  (2) **The first draft of a refactor that moves a branch across a
  roll changes the DRAW BUDGET**: moving `check_traps`'s magical-trap
  arm into the shared `_trigger_trap` helper put it AFTER the 30% roll
  (the wave-59 order is the arm BEFORE the roll — no roll die for a
  magical trap); 5 pins went red at once (the empty-SeqRng tripwires).
  When refactoring a trigger path, re-check which side of every die
  each branch sits on.
  (3) **C's mintrap head has NO trigger roll** — the trap already
  holds the monster (`mtrapped`); the port's 30% stand-in is the
  head's ONLY die, and a miss must leave the un-triggered trap alone
  (the C escape-lottery miss shape).  The first draft triggered
  unconditionally and the "escape" test died as MMOVE_DIED (the port's
  pit effect deals real damage to a full-hp fixture monster).
  (4) **A counter's only writer/reader set is a fact to pin before
  writing the expectation**: the port's `stuck` ticks ONLY in the
  step's mon_regen arm — `mmove` never decrements it, so a direct
  `mmove` call leaves the counter at 1 (the itsstuck gate reads it
  live).  The first draft expected the walk to tick it (it doesn't).

- **Tooling notes (Dec 13, the pet-move wave, Wave 73):**
  (1) **C's enum constants must be read from the header, not
  guessed**: the first draft gave the `dogfood_types` ranking
  `UNDEF = -1` (mextra.h 161-170 says UNDEF = 6, BELOW TABU = 7) --
  the wrong ranking made a TABU item the goal in `dog_goal`'s scan.
  When porting a C enum, read the `include/*.h` block; the C's
  `gg.gtyp = UNDEF` "no goal yet" init + the `otyp > gg.gtyp || otyp
  == UNDEF` skip only work with C's ordering.
  (2) **C's `IS_ROOM(typ)` is the TERRAIN test `(typ) >= ROOM`
  (rm.h 126), NOT the `roomno` field** -- the first draft read
  `tile.roomno != NO_ROOM` and the test's all-floor fixture (no rooms)
  spent an `rn2(4)` draw the C never spends on a ROOM tile.  Read the
  macro's definition, not the field that sounds like it.
  (3) **The port's `M1.OMNIVORE` IS `CARNIVORE | HERBIVORE`
  (monst_defs 475)** -- the first draft's test expected an omnivore
  (the human row) to FAIL C's 1035 carnivore/herbivore gate; the C's
  own flag algebra says an omnivore is BOTH.  Check the port's flag
  algebra before writing a flag-gated expectation.
  (4) **A selection loop with per-candidate draws is brittle to pin
  by hand** -- the dogmove loop's `rn2(3)` / `rn2(12)` / `rn2(++chcnt)`
  pair spent a different number of dice per candidate depending on the
  geometry, and three test drafts miscounted it.  The `_WalkRng`
  helper (the test_meat `_RockRng` pattern -- every draw at its
  MAXIMUM, so `rn2(40)` avoids the trap and `rn2(12)` rejects a farther
  candidate) pins the loop deterministically; write the helper when a
  loop's draw count depends on the scan geometry.
  (5) **`simplegrep__grep` returns EMPTY for a pattern that spans a
  line break or matches a header it cannot see** -- the C's macro
  definitions (`carnivorous`, `perceives`, `IS_ROOM`) live in
  `NetHack/include/*.h`, NOT in `NetHack/src/`; grepping `src/` for
  them returns empty (the standing empty-result lesson, re-confirmed).
  Grep the `include/` tree for macros.
- **Tooling notes (Dec 14, the covetous round):** (1) **The pytest
  tool truncates the TAIL of a long assert-message list** — put the
  important facts FIRST when collecting diagnostics (a
  `facts.insert(0, ...)` pattern); this cost the dead round ~8
  diagnostic runs.  (2) **`PerMonst` carries `pmnames`, not `name`**;
  the `PM_NAMES.index()` lookup needs the EXACT display name —
  `"Wizard of Yendor"` (capitals, as recorded in PM_NAMES); the
  lowercase form raises ValueError.  (3) **`ObjType` (the coarse enum,
  core.types) has no COIN member**; the fine class lives in
  `core.objects.ObjClass` (`COIN` = 12, objects_defs 103).  (4) The
  runner served STALE copies of a just-edited `core/monmove.py` for
  several runs (the standing stale-runner lesson — a test-file rename
  forces a fresh load; for a CORE module, rewriting the test file
  alongside it eventually shook it loose).  (5) **The conftest
  `make_monster` default `lev` is 0 while `_world` sets `w.lev = 1`** —
  a lev-0 monster is INVISIBLE to `monster_at` (the lev filter); the
  fixture must `kw.setdefault("lev", 1)` (the test_covetous `_mon`
  helper).  (6) **The port's `monster_at` returns the FIRST actor match
  INCLUDING the hero** — a hero sharing the goal square SHADOWS the
  monster there; move the hero out of the fixture's interest squares
  (C's `m_at` never holds the player — the standing filter lesson,
  now biting through the fixtures themselves).

- **Tooling notes (Dec 14, the shk/gd/pri round, Wave 75):**
  (1) **`conftest.SeqRng` has NO `rn1`** (only randint / choice / rn2)
  — a function that draws `rn1(3, -1)` (pri_move's altar mill) needs a
  local rng stand-in (this round's `_MillRng`: rn1 fixed, rn2 0,
  `randint` pops an `extra` list for the mattacku dice).
  (2) **A fixture that sets `eshk.shk` to the keeper's CURRENT pos
  makes a displaced keeper "at home"** — the rest rule (4998-5001)
  then returns 0 and the walk-home test fails with z=0; the displaced
  fixture must pass `home=` separately (the `_keeper(pos=, home=)`
  shape).  A diagnostic that FAILS carrying the facts settled both
  round mysteries in one run (the standing rule, again).
  (3) **mattacku's AT_WEAP slots take the melee hit test ONLY at
  range2 false** — a hero 2 squares away routes the attacks to thrwmu
  (kitless monster: NO draws, NO damage, the attack "succeeds" with
  zero events).  An attack-head test must put the hero ADJACENT and
  budget per-slot: to-hit `rnd(20 + i)` THEN d(damn, damd) per hit.
  (4) **The mfndpos scan order is x outer / y inner** — from (8, 4)
  the candidates run (7,3) (7,4) (7,5) (8,3) (8,5) (9,3) (9,4) (9,5):
  the FIRST nearer square toward (8,6) is (9,4) but the BEST running
  square ends at (8,5) (the nearer rule keeps the best, not the
  first); the all-zero confused draw selects the LAST candidate
  (9,5).  Write the expectation from the scan order, not the geometry
  intuition (the standing per-candidate-draw lesson).

- **Tooling notes (Dec 14, the tengu teleport round, Wave 76):**
  (1) **A direct `mmove` call spends NO movement-refill die** — the
  refill (`mcalcmove`'s `rn2(12)`) runs at the TAIL of `step()`
  (`refill_movement`), not inside `mmove`; the first test drafts
  budgeted one extra die per mmove call and every draw pin was off by
  one (the standing "budget the whole turn" lesson reads the CALL
  SHAPE: a `_monster_turn` / `mmove` direct call has no refill).
  (2) **A gate whose neutered path lands on the SAME behaviour as
  the gated-off path is UNPINNABLE**: the `mcan` disjunct of C 1843
  falls through to the generic walk, which is exactly what a
  cancelled tengu does anyway — the mutation survived (documented,
  not a missing pin; the walk's own pins cover the fall-through).
  Before writing a gate pin, ask what the gate-OFF path does: if it
  is observably identical, the pin would test the walk, not the gate.
  (3) C's `rloc` 50-draw phase draws `rn2(COLNO - 1)` for x (the
  1..COLNO-1 range) but a plain `rn2(ROWNO)` for y — the port's
  `rn2(width - 1) + 1` / `rn2(height)` keeps the asymmetry (a preset
  of 0 for x lands on column 1, never 0).

- **Tooling notes (Dec 14, the pet-hunger round, Wave 78):**
  (1) **A hungrytime-0 fixture is a STARVING pet once the head is
  live** — `hungrytime` defaults to 0 and C's gate is
  `moves > hungrytime + DOG_WEAK`, so ANY pet fixture without an
  explicit `hungrytime` starves after turn 500.  The whole suite
  survived (every pet test runs at turn 0), but a future wave that
  ticks turns in a pet fixture MUST set `hungrytime` (the tamedog
  writer is the shipping writer; a direct fixture should pass
  `hungrytime=<turn + 1000>`).
  (2) **The non-carnivore / non-herbivore arm of dog_hunger is NOT
  fixture-reachable with a real row** — NO ported monst_data row
  carries neither M1_CARNIVORE nor M1_HERBIVORE (every "eats
  anything" row carries M1_OMNIVORE = both, monst_defs 475).  The
  pin uses `dataclasses.replace` to clear the row's flags; that is
  the standing flag-algebra lesson's mirror image.
  (3) **`conftest.make_monster` needs `lev=1` for a direct
  `dog_move` / `mmove` test** (the standing covetous-round lesson;
  the test_doghunger `_mon` helper sets it).
  (4) **The pytest tool's keyword filter is a SUBSTRING match** —
  `keyword=dog` runs BOTH test_dogmove.py and test_doghunger.py
  (the mutation check's coverage came for free); name the new file
  so its keyword overlaps the family it extends.

- **Tooling notes (Dec 14, the apport round, Wave 79 — a RECOVERY
  round):** (1) **The `or`-short-circuit trap**: Python (like C) runs
  the SECOND operand when the FIRST is FALSY — a test author reading
  "`X || !Y` short-circuits" as "the 0 die ends the stream"
  under-budgets by one die whenever the first die lands on 0.  The
  fetch gate `rn2(udist) || !rn2(apport)` spends BOTH dice on a 0
  first die (four total with the lottery); the drop arm's
  `!rn2(udist+1)` DOES stop at a 0 die (the `!` flips it to true).
  Write the counting diagnostic (a CountRng recording every `(a, b)`
  pair) early for any `||` / `or` draw gate — it settles the budget
  in one run.  (2) **An `mmove` pet fixture MUST set `mtame=1`** (the
  C 1774 gate) — without it the monster silently routes to the
  generic walk and no eat / drop event ever fires (the dog walks past
  the carrot).  (3) **`tamedog` on an ALREADY-tame monster spends the
  `rnd(10)` lottery** (dog.c 1229) — a taming-test fixture needs
  `mtame=0` for the empty-SeqRng tripwire.  (4) The recovery
  pattern for a dead round that left a DIRTY tree with known-red
  tests worked exactly as §4's standing lesson describes: read
  `previous_result.md` / git status, fix the tests against C, retire
  the diagnostic stray (`filesystem__move_file` to
  `/Users/topik/llm_workspace/.trash` — there is no delete tool),
  verify (pytest / mypy / flake8 / black / whole-suite / mutation),
  document, commit.

- **Tooling notes (Dec 14, the pet-memory round, Wave 80):** (1)
  **A fresh-pet fixture is whappr by default** — C's `initedog`
  seeds `whistletime = 0` (dog.c 61), so `moves - 0 < 5` is TRUE for
  the first 5 turns of the GAME; any walk test whose die budget
  assumes the wander dice MUST set an ANCIENT `whistletime` (the
  hungrytime-0 / apport-0 fixture lessons' mirror — this round's
  re-grounded test_dogmove walk pin is the first victim).  (2)
  **`make_monster` derives the id from the KIND** — two same-kind
  fixtures COLLIDE in `world.actors` (the second registration
  replaces the first; the wake then walks the OTHER dog).  Rename the
  ids (`near.id = "dog_near"`) when a fixture needs two of a kind.
  (3) **A masked gate is a fact, not a failure**: the `dog_move` head's
  `whappr = ...` computation turned NOTHING red when neutered — the
  `dog_goal`-level whappr pins (the disjunction's die budget) carry
  the gate's observable half; the head computation is a one-line
  transcription of C 1040 and the walk-level pins would need an
  IS_ROOM-false hero tile + a carry + a die budget to tell.  Recorded
  per the Wave-76 `mcan` precedent.  (4) The keyword lesson again:
  the `!whappr` selection-guard mutation was caught ONLY by the
  `pet`-keyword run, never the `dog` one — run the WHOLE new suite's
  keyword for every mutation check (the standing §4 rule, now with a
  second instance).

- **Tooling notes (Dec 14, the Monster-split round — the wide-rename
  round):** (1) **A one-pass codemod can be run as a temporary
  pytest file**: write `tests/test_zz_<name>.py` whose test function
  rewrites the tree (tokenize-based here, so docstrings / comments are
  untouched), run it with `mypy_check__run_pytest paths=["pyhack/tests/
  test_zz_<name>.py"]`, then `simplefile__move_file` it and its report
  out of the repo (to `/home/topi/llm_workspace/scratch`, there is no
  delete tool).  The tokenizer rewrite of `X.field` -> `you(X).field`
  plus an ast-based rewrite of the `from .types import (...)` block
  (rebuild it from `node.names` + `you`) handled ~500 occurrences in
  one run; only three sites needed hand-fixing: a `getattr(mon, name)`
  (dynamic — the codemod cannot see it), a `mon.you` literal (the
  codemod matched `.fainted` on `m.you.fainted` and wrapped the wrong
  receiver), and mypy narrowing lost when `you(mon).skills` replaced
  `mon.skills` in an `x if x is not None else Y` expression (bind
  `hero_skills = you(mon).skills` first).
  (2) **`git commit` failed with "Committer identity unknown"** (no
  `[user]` in `.git/config`): write the `[user] name/email` block into
  `.git/config` with `simplefile__write_file` (the previous commits'
  author is Topi Kanerva <tkanerva@gmail.com>).
  (3) **`rust__read_source_lines` / `rust__cargo_check` are mounted on
  a DIFFERENT root here** (`/Users/topik/llama_ws`, which does not hold
  the tree) — they fail for every path.  The C clone is readable with
  `simplefile__read_file` (it takes `line` + `context_before/after`
  here), at `/home/topi/llm_workspace/NetHack/...`.
  (4) **Black in this environment is slightly different**: running it
  on the whole tree also reflowed the pre-existing
  `tests/test_worldgen_generators.py` implicit string concat (not our
  change) — revert such unrelated hunks with `edit_file` instead of
  committing them.  Flake8's pre-existing E203 noise in
  hacklib_inflection / isaac64 / vision / test_breatha is unchanged.
  (5) **Flake8 `# noqa: E402` on a single-line import moved to the
  closing paren** by the import rewrite (test_props.py): put the noqa
  on the `from ... import (` line instead.  (6) The shape test's
  tokenizer scan (`test_no_bare_hero_field_access_anywhere`) is the
  cheap way to keep a wide rename honest.

- **Tooling notes (Dec 16, the mhitm-purity inspection round):**
  (1) **The rust tool root is STILL wrong** (the Dec-14 note 3): every
  `rust__read_source_lines` call fails with `Unexpected cargo-check
  failure: [Errno 2] No such file or directory:
  '/Users/topik/llama_ws/pyhack/core/step.py'` — the error text is
  confusing (it names a cargo-check failure, not the bad path).  Use
  `simplefile__read_file` instead: it honours `line` +
  `context_before` / `context_after`, and a whole-file read works for
  the big modules (`step.py` 33 KB in one call).  The C clone is at
  `/home/topi/llm_workspace/NetHack/...` for the same tool.
  (2) **`simplegrep__grep` matches inside `__pycache__/*.pyc`** — the
  hits come back as decoded-binary "lines" beside the real ones; skim
  past any path containing `__pycache__`.
  (3) `simplegit__run_git_status` / `run_git_log` worked this round
  (clean tree, 3 ahead of origin), unlike the stale-log note of
  Dec 13.
  (4) Fastest way to map a call spine: one whole-file read of the
  entry module plus `simplegrep__grep` with the pattern
  `^def |^class |<symbol>` on each target file — cheaper than
  line-reading.  The `step -> _monster_turn -> mmove -> m_move_aggress
  -> mattackm` spine (PLAN-MHITM-PURE.md) came from one `step.py` read
  and two greps.

- **Tooling notes (Dec 14 round 2, the zap-purity wave):**
  (1) **The pytest runner WORKS again** (the Waves 52-54 "XPC connection
  error" did not recur; 2626 tests in ~14 s) — but `paths=` is
  FRAGILE: `paths=["pyhack/tests/test_spells.py"]` and
  `paths=["pyhack/tests/test_spells.py::test_x"]` both came back
  "file or directory not found" while the keyword form
  `keyword="test_x"` worked every time.  Prefer `keyword=` for single
  tests; use `paths` only for whole directories, and verify the path
  form on the first call.
  (2) **`rust__read_source_lines` works from this root**
  (`/Users/topik/llm_workspace`, the Dec-16 note's wrong-root problem
  did not recur) — it is the cheapest way to read a span of a big
  file; pass the FULL span with `context_before`/`context_after`.
  (3) **No shell tool exists in this environment**: the
  `nethack_index/tools/generate_index.py` regeneration (the
  definition-of-done item) CANNOT be run from here — `nethack_index/`
  lives OUTSIDE the pyhack repo and nothing executes scripts.  INDEX.md
  stays the 2026-10-28 run; the next round with a shell should run
  `python nethack_index/tools/generate_index.py` once.
  (4) **`filesystem__edit_file` is exact-match on multi-line oldText**
  — when an edit fails it prints the closest lines WITH line numbers;
  copy the oldText from that output verbatim.  Never pair an
  `append_file`/`edit_file` with another tool call in the same block
  (the ADDITIONAL_INFO.md leak rule held this round).
  (5) The mutation-check loop (neuter -> run the keyword -> restore)
  is cheap and reliable; the gate tests caught a real gate bug on the
  first run (`stop_occupation` needed an explicit not-forbidden
  ruling, C's 5004 call site + the m_throw 786 yield precedent).
  (6) **A `SKIP:` marker must be ONE line and its `needs` field must
  be a SINGLE token** (the `tools/list_skips.py` grammar: `needs
  <token>` — no space; the note is `\S.*$` on the same line).  A
  wrapped marker or a two-word need fails `tests/test_skip_markers.py`
  (the Wave-89 round hit this twice: "needs growth tables" wrapped
  over lines, then unwrapped with a space in the need).  Write
  `— needs growth_tables —` on one line.
  (7) **A level-crossing test fixture must dodge BOTH demo win
  stand-ins** (the Wave-90 lesson, PLAN-CATCHUP.md §5): the
  bottom-level victory (`goto_level`: `target_lev == world.max_lev`)
  ends the game on the FIRST descent (carry depth 3), and "all
  monsters cleared" (`step._finish`) ends it when the only monster is
  parked on another level (carry a flat-stat, ASLEEP watcher on the
  level the hero visits — `mdata=None` makes the per-turn movement
  refill skip it draw-free, asleep keeps it off the walk / melee).
  Also: the pytest runner's `paths` are relative to the WORKSPACE
  root, not the project — pass `pyhack/tests/test_x.py` with
  `project_root=pyhack`, or omit `paths` for the whole suite.
  **UPDATE (Wave 91): the `paths` parameter is BROKEN this round** —
  `pyhack/tests/test_x.py` resolved to
  `/Users/topik/llm_workspace/pyhack/tests/test_track.py` (NOT
  FOUND) and `tests/test_x.py` resolved to
  `/Users/topik/llm_workspace/tests/test_track.py` (also NOT
  FOUND); the runner's sandbox root (`/work`) does not match the
  workspace the file tools see.  **Just omit `paths`** (the whole
  suite runs in ~19s) and use `keyword=` to narrow (the
  `keyword=track` run above selected exactly the new pins).  Do NOT
  burn calls retrying path variants.
  (8) **The mutation check is the only thing that catches the
  `goto`-shape bug**: a `break` that exits the WRONG loop (the memory
  loop instead of the candidate loop) compiles, runs and passes every
  pre-existing test — only a neutering mutation that turns NOTHING
  exposes it.  When a mutation check turns nothing, suspect the FIXTURE
  first (the remembered square may not be the selected one), then the
  CODE (the loop shape).  PLAN-TRACK.md §4 records the instance.
   (9) **There is NO shell-execution tool** (Wave 96): `tools/list_skips.py`
   cannot be run directly -- the validator is `tests/test_skip_markers.py`
   (3 tests: every marker parses, the grammar reads its fields, a
   missing `needs` is malformed; `keyword=skip_marker` runs them in
   seconds).  Writing a one-off subprocess script works but cannot be
   executed, and there is no delete tool -- scratch files accumulate in
   `/Users/topik/llm_workspace/.trash` (move them there, never leave
   them in the repo).

## 5. Next steps

**PLAN-DOG-PURE.md is LANDED (Wave 88, see §2): the pet-hunger pair
`dogmove.dog_hunger` / `dog_starve` are effect-yielding generators now
(the tree's LAST L1 producers -- the producer-conversion analysis is
EXHAUSTED) and the gate is `tests/test_dogpurity.py`.  The
remaining producer-side item is:**

1. **The L3 trampoline** (`mmove` / `_monster_turn` as generators) --
   still deliberately deferred (PLAN-MHITM-PURE.md §6): it would
   subsume the trap head's reaction naturally but is a bigger
   architectural step.  No dependency forces it.

**The typed-food-rows wave LANDED in Wave 89 (see §2): the FULL
`dogfood` (dog.c 999-1138) + `same_race` (mondata.c 771-871); the
remaining named skips are the `opoisoned` head, `is_quest_artifact`,
the royal jelly's `grow_up` half, the polyfood MANFOOD arm and the
garlic arm's `is_vampshifter` disjunct -- each waits on its own
system (the poison / quest / grow_up / polymorph / cham waves).

**The catchup wave LANDED in Wave 90 (see §2): the
`mon_catchup_elapsed_time` / `mon_catchup` machinery (dog.c 630-727)
-- `Monster.lastmove` + the catchup trio + the level-revisit hook in
`core/stairs.py`'s getlev half (C: restore.c 1238-1254).  The
thrown-food taming caller's dependency is GONE.  `mon_arrive`'s
migration half stays unported (no migrating monsters).  The tracking
wave LANDED in Wave 91 (see §2 -- PLAN-TRACK.md: `core/track.py` +
`Monster.mtrack` + the m_move / dog_move readers + the writer
wiring; the `mtrack` backtracking arm is DONE).  The check_capacity
close LANDED in Wave 92 (see §2 -- SKIP_AUDIT §1 #2: `ok_to_throw`'
third gate is live, the boulder refusal pin re-grounded) and the
`mon_would_consume_item` dogfood arm LANDED in Wave 93 (see §2 --
SKIP_AUDIT §1 #3: `world` + `rng` threaded, the `has_edog` /
hungrytime gates live, the reachability fact pinned: a pet never
reaches the search in C or in the port, so no walk stream moved).
The breamm pet-hunger arm LANDED in Wave 94 (see §2 --
SKIP_AUDIT §1 #4: the `EdogEvent`-riding `>= 10` / `-= 10` arm,
the `!utarget` early-out bug found and fixed) and the kick
encumbrance-clumsy computation LANDED in Wave 95 (see §2 --
SKIP_AUDIT §1 #5, the LAST row: `_encumbrance_clumsy` + the
block / halving flag threading) and the `named skip`-prose marking
pass BATCH 1 LANDED in Wave 96 (see §2 -- 38 `SKIP:` markers across
the 14 SMALL modules, comments-only), with BATCH 2 BEGUN in Wave 97
(see §2 -- `lock.py` DONE, the first BIG module: 19 markers + three
stale docstring spans corrected, comments-only).  **THE
SKIP_AUDIT §1 "reachable NOW" LIST IS NOW EXHAUSTED** -- the next
writable candidates, in priority order: **the marking pass BATCH 2's
NEXT module (SKIP_AUDIT §3 lists them with site counts; `mthrowu.py`
landed in Wave 100, `monmove.py` in Wave 101 -- 209 markers, `zap.py`
in Wave 102 -- 93 markers, and `throw.py` in Wave 103 -- 149 markers;
suggested next `kick.py`, ~25 sites; the batch shape
is the template: prose
bullet -> one verified `SKIP:` marker, gated by
`tests/test_skip_markers.py`; Wave 99's lesson: verify EVERY span
against C -- dogmove.py's "~15" grew to 55 because the dead-arm
bullet lists each hide real deferrals)**, then the monmove
follow-ups below (each waits on machinery), the seven scroll
`seffects()` STUBs, and the small items below.  When a batch marks a
module, its `named skip` prose goes with it -- a site that keeps its
prose AND gains a marker is double-recorded (the ledger is the
record; the prose may point at it).

**The hunger wave's follow-ups it did NOT take (named, with owners):**
C 388's `stop_occupation` (the occupation-interrupt intent -- the
call writes `world.occupation`; the halving no longer interrupts the
hero's meal until an intent carries it); the hp clamp's death-hook
side effect (a clamp that KILLS now runs the death hook -- C's clamp
cannot kill; only reachable on a pet that was already at 0 hp, which
C's DEADMONSTER order never reaches).

**The explode wave's follow-ups it did NOT take (named, with owners):**
the `_hero_fire_intents` fire-resist gate stays a DECISION (C's
explosionmask EXPL_HERO arm reads the property, no die — the port's
`has_property` is the same gate); the burning-oil / broken-wand /
cancellation-zap explode callers stay named skips for their own waves
(the module docstring's rule).

**The zap engine's follow-ups it did NOT take (named, with owners):**
the `cast_spell` closing `process_events` still applies the `pending`
intents (the fireball / heal) AFTER the energy drain -- C's spelleffects
order (the effect completes, then the drain); the `_zap_immediate`
reduced walk is still the pre-phase-B line walker for the five
IMMEDIATE wands (the full bhit half is the rest-of-weffects wave, C
apply.c 4008-4093); the teleport spell's self-move and the wand's
target-move now share `apply_teleport` (one move, one draw -- pinned
in test_zap_intents).

**PLAN-MHITM-PURE.md is COMPLETE (phase 4 landed, see §2): the whole
ranged chain (breamm / spitmm / m_throw / ohitmon / monshoot / thrwmu /
return_from_mtoss / minstapetrify / mattacku) is an effect-yielding
generator now and the mhitm purity gate has no `REMAINDER` left.  The
next wave is a FEATURE wave again: the ghoul / egg / tin food rows of
`dogfood`, the monmove follow-ups, or the small items below.**

**The Monster split LANDED (see §2 — PLAN-MONSTER-SPLIT.md Phase 0, 1,
2 and 4; commits `b5901dc` + `1713175`).  The next wave is a FEATURE
wave again: the pet code, the hero code and the fixtures now read
`edog(mon)` / `you(mon)` where they used to read the Monster fields.
The first writable feature candidate is unchanged: the ghoul / egg /
tin food rows of `dogfood` (the typed-egg wave), then the small items
below.**

**The dog_eat wave LANDED in Wave 82 (see §2 — the FULL `dog_eat`,
dogmove.c 216-347: the stack split, the message ladder, the spit-out
arm, the DOGFOOD reward arm; the `Monster.dropdist` / `Monster.droptime`
drop memory + the initedog seeds; the named skips in the module
docstring).  The pet-ranged wave LANDED in Wave 81 (see §2 — `find_targ` /
`find_friends` / `score_targ` / `best_target` / `pet_ranged_attk`,
dogmove.c 651-969, + the `dog_move` tail 1275-1276; the named skips
in the module docstring).  The per-monster-memory wave LANDED in
Wave 80 (see §2 — the
`whistletime` whappr arm + the `ogoal` memory + the petcall wake,
dogmove.c 1040 / 576-580 / 1256-1259 / 612-646; mon.c 4383-4408's
`wake_nearto_core`; the `initedog` seeds in `core/tame.py`).  The
apport wave LANDED in Wave 79 (see §2 — `dog_invent` /
`droppables` / `mdrop_obj`, dogmove.c 402-480 / 28-136 / steal.c
814-846; the `dog_move` head's j translation; the `initedog` apport
writer in `core/tame.py`).  The pet-hunger wave LANDED in Wave 78
(see §2 — `dog_hunger` / `dog_starve` / `dog_nutrition` + the
`dog_move` head, dogmove.c 364-396 / 349-360 / 155-214 / 1013-1014;
the `dog_eat` eat-side bookkeeping in `_m_consume_pet_food`; the
`initedog` hungrytime writer in `core/tame.py`).  The unlock arm
(monster keys) LANDED in
Wave 77 (see §2 — `monhaskey`,
the `mon_allowflags` UNLOCKDOOR disjunction and the `_postmov_door`
unlock arm, monmove.c 1554-1575); the tengu teleport arm LANDED in
Wave 76 (see §2 — the mmove arm, monmove.c 1843-1851; the new
`core/teleport.py`'s `rloc` / `rloc_to` / `rloc_pos_ok` / `mnexto`); the
shk / gd / pri special-move arm LANDED in Wave 75 (see §2); the
covetous attack arm landed in Wave 74, before it the dog_move pet arm
landed in Wave 73, and before that the trapped-monster mintrap head
landed in Wave 72, the `lined_up` combat skip in Wave 71, the meat
system in Wave 70, the trap-knowledge writers in Wave 69 and the scroll
of taming in Wave 68.  The next
writable act: the monmove follow-ups below (the REMAINING named skips
of Waves 60-75, each with its machinery), the scroll STUBs (7 of
`read.c`'s `seffects()` still raise), or the small items below.
The remaining scroll STUBs each need machinery first —
`seffect_amnesia` (the skill-drain / spell-forget system,
PLAN-EXPERIENCE),
`seffect_identify` / `seffect_magic_mapping` (the identification
system), `seffect_food_detection` (the detect.c wave),
`seffect_gold_detection` (the map-object display machinery),
`seffect_genocide` (the monster-generation system),
`seffect_stinking_cloud` (the gas-cloud / region machinery — C's
`create_gas_cloud`, read.c 3083-3106).**  The next explode callers
(the burning oil, the broken wand, the cancellation zap) stay named
skips for their own waves.

**The monmove follow-ups (the REMAINING named skips of Waves 60-69,
each with its machinery):** the `mcalcmove` / movement-refill wave
LANDED in Wave 63, the AT_GAZE / AT_ENGL / AT_BREA monster-target
arms LANDED in Wave 64, the `select_hwep` wield arm LANDED in
Wave 65, the `ohitmon` wave + the monster-target AT_SPIT arm LANDED
in Wave 66, the stoning heads LANDED in Wave 67, the tameness
writers (the scroll of taming) LANDED in Wave 68, the trap-knowledge
writers LANDED in Wave 69, the MEAT SYSTEM LANDED in Wave 70 (see §2
— postmov's meatmetal / meatobj / meatcorpse arms, the
`Monster.meating` counter, the m_move meating head and the step's
digest tick), and the `lined_up` combat skip LANDED in Wave 71 (see
§2 — the search hook's in_line gate, monmove.c 1894-1906), and the
monster mintrap head LANDED in Wave 72 (see §2 — `core.traps.mintrap`
+ the m_move head, monmove.c 1735-1744; the postmov mintrap 1509 now
runs inside `mmove`).  The `thrwmm` ranged arm's DECISION (mhitm.c
396) stays deferred — the flight itself now stops at the target
through `ohitmon`, but `select_rwep` / `lined_up` still read the HERO,
not a monster target.  The pet special-move arm LANDED in Wave 73 (see §2 — `core.dogmove`
+ the mmove pet arm, monmove.c 1774-1777; dogmove.c 979-1360), the
COVETOUS attack arm LANDED in Wave 74 (see §2 — the mmove covetous
head, monmove.c 1780-1805; `_covetous_intruder` + `Monster.mgoal`)
and the shk/gd/pri arm LANDED in Wave 75 (see §2 — the mmove dispatch,
monmove.c 1808-1829; `core.shk.shk_move` + `core.priest.pri_move` /
`move_special`; the gd disjunct dead — no isgd field, no vaults) and
the tengu teleport arm LANDED in Wave 76 (see §2 — the mmove arm,
monmove.c 1843-1851; `core.teleport`) and the unlock arm LANDED in
Wave 77 (see §2 — `monhaskey` + the UNLOCKDOOR flag + the `_postmov_door`
unlock arm; the MKoT disarm head and the `mb_trapped` sub-arms stay
named skips).  WITH THE TENGU ARM THE LAST
special-move arm of C's `m_move` is DONE (the MAIL_DAEMON arm is dead).
The next candidates in priority order: the `not_special` tail's
`u.uswallow` head (1853-1854 — needs the swallow machinery; the
Dec-14 round traced it end to end and recommends SKIPPING PAST it —
it lands with the swallow wave, porting the gate alone would be dead
code), the apport wave LANDED in Wave 79 (see §2 — `dog_invent`'s
apport drop-and-fetch lottery, `droppables`, `mdrop_obj`, dogmove.c
402-480 / 28-136 / steal.c 814-846; the initedog apport writer in
`core/tame.py`) and the per-monster-memory wave LANDED in Wave 80
(see §2 — the whappr arm + the ogoal memory + `wake_nearto_core`'s
petcall arm; the `initedog` memory seeds in `core/tame.py`; the
STRAT_* constants corrected to monst.h).  The pet-ranged wave LANDED
in Wave 81 (see §2 — `find_targ` / `find_friends` / `score_targ` /
`best_target` / `pet_ranged_attk` + the `dog_move` tail; the named
skips in the module docstring).  The next candidates in
priority order (the pet-wave follow-ups the dog wave did NOT take —
the REMAINING named skips of the Wave-73 arms):
the full `dog_eat` LANDED in Wave 82 (see §2 — dogmove.c 216-347;
the shop-billing / devour / bee-jelly halves stay named), the ghoul /
egg / tin food rows of `dogfood` (the typed-egg wave — LANDED as
Wave 89), the `mon_catchup_elapsed_time` / `mon_catchup` machinery
(dog.c 630-727 — LANDED as Wave 90, PLAN-CATCHUP.md; the thrown-food
taming caller's dependency is gone), and the
`mtrack` backtracking arm (LANDED as Wave 91, PLAN-TRACK.md — the
whole tracking system: `core/track.py`, `Monster.mtrack`, the m_move /
dog_move readers, the writer wiring).  The meat wave's follow-ups it did NOT
take (all named skips of the Wave-70 arms): `revive_corpse` (the Rider
revival — needs the timeout.c / revival machinery), the polyfood /
mlevelgain / slimer / deadmimic / quickmimic arms (the polymorph +
mimic waves), `mon_givit` (the gift wave), the pyrolisk-egg explode
(typed eggs), the ICE_BOX rot arm (the cold wave) and the `mstun`
write (the monster-stun wave — `Monster.stunned` exists but is hero-
shaped; the monster readers are unported).  The trap-knowledge wave's follow-ups it did NOT
take (all named skips of the Wave-69 arms): the `madeby_u` setmangry
anger arm (needs `setmangry` itself — the standing anger wave), the
lit-radius walk (needs the light-source vision STUB), the remaining
`mon_learns_traps` callers (the priest's ALL_TRAPS — priest.c 252 /
745, needs the priest system; the kicked-trap caller through kick.py;
the steed arm — dead, no steeds).  The taming wave's follow-ups it did NOT take (all
named skips of `core/tame.py`): the thrown-food taming caller
(dothrow.c 2327 — needs the dog_eat / edog machinery), the music /
spell callers (music.c 214 / spell.c 222), and `setmangry` itself (the
anger bookkeeping the cursed taming arm, the kick and throw waves all
skip).

**Standing lessons for the next scroll round (all three cost real
debugging in the earth round):**
(1) a port function that returns C's boolean must STILL collect its
messages — C pline's inline; the port's callers collect events; do
NOT return the bare boolean or the walk silently drops every line
(the `drop_boulder_on_monster` bug);
(2) `world.monster_at` answers the HERO (it scans `world.actors`);
every C `m_at` call site must filter `is_hero` (C's
`svl.level.monsters[]` never holds the player) — the `explode_fire`
double-damage bug;
(3) the port's `doname` ALWAYS carries the BUC word for a fresh
object ("an uncursed boulder") — C's implicit-uncursed gate
(objnam.c 1330-1350) is unported; pin the port's rendering, not C's
(a documented divergence, like the throw.py verb agreement).

1. Interleavable small items: the 7 remaining `read.c` `seffects()`
   STUBs, PLAN-MAKEMON phase F's monster groups, `m_dowear`, the three
   pre-existing E704s in `core/weapon.py`.  **The doc-debt pass landed**
   (the ARCHITECTURE.md queue + diagram rebuilt from the tree, the
   `ScrollType` / no-writer docstrings, the `PLAN-EXPERIENCE.md` /
   `PLAN-ARMOR.md` headers): what is still open from it is
   `nethack_index/tools/generate_index.py` -- INDEX.md is still the
   2026-10-28 run (the generator cannot write from the sandbox's
   read-only mount; run it on a writable checkout).  The skip audit is
   in `reports/SKIP_AUDIT.md` -- **ALL FIVE "reachable now" items are
   CLOSED (the last with Wave 95, the kick encumbrance-clumsy
   computation)**, and the `SKIP:` ledger + `tools/list_skips.py` are
   in; the `named skip`-prose marking pass is BATCH-1-DONE (Wave 96:
   38 markers across the 14 small modules) and BATCH-2-IN-PROGRESS (Wave
   97: 19 markers in `lock.py`, the first BIG module, with three
   stale docstring spans corrected; Wave 98: 37 docstring-level
   markers in `invent.py`, with two corrections caught against C;
   Wave 99: 55 markers in `dogmove.py` -- the audit's ~15-site
   estimate grew under full C verification; Wave 100: 73 markers in
   `mthrowu.py` -- the ~20-site estimate grew again, three stale prose
   claims corrected against C; Wave 101: 209 markers in `monmove.py`
   -- the ~20-site estimate grew massively, nine C files, stale prose
   claims corrected against C)
   with the rest of the BIG modules left (SKIP_AUDIT §3's list --
   marking pass BATCH 2's next module is §5's first candidate;
   suggested `zap.py`, ~15 sites).
2. Keep this file to these 5 sections; keep every PLAN status header
   and `done/README.md`'s tables in sync in the same commit.  The
   per-wave definition of done is ARCHITECTURE.md's "Definition of done
   for a wave" section.
