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

**Current tree state (Wave 133 -- the polymorph wave's phase-E item 1
LANDED + its paperwork, 2874 green).  The session executed §5's item 1:
the `worn.can_wear` polyform checks (PLAN-POLYMORPH §4 item 9 / PLAN-
ARMOR §5): C `canwearobj`'s whole-form gate (do_wear.c 2037-2041 --
`verysmall(form) or nohands(form)` -> C's OWN "You can't wear any armor
in your current form." line, NOT the plan's speculative "too small"
wording), the helmet horn arm (2075-2081 -- `has_horns` -> "The helmet
won't fit over your horns." with the `num_horns` plural + the module's
fixed-word naming drop; `is_flimsy` stays a named skip -- no material
table read) and the boots slithy / centaur arms (2107-2118 -- "You have
no feet..." / "You have too many hooves to wear boots.", C's hard-coded
words).  **The Upolyd gate is NOT ported:** the port's predicate reads
are pure, so a HUMAN form answers them identically -- the arms are
written as C wrote them and the gate falls out of the form row.
**DIVERGENCE (the wave's one real finding):** C's whole-form gate is
`Upolyd &&`-gated per-ARM, but several polymorph forms' C rows are
nohands+small (the snake: M1_NOHANDS + M1_SLITHY + MZ_SMALL; the
minotaur is nohands too), so the port's gate refuses armor for forms C
would let wear it -- recorded in `can_wear`'s docstring + CHANGES.md
Wave 133 + the test's `_poly_form` note.  5 new pins in
`tests/test_worn.py` (the verysmall gate -- the leprechaun, MZ_TINY
hand-bearing; the nohands gate -- the giant beetle MZ_LARGE +
M1_NOHANDS, plus the human side: a kobold form passes; the horn arm --
the minotaur anchor with a size override; the slithy form -- the snake
anchor, the pin records the nohands gate answering first + the
`mondata.slithy` predicate; the centaur arm -- `PM_NAMES.index("plains
centaur")`, no PM_ constant exists); the fixtures rebuild the form row
through `dataclasses.replace` (the frozen-dataclass rule).  Mutation
check 3/3 caught (the whole-form gate neutered -> 3; the horn arm -> 1;
the boots arms -> 1); restore -> green.  Suite 2869 -> **2874 green**,
mypy clean (188 files), flake8 + black clean.  Ledger: 1660 -> **1663
rows** (three NEW named skips at the canwearobj call sites: the
cantweararm body check 2047-2056, the foot-trap boots arm 2119-2135,
the Glib / welded-gloves arms 2143-2154), tokens 418 -> **419**
(`trap-type`, added to KNOWN_NEED_TOKENS); the pin updated in the same
commit.  `LANDED_SYSTEMS` UNCHANGED -- deliberately: the per-module
Upolyd arms (kick / scrolls / monmove / dogmove / mthrowu / invent /
zap) are still open rows, so the `polymorph` / `poly` tokens stay out
of the oracle.  Paperwork: CHANGES.md Wave 133, PLAN-POLYMORPH §4 item
9 noted LANDED, ARCHITECTURE.md queue item 4, done/README.md's
PLAN-POLYMORPH + PLAN-ARMOR rows.  **Phase E's per-module arms stay
open (section 5).**

**Wave 132 and earlier (the polymorph wave's phase D remainder: the
POLY trap + the RIN_POLYMORPH ring tick, 2869 green).  The session
executed §5's item 1: the two remaining callers.  (1) The POLY trap:
`TrapType.POLY_TRAP` (appended `auto()`, no value shift) +
`traps._poly_trap_effect` (trap.c 2456-2528 `trapeffect_poly_trap` --
the hero arm: the "step onto a polymorph trap!" line, C's
deltrap-BEFORE-polyself order, "a change coming over you.",
`polyself(0)`, the Antimagic "momentarily different." arm through the
worn / intrinsics query; the monster arm: the `resists_magm` shield +
`newcham` with the in_sight seetrap voice stand-in through `can_see`).
The plan's §1.7 `can_polymorph` gate answers BOTH arms (the fixture
hero carries the human row, M2_NOPOLY -- a documented addition; C's
polyself picks polyok rows only, so a real hero never hits the
refusal).  DIVERGENCE: C's `is_magical_trap` includes POLY_TRAP
(trap.h 118-122) but the port keeps it OUT of `MAGICAL_TRAP_TYPES` --
the walk-onto 30% roll is the port's only trigger and a magical
member would answer the walk with the blast, never reaching the
registry effect (the dig / cancel callers stay named skips; a
`SKIP: dig.c 918-921` row marks it).  (2) The RIN_POLYMORPH ring tick
(`rings.tick_rings`, allmain.c 326-339 `Polymorph && !rn2(100)` ->
`polyself`; C's `mvl_change` delay flag is set and consumed in the
SAME block, so the port calls immediately; the stale STUB premise
closed -- the Wave-128 lesson re-applied).  4 new pins in
`tests/test_polymorph.py` (the trap hero arm, the trap monster arm --
needing `vision_recalc` first, the bare fixture has no vision matrix
-- the ring tick hit + the miss draw-budget guard);
`test_rings.test_hunger_and_polymorph_are_stubs` RE-GROUNDED per the
fidelity rule to `test_hunger_is_a_stub`.  Mutation check 3/3 caught
(the ring gate's hit value neutered -> 1; the trap's deltrap dropped
-> 1; the monster arm's newcham dropped -> 1 -- the last only after
the pin was STRENGTHENED with the NC_SHOW_MSG line assert: the
mnum-only pin was MASKED because the driver applies the producer's
batches even when the effect's own call is gone).  Suite 2865 ->
**2869 green**, mypy clean (188 files), flake8 + black clean.
Paperwork landed: CHANGES.md Wave 132, ARCHITECTURE.md queue item 4,
PLAN-POLYMORPH.md's status header (LANDED; the leftovers tracked
here), done/README.md's row + the RING / HUNGER rows, the ledger
1656 -> **1660 rows**, tokens 417 -> **418** (`iron-shoes`; the pin
updated in the same commit).  `LANDED_SYSTEMS` UNCHANGED --
deliberately: live `needs polymorph` / `needs poly` rows remain
(kick.py's Upolyd kick loop, the scrolls Unchanging row, monmove's
re-reads, dogmove's polyfood), so the token must stay out of the
oracle.  **Phase E's leftovers stay open (section 5).**

**Wave 131 and the polymorph core (the recovery commit `eab166c`):
see CHANGES.md.  The system: `core/polymorph.py` (is_polymorphed /
can_polymorph / set_uasmon / pick_random_form / polymon / polyman /
rehumanize / break_armor / drop_weapon_poly / polyself / newman /
newcham / tick_polymorph), `rules.py`'s decision-6 form-death arm
(the rehumanize-at-1-hp divergence; the mark rides AFTER the
rehumanize call -- polyman clears `rehumanized` at its head),
`mhitu.py`'s dead-hero gate + round-end signal, the `potions` / `zap`
POLYMORPH re-routes (the "Polymorphed <name>" rename re-grounded,
fidelity), `step.py`'s tick_polymorph upkeep, `You.polymorph_timer` +
`You.rehumanized` (conftest YOU_FIELDS + make_hero_poly), makemon's
duck-typed rng adapters.  Suite 2835 -> 2865.**

**Wave 131 and earlier (the stinking cloud -- the port's
first gas clouds: `core/region.py` landed as the home for C's
region.c GAS-CLOUD subset (`create_gas_cloud` with C's Fisher-Yates-
Knuth shuffle draws and the constrained-space ttl scaling /
`valid_cloud_pos` / `inside_gas_cloud`'s hero + monster ladders /
`expire_gas_cloud`'s thick-cloud dissipate step / `run_regions`' per-
turn driver with the gg.gas_cloud_diss_* summary); `World.regions` +
the two dissipation scratch flags; `step()` runs `run_regions` at the
top of the hero's turn; `core.scrolls` gained
`_seffect_stinking_cloud` (the disclosure gate + the bcsign sizes) +
the dispatch arm + `can_center_cloud`.  The getpos prompt is the
decision-5 collapse (the hero's own square).  6 new tests (the stub
test replaced); suite 2830 -> **2835 green**, mypy clean (186
files), flake8 + black clean.  Mutation check 3/3 caught (the
dissipate step neutered -> 1; the monster damage dropped -> 1; the
whole dispatch arm neutered -> 3); restore -> green.  Ledger: 1652 ->
**1656 rows**, tokens 413 -> **417** (`region-rects` / `fog-cloud` /
`towel-state` / `breathing`); `LANDED_SYSTEMS` UNCHANGED.  The
scroll `seffects()` queue is now EMPTY.  CHANGES.md's Wave-131 entry
and ARCHITECTURE.md's queue item 2 in the same commit.**

**Wave 130 and earlier (the genocide self-genocide arm pinned
+ two C-order fixes: the dead-code `mnum` compare became C's ROW
identity `mon.mdata is ptr` (read.c 2991's `ptr ==
 gy.youmonst.data`; the port's hero carries its species in `mdata`,
`mnum` stays -1, so the old compare made the arm unreachable for
every real hero), and the early `return events` on the self arm was
removed because C's `if (killplayer) {...done()} else ...` FALLS
THROUGH to `kill_genocided_monsters()` (C 2994) on both arms -- the
port's DeathEvent is a choke point the caller keeps processing, so
the walk is the structural reading.  1 new test
(`test_genocide_self_genocide_kills_the_hero`: the hero's species row
set to the band scan's pick, the DeathEvent / hp=-1 / G_GENOD /
goblin-survives pins); suite 2829 -> **2830 green**, mypy clean (185
files), flake8 + black clean.  Mutation check 3/3 caught (mnum
compare restored; DeathEvent append dropped; self arm neutered);
restore -> green.  No ledger row touched; `LANDED_SYSTEMS` UNCHANGED.
CHANGES.md's Wave-130 entry in the same commit.**

**Wave 129 and earlier (the scroll of genocide + the scroll
of amnesia: a FEATURE wave, finished by a recovery session -- the
porting session ran out of tool budget mid-wave with the tree
uncommitted and one failing test; the TODO list in the handoff
was executed and the wave closed).  `core.scrolls` gained
`_seffect_genocide` (read.c 1722-1739 + do_genocide's ported core
2827-3017: the disclosure line, the decision-5 pick collapse --
plain / blessed the first G_GENO species of the level band, cursed
one free `rndmonst()` pass; the `G_GENOD | G_NOCORPSE` marking;
`kill_genocided_monsters` (the mongone stand-in); the cursed "Sent
in some" summon arm -- the C-ORDER fact being that the marking must
happen AFTER the summon, because the port's `G_GONE` (= `G_GENOD |
G_EXTINCT`) makes makemon's own G_GONE gate refuse the species the
moment it is marked; the summon count is C's `rn1(3, 4)` =
`rng.randint(4, 6)`; and the self-genocide arm through the
`DeathEvent` choke point with C's "genocidal confusion" killer
string) and `_seffect_amnesia` (read.c 1830-1848: the hallucination
override → `rn2(2)` Maud ladder; C's `forget()` walk a named skip).
Both dispatch arms landed in `read_scroll`; the module's STUB block
now names ONLY stinking cloud.  The recovery fixed five defects the
porting session left: the cursed-summon test's `_PickRng` stand-in
answered presets verbatim (0-based house rule broken → the summon
loop ran zero iterations -- the "impossible" failure was the TEST,
not a stale sandbox); `DeathEvent` missing from scrolls.py's imports
(a NameError waiting on the untested self-genocide arm); `del ...,
mon, ...` in `_seffect_amnesia` before `mon` was read;
the amnesia coin-flip expectations inverted + the fixture setting
`hallucination` instead of `hallucinating`; the env-gated DIAG
block + unused `census` removed from the summon loop.  7 new tests;
suite 2822 → **2829 green**, mypy clean (185 files), flake8 + black
clean.  Mutation check: 3 of 3 caught (the cursed marking dropped →
1; the hallucination override neutered → 1; the kill-walk species
gate neutered → 1); restore → green.  Ledger: 1642 → **1652 rows**,
tokens UNCHANGED (413).  `LANDED_SYSTEMS` UNCHANGED.  CHANGES.md
(Wave 129 entry) and ARCHITECTURE.md's queue items 2+3 synced in the
same commit.

**Wave 128 and earlier (the `oc_charged` ring rungs: a FEATURE wave).
(Wave 128's record, kept for continuity)**  `core.scrolls`' `_charge_ok` gained C's ring rung
(read.c 698-700: a RING_CLASS item whose row is `charged`, the item
`dknown` AND the type's name known -- `type_name_known`, the merged
per-game view -- joins the SUGGEST ladder; `_charge_pick` /
`_seffect_charging` thread the `world` through), and `recharge`'s
RING arm (802-834, the WHOLE arm) landed: the destruction lottery
(`spe > rn2(7) || spe <= -5` -- a -5 / -6 ring still explodes), the
pulsate / "explodes!" line (the port's plain verb -- C's otense
agreement is a new `vtense` row), C's `Ring_gone` stand-in (the
port's `useup` clears the slot through `delobj`'s `setnotworn`) and
the `rnd(3 * abs(spe))` "exploding ring" damage through
`process_events`; or the `spins (counter)clockwise` line with the
Ring_off → `spe += s` → setworn → Ring_on dance over the worn mask
(s: blessed `rnd(3)`, cursed `-rnd(2)`, plain +1; the cursed arm's
`costly_alteration` is a new `shop-billing` row).  The wave's
premise corrected itself: the old rows called the rung "unreachable
until the identification system lands" -- but `oc_name_known` is the
`o_init` per-game discovered set, not the Wave-119 `Item.known` flag,
and every ring row carries `oc_charged` (the RING() macro's chrg
slot).  6 new tests in `tests/test_scroll.py`; suite 2816 →
**2822 green**, mypy clean (185 files), flake8 + black clean.
Mutation check: 3 of 3 attempted -- destruction lottery neutered → 2;
ring gate refused → 6; the dknown gate is MASKED (recorded). 
Ledger: the `read.c 689-725` and `read.c 802-834` rows CLOSED, two
rows OPENED (`vtense` / `shop-billing`, both already-known tokens) --
1643 → **1642 rows**, tokens UNCHANGED (413).  `LANDED_SYSTEMS`
UNCHANGED.  CHANGES.md (Wave 128 entry) and ARCHITECTURE.md's queue
item 3 synced in the same commit.

**Wave 127 and earlier (the crystal ball, the map-overlay display
half, the detector gated arms of `object_detect`, ...): see
CHANGES.md.**
(Wave 127's record, kept for continuity)
**Wave 127: the crystal ball.** `core.detect` gained `use_crystal_ball` (detect.c 1205-1368, the
whole function: the blind refusal; the impairment gate -- cursed or
the `rnd(oops) > ACURR(A_INT)` roll, oops 8/16/20, and the
five-armed switch: comprehend / confuse / blind (C's resists_blnd
reads the port's `Prop.BLINDED` property) / hallucinate / explode
(useup + rnd(30) shard damage through apply_damage); the uncharged
Magic 8-Ball arm -- the funky haze (the hcolor colour word is the
port's standing drop) and the cancelled-ball implode (spe < 0);
the gazing -- consume_obj_charge, then the look-for ladder.  C's
def_char tables are the FRONT-END's (interface.h's defchars), so the
port's default path is C's random `level_detects` arm
(`LEVEL_DETECTS`, the four words kept; `level_distance` a named
skip) and the class arms are the caller's own detect calls.  The
nervous tail -- the 1-in-100 Wizard of Yendor sighting, else "The
vision is unclear." -- is `crystal_ball_vision`, its own helper
taking C's `ret`).  It also gained `furniture_detect` (1090-1134:
the whole-map sweep -- a real furniture square OR a square whose
MEMORY holds a cmap glyph counts (the port's memory IS the cmap
symbol; C's glyph_to_cmap / is_cmap_furniture hop collapses to
`glyph_is_cmap`), the found / revealed counters and the ladder; C
returns 0 on EVERY path) and `monster_detect` (797-862: the
live-monster presence line; the failure's `strange_feeling` with the
ball as the detector -- used up on the failure path; the
Hallucination "heebie jeebies" override).  C's cursed wake arm
(836-840) stays a named `helpless` row; trap_detect's NULL-detector
path already worked (Wave 120).  18 new tests in
`tests/test_crystal_ball.py`; suite 2798 → **2816 green**, mypy
clean (185 files), flake8 + black clean.  Mutation check: 3 of 3
caught (neuter the explode arm → 1; neuter the cursed/INT gate → 5;
neuter monster_detect's detector arm → 2); restore → green. 
Ledger: 1637 → **1643 rows** (the `map-display` unconstrain head,
`helpless`, `level-detects`, `multi-turn` -- one duplicate REMOVED
before pinning, `artifacts`, `defchars`), tokens 409 → **413** (the
four new tokens added to KNOWN_NEED_TOKENS).  `LANDED_SYSTEMS`
UNCHANGED (no row closed -- the ball's callers' machinery was already
landed).  CHANGES.md (Wave 127 entry) and ARCHITECTURE.md's queue
item 3 synced in the same commit.

**Wave 126 and earlier: see CHANGES.md.**
(Wave 126's record, kept for continuity)
**Wave 126: the map-overlay display half.**  `core.detect` gained
`show_map_spot` (detect.c 1371-1419: the confused reader's 1-in-7
skip gate with the die spent BEFORE the gate, `seenv = SVALL`, the
SCORR reveal + unblock_point, the forced real background, then the
seen-trap / engraving / keep-the-old-object-glyph arms) and
`do_mapping` (1421-1444: C's double loop, x 1..COLNO-1 / y
0..ROWNO-1 -- (0, y) is the port's left wall column, same-result-as-
clear_stale_map; C's display tail -- unconstrain_map / browse_map /
map_redisplay / flush_screen -- and `room_discovered`'s #overview
memory are NAMED SKIPS, no map window / no mapseen record).
`core.display` gained `magic_map_background` (display.c 232-258,
show=0: the unexplored/unlit ROOM-CORR correction -- the port's
back_to_glyph already answers the corridor half, the ROOM half
collapses to the port's dark-floor rendering) and `glyph_is_trap`
(the _TRAP_CMAP membership check); `core.detect` gained
`map_engraving` (the engraving memory IS the Tile).  `core.scrolls`
gained `_seffect_magic_mapping` (read.c 2102-2154, the scroll half)
+ the `read_scroll` dispatch arm: the nommap arms (the scroll's
"crazy lines" + the hallucinating "Wow!  Modern art." tail +
`make_confused(HConfusion + rnd(30))`; C's non-scroll arm is
unreachable -- no spellbook), the blessed SDOOR walk
(cvt_sdoor_to_door; C's rogue-level unblock_point arm a named skip),
"A map coalesces in your mind!", do_mapping with the cursed scramble
(cval: HConfusion = 1 for the walk -- the port's `mon.confused`
set/restore around it -- and the "Unfortunately, you can't grasp the
details." tail).  C's `is_scroll` gate reads the object TABLE (the
otyp identity fallback, the potions precedent) PLUS the port's own
`scroll_type` dispatch tag -- a hand-built fixture carries neither
oclass nor otyp (the wave's one real trap).  `LevelFlags.nommap`
(rm.h 466) landed (no generator sets it yet; PLAN-SPLEV carries it).
15 new tests (10 test_scroll + 5 test_object_detect); suite 2783 →
**2798 green**, mypy clean (184 files), flake8 + black clean.
Mutation check: 3 of 3 caught (neuter the do_mapping walk → 5 fails;
drop the blessed SDOOR walk → 1; drop the cursed cnf gate → 1 -- the
last only after the pin was STRENGTHENED: a cycling-rng stand-in
(`CycleRng`, test_scroll) replaces the all-zero `ZeroRng` for the
skip test, an all-zero stream cannot tell a scrambled map from a
clean one); restore → green.  Ledger: the `read.c 2102-2154` row is
**CLOSED**; two rows OPENED under the existing `map-display` token
(detect.c 1371-1444's display tail, read.c 2147-2149's notice_mon
pair) -- 1636 → **1637 rows**, tokens UNCHANGED (409). 
`LANDED_SYSTEMS` UNCHANGED (the map WINDOW itself has not landed).
CHANGES.md (Wave 126 entry) and ARCHITECTURE.md's queue items 2+3
synced in the same commit.

(Wave 123's record, kept for continuity)
`core.potions.quaff` gains the SEEING arm (`peffect_object_detection`,
potion.c 954-961 -- C: `if (object_detect(otmp, 0)) return 1;
exercise(A_WIS, TRUE);`): the port calls Wave 122's landed
`object_detect(world, actor)` and prints C's class-0 NULL-detector
ladder verbatim ("objects" / the Hallucination "something"; the
detector-gated core arms -- do_dknown, the `if (detector)`
strange_feeling line -- are the core's named skips and wait on the
appearance layer).  C's exercise tail is the module's standing skip
(no attribute exercise, PLAN-EXPERIENCE.md) and C's return-1 arm is
unobservable in the port (the empty event list IS the silence), so
the quaff's whole observable is the ladder plus dopotion's useup.
The arm is GATED on `actor.is_hero`: C's pline ladder is u.*-shaped
and the port's object_detect prints the hero line verbatim, so a
NON-hero drinker would get the wrong subject -- left a no-op
(documented divergence, pinned) until a monster-AI quaff arm exists
(none does).  `PotionType.SEEING` (C's POT_OBJECT_DETECTION) + the
otyp identity fallback (`_potion_type_from_otyp` + `_PORT_OTYP_ROWS`):
a table-known `ObjType.POT_OBJECT_DETECTION` resolves to the effect
without a hand-set PotionType; an un-ported C row (POT_SEE_INVISIBLE
and the rest of C's switch, which has NO default line) stays a no-op
quaff plus the useup (pinned); a type-less hand-built fixture keeps
the standing HEALING default (existing tests untouched).  7 new tests
in `tests/test_potions.py`.  Suite 2768 → 2775 green, mypy clean
(184 files), flake8 + black clean.  Mutation check: 3 of 3 caught
(neuter the SEEING dispatch → 4 fails; neuter the otyp fallback → 1;
invert the hero gate → 1); restore → green.  Ledger UNCHANGED (no row
added or closed -- the arm lands whole).  `LANDED_SYSTEMS` UNCHANGED.
ARCHITECTURE.md's queue item 3 synced in the same commit.

**Wave 122 and earlier (the all-class object detection, the food
detection scroll, ...): see CHANGES.md.**
(Wave 122's record, kept for continuity) `core/detect.py` gained
`object_detect` (detect.c 602-789, the NULL-detector / class-0 path
-- the shared detection core of the potion of seeing, potion.c 957,
and the crystal ball, detect.c 1345/1350).  READING THE C FIRST: the
scroll's own `seffect_magic_mapping` (read.c 2102-2154) does NOT call
`object_detect` -- its ladder is `do_mapping()` (the map-overlay
walk the port has no window for), so the `read.c 2102-2154` SKIP row
STAYS (its note now says so).  What landed: the word ladder (class 0
= "objects"; C's Hallucination "something" override IS ported); the
ALL_CLASSES stale sweep with its answer LIVE (C's own gate
`!clear_stale_map(...) && !ct` short-circuits -- the stale-but-empty
case falls through to the "absence" line); the ct / ctu tally (floor
items, hero's square = ctu; every monster-carried item = ct, no
break on the class-0 path); and the three-arm answer: the SILENT C 1
(C's `strange_feeling` is gated on `if (detector)` and the detector
is NULL -- the port prints NOTHING, a pin), "You sense objects
nearby.", "You detect the presence / absence of objects."  Named
skips (docstring): the display half (the gold / food scrolls' same
skip), the boulder / def_oc_syms symbol half, the do_dknown /
observe_recursively observation half, the steed arm, the cursed /
mimic / findgold monster arms.  DRAW-FREE -- no rng parameter, pinned
by signature.  `ALL_CLASSES` (C detect.c 65, MAXOCLASSES + 1 = 19, NOT
a class index) + `check_map_spot`'s any-class arm (C 271); the class
filter still narrows for the gold / food scrolls.  `tests/test_object_detect.py`
= 11 tests.  Suite 2757 -> 2768 green, mypy clean (184 files), flake8
+ black clean.  Mutation check: 3 of 3 caught (drop the monster walk;
drop the hallucination override; drop the stale sweep) -> 1 / 1 / 1
fail; restore -> green.  Ledger UNCHANGED: 1636 rows, 409 tokens, 0
malformed (no `detect.c 602-789` row ever existed; the
`read.c 2102-2154` row stays).  `LANDED_SYSTEMS` UNCHANGED.
ARCHITECTURE.md's queue item 2 updated in the same commit (the
seffect STUB count stays four -- only the detection core landed).

**Previous round (Wave 121, the scroll of food detection): a FEATURE
wave.**  `core/detect.py` gains `food_detect` (detect.c 478-594: the
confused / cursed reader flips the class to POTION_CLASS in place; the
stale sweep's answer LIVE; the ct / ctu tally with C's `(!ct || !ctu)`
exit; the three-arm ladder) + `_seffect_food_detection` (read.c
2046-2053, the `*sobjp = 0` discipline).  `You.uedibility` got its
writer; `conftest.make_world` defaults a `You` extra onto a hand-built
hero.  14 tests; suite 2743 -> 2757; mutations 3/3 caught.

**Known gap (NOT a ledger row -- pre-existing, no `needs` token fits):**
`doread`'s generic confused-reader line (C read.c 628-634, "Being
confused, you mispronounce the magic words...") is not printed by
`read_scroll` at all -- for ANY scroll.  Fixing it touches every
existing confused-scroll test's exact event list; it should be its own
small wave with a new `needs` token (add it to `KNOWN_NEED_TOKENS` +
the pinned count).

**Next:** the map-overlay display half (`do_mapping` / `map_object` /
the detection overlay -- closes the `read.c 2102-2154` row) and
`object_detect`'s do_dknown / observe_recursively observation half +
the detector-gated `strange_feeling` line (the appearance layer's
remaining pieces); the crystal ball (detect.c 1345/1350) is the next
detector caller.  The candidate shortlist is
`tools/list_skips.py --retired` (the histogram is in Wave 118's
CHANGES entry).
Lessons that still bind for the feature waves: check the CURRENT ledger
rows BEFORE adding a row (Wave 109); a drafted row must be C-CHECKED
against the symbol index before writing (five consecutive waves lost
their draft to already-ported); the marker grammar's `cfile` is
`[A-Za-z0-9_]+\.c` ONLY (anchor a header-macro row at its nearest `.c`
call site); survey wordings `named skip` / `dropped|STUB|needs` /
`unported|deferred|reduces to|dead`; comments-only marking waves do NO
mutation check.  When a feature wave lands a system, add its entry to
`LANDED_SYSTEMS` in the same commit it deletes the markers it closes;
a new marker's token must be added to `KNOWN_NEED_TOKENS` (the drift
tripwire fails otherwise).

## 3. Files to read first (for the next wave)

0. The shape of a marking pass: one verified
   `SKIP: <c file> <span> — needs <machinery> — <what>` row per
   deferred branch, in the module / function docstring or as a
   `# SKIP:` comment at the code site; `tools/list_skips.py` prints
   the ledger, `tests/test_skip_markers.py` gates the grammar.
   **The grammar's `cfile` is `[A-Za-z0-9_]+\.c` ONLY (Wave 107):
   a `.h` file name, or a non-span token like `talk.c dotal`, makes
   the row MALFORMED and the gate fails -- anchor a header-macro row
   at its nearest `.c` call site and put the header span in the note
   (the m2-greedy row is the pattern).**  Check
   `nethack_index/symbols/<file>.json` for every callee BEFORE
  writing its row (the index's `span` arrays are exact; the module
  docstrings' spans are NOT -- Waves 105/106/107 each found a
  batch of one-line drifts).
1. `core/uhitm.py`'s module docstring -- the Wave-110 rows are the
   template for the WHOLE-FILE marking (95 rows: one per unported C
   function, spans straight from `nethack_index/symbols/uhitm.json`,
   every STUB docstring span-anchored, and the subset-ported functions
   told apart from the STUBs in their own docstrings).  `core/shk.py`'s
   (Wave 107) is the other big-module template; `core/worn.py`'s
   (Wave 109) is the ALL-STUB one; `core/priest.py`'s / `core/mhitu.py`'s
   are the mixed-prose ones.
2. The C clone is at `NetHack/src` RELATIVE TO THE WORKSPACE ROOT
   (`/Users/topik/llm_workspace/NetHack/src`) -- `rust__read_source_lines`
   takes workspace-relative paths and rejects `../NetHack/...`.  Never
   read a C file whole; the symbol spans are in
   `nethack_index/symbols/*.json`.
3. The mutation-check discipline (§4) applies to every new gate: neuter
   it, run the keyword, restore, re-run.  **A keyword filter can miss
   the pin that catches the mutation** -- run the WHOLE new suite's
   keyword for the check, and finish with the no-paths whole-suite run
   before declaring a round green.  (Comments-only marking waves do no
   mutation check.)

## 4. Key discoveries (lessons that still bind)

**House rules**

- **Verified tests are ground truth; a failing test is a core defect.**
  When a pinned test disagrees with a C-faithful core, C wins: the test
  is re-grounded, documented with the C span, never silently.
- **The 0-based `randint(0, n - 1)` convention is a house rule.**  For
  `core.rnd.Rng` it *is* C's `rn2(n)`; use the module's `_rn2()`
  adapter and grep for `randint(1,` as a bug class.  `conftest.SeqRng`
  returns presets verbatim and has no `rn1` / `shuffle` (write a local
  stand-in); an empty `SeqRng` is the tripwire for a draw-free path.
- **A test that only asserts "a hit happened" tests nothing** -- pin
  die boundaries; every latent fix needs a mutation check.
- **A masked gate is a fact, not a failure**: ask what the gate-OFF
  path does before writing a gate pin; a redundant gate's mutation is
  masked (record it).
- **C's `rnl()` / `rn2()` cannot be called on the demo cave's rng**
  (`random.Random`): new code that can run on the demo map draws
  duck-typed through `randint(0, n - 1)` (`core.detect._rnl`,
  `core.throw._rnd` precedent).
- **An empty grep result is a fact; never re-issue the same query.**
  There is no `is_hero()` function -- the hero is a `Monster` with the
  `is_hero` FIELD; the hp fields are `hp` / `max_hp`, the meal counter
  is `meating`.
- **Docs are not evidence -- grep the tree**; and a dead round's docs /
  prepared handoff are a hypothesis, not a fact (`git status` first).
- **A session can die after writing code but before committing**:
  recovery is verify (pytest / mypy / flake8 / black), read every diff,
  fix-forward, commit; trust the tree, not the docs.
- **Damage/state changes go through the producer→event pattern**:
  producers emit `DamageEvent` / `StatusEvent` / ... intents and
  `core.rules.process_events` / `run_effects` apply them; draws stay at
  C's call sites so the SeqRng suites count them.
- **A generator producer's ENTIRE callee chain must be pure**; a
  generator that delegates to another generator must flush its scratch
  batch first (`yield from _apply_now(events)`), and every generator
  must flush BEFORE every `return`.  A test that re-applies a returned
  list with `process_events` double-applies -- re-ground it.
- **A `StatusEvent` intent needs a `message` flag** when a producer
  speaks its own line.
- **`world.monster_at` returns the HERO** (it scans `world.actors`;
  C's `m_at` never does) -- every C `m_at` call site must filter
  `is_hero`; it also filters by `lev` (`make_monster`'s default `lev`
  is 0 -- set `lev=1`, and note its id derives from the kind so two
  same-kind fixtures collide).
- **C's `an()` is a real function** (`core.hacklib_inflection.an`,
  objnam.c 2138) -- use it for articles, never a hand-written table.
- **`dataclasses.replace` on a `PerMonst` row** is the way to build a
  fixture with a custom attack table / flag bits (the dataclass is
  frozen); `burnarmor` draws even for a bare monster (its 5-way slot
  pick precedes `which_armor`) while `erode_armor` early-returns.
- **Fixture facts:** `make_monster` needs a kind with a MONSTER_STATS
  row (or explicit hp / max_hp / ac); a hand-built item needs its real
  `oclass` and the coarse `ObjectType` for `otype` (fine identity via
  `core.objects`); a bare `make_world` has no vision matrix (run
  `vision_recalc`, then force `viz_clear` -- the `_fill_sight` helper
  in `tests/test_monmove.py` is the pattern).
- **The port's `doname` ALWAYS carries the BUC word for a fresh object**
  ("an uncursed boulder") -- C's implicit-uncursed gate is unported;
  pin the port's rendering, not C's (a documented divergence).
- **`shotlimit` / the shot counter are values, not globals** (C's
  `gm.m_shot` becomes data threaded through the call chain).
- **A `SKIP:` marker must be ONE line and its `needs` field a SINGLE
  token** (`needs <token>`, no space; the note is the rest of the
  line) -- `tests/test_skip_markers.py` fails otherwise.
- **Marking-pass lessons (batch 2):** the audit's site counts have
  under-counted every module so far -- verify every span against C
  before writing the row; a module's "named skip" prose bullet list
  usually folds whole arm chains into single bullets; when a batch
  marks a module, its "named skip" prose goes with it (the ledger is
  the record; the prose may point at it); comments-only waves do NO
  mutation check.
- **A module's docstring C spans are as stale as its prose (Wave 104):
  kick.py's STUBs block cited five spans that were ALL wrong (off by
  ~300 lines -- the docstring was written against an earlier C read)
  -- read the C symbol index
  (`nethack_index/symbols/<file>.json`) FIRST and re-derive every
  span from it; the index's `span` arrays are exact.**
- **`filesystem__edit_file` is ALL-OR-NOTHING (Wave 105): ONE edit
  whose oldText misses aborts the WHOLE list -- nothing is written,
  and the tool's error echoes the file's actual text at the closest
  lines.  Copy the missed line from that echo verbatim (the
  docstrings' line wrapping is the trap -- a bullet's continuation
  lines carry the indent, a function's do not), re-send the whole
  list, and verify with the next call's diff.  Never assume the
  earlier edits of an aborted call landed.**
- **The marker grammar's `cfile` field is `.c`-only (Wave 107):
  `MARKER_RE` (tools/list_skips.py) matches `[A-Za-z0-9_]+\.c`, so a
  row anchored at a HEADER (`mondata.h 143`) or written without a
  numeric span (`talk.c dotal`) is malformed and
  `tests/test_skip_markers.py` fails the whole ledger -- anchor at
  the nearest `.c` call site and carry the header span in the note.
  The gate caught both this wave; run `keyword=skip_marker` right
  after the FIRST batch, not just at the end.**
- **Batch 3's grep shape (Wave 108): `simplegrep__grep "named skip"`
  over `core/` hits BOTH ledger-row notes and leftover prose -- a
  row's note carries the same words, so check the line does NOT
  start (after `#`) with `SKIP:` before converting it.  A module
  already marked (dogmove / invent / mthrowu / monmove / zap /
  throw / kick / shk / scrolls / mhitm / mhitu) only needs its
  NON-row prose checked; the STUB-list prose of an UNMARKED module
  (next: `uhitm.py`) is the batch's biggest single item.
- **A 5.9k-line C file cannot be read whole (Wave 107): shk.c is
  beyond the read-whole lesson's reach -- read it SPAN BY SPAN from
  the symbol index (one `rust__read_source_lines` call per cluster
  of functions, context_after sized to the next function's head).
  The index's spans are exact; the docstring's are not (ten stale
  spans this wave, all one-line drifts at the tails).**
- **Marker grammar in practice (Wave 104):** a marker must fit on ONE
  physical line -- a WRAPPED row's note is silently TRUNCATED at the
  line break (the grammar reads one line; the row counts but the tail
  is lost -- this wave caught and fixed it, every row is one line).
  The `needs` token may carry dots / hyphens / plus / underscore
  (e.g. `ecmd-fail`, `gold-doname`) but no spaces; `--check`'s MAYBE_RE
  only trips on a line STARTING (after `#`) with `SKIP:`, so a prose
  line that merely mentions the word is safe, but a docstring bullet
  that starts its line with `SKIP:` and then wraps IS one marker --
  keep it one line.
- **The docstring's C-span block is stale in a SYSTEMATIC way
  (Wave 106): mhitm.py's module docstring cited every function one
  line ABOVE its index span -- the prose counted the `staticfn` /
  declaration line, the index counts the function-ENTRY line.  Read
  `NetHack/src/mhitm.c` whole ONCE (1514 lines, one call) when a wave
  marks the module its docstrings describe: every intra-prose span
  ("the stoning head 1032-1057") is then verifiable, and Wave 106's
  ~15 drift corrections all came from that one read.  A small module
  can still be read whole; only the 3k+ line files need the index.
- **`filesystem__edit_file` misses on CASE as often as on wrapping
  (Wave 106): two of three aborted batches were a lowercased first
  word ("the live subset" vs "The live subset") or a dropped
  backtick pair; the tool's echo shows the exact line -- copy it
  verbatim.  An edit whose oldText == newText is ALSO a miss (no-op
  edits abort the batch too -- drop them).**

**Tooling (this environment)**

- `mypy_check__run_pytest`: omit `paths` (the runner's sandbox root
  does not match the workspace, so `paths=` usually reports "file or
  directory not found"); select with `keyword=` -- a SUBSTRING match
  across the whole suite (it also runs a throwaway diagnostic whose
  name matches -- retire it before the final run).  Always finish with
  the no-paths whole-suite run (~15-20 s); a keyword run hides fixture
  bugs.  Failure output truncates the TAIL of a long assert message:
  collect facts into a small scalar list, `assert not facts,
  str(facts)`, important facts first.
- `mypy_check__run_pyflakes` runs from the workspace root (no project
  config) and ignores E501 only: pass the CHANGED files.  It reports
  pre-existing E203 noise in `core/hacklib_inflection.py`,
  `core/isaac64.py`, `core/vision.py`, `tests/test_breatha.py` -- do
  not "fix" those (black would revert).
- `mypy_check__run_black` REFORMATS the files it is given (it moves the
  closing `"""` of a docstring onto its own line after `SKIP:` rows are
  added -- expected; putting the closing `"""` on its own line by hand
  skips the reflow): run flake8 and the tests AFTER black.
- `filesystem__edit_file`: exact match of the whole line(s) in oldText
  (copy the tool's "closest text" echo when it misses); ONE bad edit
  aborts the WHOLE list (nothing written -- re-send fixed); edits apply
  in order; an EMPTY oldText inserts at the TOP of the file; `\u2014`
  escapes work for the em dash; dryRun previews.
- `filesystem__read_file` cannot take `head` and `tail` together;
  `filesystem__append_file` can leak its own tool markup into the file
  -- avoid it, use edit_file / write_file, end files with a newline.
- The workspace the tools see is `/Users/topik/llm_workspace` (NOT
  `/home/topi/llm_workspace`, which a user prompt may quote -- every
  `filesystem__*` / `simplegit__*` / `simplegrep__*` call resolves
  against the former; `simplegit__run_git_status` wants
  `project_root="pyhack"`, absolute paths are rejected).
- No shell-execution tool: `tools/list_skips.py` cannot be run (the
  validator is `tests/test_skip_markers.py`, `keyword=skip_marker`),
  and `nethack_index/tools/generate_index.py` cannot be run either
  (INDEX.md is still the 2026-10-28 run -- run it on a writable
  checkout).  There is no delete tool: move strays with
  `filesystem__move_file` to `/Users/topik/llm_workspace/.trash`.
- Counting markers without a shell: write a THROWAWAY
  `tests/test_zz_tmp_*.py` that imports `tools/list_skips.py` and
  `assert False` with the counts in the message, then move the file to
  `.trash` (a source line whose lstrip starts with `#` is a code-site
  marker; a docstring row does not; `tests/` is excluded from the
  ledger scan).
- `simplegrep__grep`: `max_matches` is a hard cap (pass an explicit
  40 / 60 / 120); no multiline regex (a `\n` in the pattern returns
  empty); it also matches inside `__pycache__/*.pyc`; it DOES work on
  the C clone (`/Users/topik/llm_workspace/NetHack/src`).  C macros
  live in `NetHack/include/*.h`, not in `src/`.
- `rust__read_source_lines` takes workspace-relative paths
  (`pyhack/...`, `NetHack/...`) with `context_before` /
  `context_after` up to 200 each.  (In some sessions its root was
  wrong and every call failed with a cargo-check error naming another
  root -- then fall back to `filesystem__read_text_file` head/tail or
  `simplegrep__grep` with before/after.)
- `simplegit__run_git_log` can go stale right after a commit; trust
  `.git/refs/heads/main` or `git show <sha>`.
- **`filesystem__edit_file` is ALL-OR-NOTHING and the Wave-105 lesson
  bit again (Wave 120): a batch whose ONE oldText misses (a line
  rewrapped by black, a comment word) writes NOTHING -- re-copy the
  echo's closest lines verbatim and re-send the whole list.  Also:
  `conftest.make_world` only packs HERO-side items (an item whose
  `carrier` is a MONSTER id must also be appended to that monster's
  `inventory` by hand in a fixture), and `invent.delobj` is IDEMPOTENT
  -- an end-state pin cannot catch a dropped double-useup skip (the
  Wave-120 masked mutation; mark such a gate masked, don't fight it).
- The shape tripwires are load-bearing and fast: adding a field to
  `You` fails `test_monster_shape.py`'s YOU_FIELDS pin and the
  tokenizer's bare-access scan -- file the field in BOTH that list and
  conftest's `YOU_FIELDS` in the same wave (Wave 120 did; the failure
  message names the exact list).  **The bare-access scan is stricter
  than it reads (Wave 121): every `.<FIELD>` of a You field must sit
  on a LITERAL `you(...)` call -- an alias like `u = you(mon)` then
  `u.uedibility` FAILS the scan (the tokenizer checks the two tokens
  before the field, not data flow); write `you(mon).uedibility`
  inline.**  And `conftest.make_world` now defaults a `You` extra
  onto a hand-built hero Monster (a bare `Monster(is_hero=True)`
  fixture has `you is None` and `you(mon)` ASSERTS -- Wave 121's
  first food_detect run hit exactly that).
- The pytest runner can serve a STALE copy of a just-edited file (test
  or core): a `filesystem__move_file` rename forces a fresh load, and
  an `inspect.getsource` diagnostic inside a throwaway test settles
  stale-vs-real.  **Wave 126's correction (REINFORCED by Wave 129):
  the runner is NOT stale -- it runs the CURRENT workspace files (the
  sandbox is /work, synced; Wave 129 settled it with
  `inspect.getsource` AND a raw `open()` of the live function's
  `co_filename` in the SAME run -- both showed the just-edited code).
  Wave 129's "impossible" cursed-summon failure was the TEST's own
  stand-in answering `randint(4, 6)` with a raw preset 0 (the 0-based
  house rule broken -- the summon loop ran ZERO iterations and the
  production code was never reached).  When a test "cannot" pass,
  suspect the TEST's assumption first: the wave's three "impossible"
  failures were (1) a hand-built scroll
  fixture carrying NO oclass / otyp (C's `sobj->oclass` read needs the
  table fallback AND the port's scroll_type tag), (2) `tiles[y][x]`
  indexing (y FIRST -- `tiles[0][3]` is row 0, column 3, not column
  0), (3) `make_map(walls=...)` is on make_map, not make_world.  The
  decisive tool was a THROWAWAY diagnostic test with a deliberate
  `raise RuntimeError(f"DIAG ...")` inside the production function --
  it prints the live values and settles stale-vs-real in one run.
  `sys.settrace` line-tracing a function also works (frame.f_locals
  per line) when the value must be seen mid-function.
- **An all-zero rng stand-in MASKS a probability gate (Wave 126):
  `ZeroRng` (every draw 0) cannot tell a scrambled map from a clean
  one -- the cursed-mapping cnf gate's mutation survived it.  A
  CYCLING stand-in (`CycleRng`: the k-th rn2(x) answers k % x) makes
  the 1-in-n gate actually skip; write such a gate's pin against the
  cycling stream.  Related: conftest's `SeqRng` POPS its presets (an
  exhausted SeqRng raises IndexError -- a whole-map walk needs a
  stand-in that answers every draw).
- **A hand-built Item fixture carries NO oclass / otyp** (both default
  0 = C's RANDOM class): any C read of `obj->oclass` / `obj->otyp` in
  a ported function must fall back to the object TABLE
  (`object_type(otyp).oclass`) or the port's own type tag
  (`scroll_type` / `potion_type` / ...).  Wave 126's `_seffect_magic_
  mapping` is_scroll gate is the template (all four arms).
- **C's draw order is the SeqRng pin's draw order (Wave 127): a gate
  die drawn BEFORE the effect dice must be fed FIRST in the preset
  list** -- the crystal ball's impairment gate (`rnd(oops)` at 1218)
  is drawn before the impair / arm dice, and three "impossible"
  test failures were the TEST feeding the wrong order, not a stale
  runner.  Related: C's DEADMONSTER is the port's `alive` FIELD -- a
  hand-built `hp=0` monster still counts as LIVE (set `alive=False`).
  And the OBJECTS table calls the crystal ball a **glass orb**
  (plural): the doname-rendered lines read "glass orb" / "A glass orb
  implodes!" -- pin the TABLE's name, not the enum's.
- **`magic_map_background` is a NO-OP on a square whose memory glyph
  already matches** (the `glyph_is_unexplored or glyph_is_cmap` gate,
  display.py): a furniture_detect pin of the "already shows" arm
  needs a memory glyph that EQUALS the square's background glyph (a
  fountain pre-painted with S_fountain), not just "some cmap glyph".
- **A fresh world does NOT pre-know ring names (Wave 128): the ring
  rows carry `name_known=False` and `o_init` shuffles the descrs
  ("engagement ring" for RIN_SEE_INVISIBLE and friends), so C's
  `oc_name_known` is genuinely FALSE and `charge_ok`'s ring rung is
  unreachable on a hand-built fixture until the test adds the otyp to
  `world.obj_tables.name_known`** (the test's `_discover_ring_type`
  helper -- the discovery the identification system writes).  Do not
  trust "the table knows it" -- check `type_name_known(world, otyp)`
  in a throwaway diagnostic first.  Related (Wave 128): C's draw
  order again -- `recharge`'s ring arm draws the `s` die (804)
  BEFORE the destruction lottery (808), so a cursed / blessed pin
  feeds `-rnd(2)` / `rnd(3)` first; the port's `_yname` carries the
  STORED name only (no in-use suffix -- the glow family's standing
  approximation), so a fixture's `name` is what the line reads;
  `test_scroll.py` already had a `_ring()` helper (the remove-curse
  worn-ring fixture) -- name new helpers distinctly (`_pack_ring`).
- **A ledger row's "unreachable until X" premise can be WRONG
  (Wave 128): the `charge_ok` ring rung's rows said "needs
  identification" -- but `oc_name_known` is the `o_init` per-game
  discovered set, not the Wave-119 `Item.known` flag, and every ring
  row carries `oc_charged`, so the rung landed whole.**  Re-derive
  the premise from the C and the port's tables before treating a row
  as blocked; the wave's first diagnostic settled it in one run.
- **A test rng stand-in that answers presets verbatim breaks the
  0-based house rule in BOTH directions (Wave 129): conftest's
  `SeqRng` answers `preset % x` (it IS a C `rn2()` stream), so a
  local stand-in must too -- `rn2(x)` = `preset % x`, `rnd(x)` =
  `rn2(x) + 1`, `randint(a, b)` = `a + rn2(b - a + 1)`.  A verbatim
  `randint` answers a C-shape caller (a `rn1(3, 4)` count) with an
  out-of-band value (0 → a zero-iteration loop) and the production
  code is NEVER reached -- the failure looks "impossible" because
  the trace never enters the suspect code.  When a traced line count
  disagrees with the draw count, check the stand-in's protocol before
  the production code.
- **Flake8 is a test (Wave 129): F821 caught `DeathEvent` missing
  from scrolls.py's imports -- the self-genocide arm had NO test and
  would have NameError'd at runtime.**  Run flake8 on every changed
  file BEFORE trusting "the suite is green"; an untested arm's
  NameError is invisible to pytest.  Related: a `del a, b, c` line
  meant to mark unused parameters can delete a parameter the body
  still reads (`_seffect_amnesia`'s `del world, mon, scroll` vs
  `is_hallucinating(mon)` -- UnboundLocalError).
- **The hero's hallucination state is the FIELD `hallucinating`
  (Wave 129), not `hallucination`** -- `is_hallucinating(mon)` reads
  `m.hallucinating`; a fixture that sets a near-miss name sets a
  plain attribute and the gate reads FALSE silently (no shape
  tripwire fires on a non-`You` field).
- **Pinning an untested arm can expose DEAD production code
  (Wave 130): the self-genocide arm compared `mon.mnum == mndx`, but
  the port's hero carries its species in `mdata` with `mnum` staying
  -1 -- the arm could never fire for a real hero.  C's compare is the
  ROW identity (`ptr == gy.youmonst.data`, read.c 2991); the port's
  fix is `mon.mdata is ptr`.  The lesson generalises: when a C
  compare names a permonst ROW, check which PORT field actually
  carries the row identity (mdata) before writing the pin -- and the
  hero's own species (human) is G_NOGEN in BOTH tables, so it can
  never be a band-scan / rndmonst pick; C reaches self-genocide only
  through the typed prompt or a cursed free pass landing on the
  hero's row.  Related: C's `if (killplayer) {...done()}` arm
  FALLS THROUGH to `kill_genocided_monsters()` (2994) -- an early
  return in the port skips a walk C runs on both arms.
- **C's `run_regions` ageing pass decrements a ttl the expire pass
  JUST reset (Wave 131): C 436's `if (ttl > 0) ttl--` runs on the
  SAME turn the expire pass reset the ttl to 2, and the hero-in-cloud
  effect call runs too -- the "here's the trick" reset survives one
  turn less than it reads.  The port keeps C's arithmetic exactly; a
  "cleaner" reading (the reset survives the turn) failed the pin.
  Related: a whole-map growth loop (the cloud's BFS) draws once per
  direction per square -- `SeqRng(0)` is ONE preset and the shuffle's
  fourth draw IndexErrors; use an every-draw stand-in (ZeroRng /
  CycleRng).  And C's `add_region` runs BEFORE the enveloped test
  (1195 vs 1197) -- a port that appends after the test never prints
  the line.
- **A masked mutation needs a STRENGTHENED pin, not a different
  mutation (Wave 132): the trap monster arm's newcham-dropped mutation
  SURVIVED an `mnum`-only pin -- the `run_effects` driver applies each
  batch the producer yields, and `newcham`'s own mutation is
  side-effect, so dropping the CALL changed nothing the pin read.  The
  fix was the pin: assert the effect's OBSERVABLE (the NC_SHOW_MSG
  "turns into a" line + the in_sight voice line).  Related (Wave 132):
  a `can_see`-gated line needs `vision_recalc(w)` in the fixture first
  (the bare world has no vision matrix -- the test_traps._seen
  pattern); and `TRAP_TTYPS` is the PORT's own ttyp order (its comment
  says so), so a new trap type takes the next free port bit, not C's
  trap.h number.
- **A tracer must be returned from the top-level call too (Wave 129):
  a `sys.settrace(tracer)` whose tracer returns None for frames it
  does not special-case sees ONLY the module-level calls -- the
  effect function's lines never appear and the trace looks like the
  code was never entered.**  Return the local tracer from every frame
  you want to follow.

## 5. Next steps

**THE NEXT WAVE IS THE POLYMORPH WAVE'S PHASE-E PER-MODULE ARMS
(the system + all four callers LANDED as of Wave 132; the
`worn.can_wear` form checks LANDED as Wave 133, 2874 green; CHANGES.md
carries the wave records).  What is LEFT, in order:**

1. **The per-module Upolyd arms + the "no polymorph" docstring
   closures** -- the plan's §4 item 10 rule: each arm lands as its
   caller needs it, and the docstring line becomes "polymorph is
   ported; the arm is the caller's".  The live rows to keep an eye on
   (they are why `LANDED_SYSTEMS` has NO polymorph entry yet): kick
   .py's `dokick.c 183-223` Upolyd AT_KICK loop, scrolls.py's
   `read.c 2929-2931` Unchanging self-genocide row, monmove's
   polymorph re-reads (mon.c 1636-1638 / 1717-1718, monmove.c 1745),
   dogmove's polyfood / vampshifter rows, mthrowu's
   `m_lined_up` concealment arm, invent's `hack.c 4313-4323`
   weight_cap arms, zap.py's `zap.c 4507-4510` unaffected arm.
   When the LAST of them closes, add the `polymorph` / `poly` entries
   to `LANDED_SYSTEMS` in the same commit (the oracle-map test fails
   on a key with no rows -- the Wave-118 rule).
2. **THEN the rest of the queue** (ARCHITECTURE.md item 4's own
   hand-offs included): the monster-AI residues, the genesis residue,
   PLAN-SPLEV.md, the endgame surface and the gods, one home per C
   function, and the ring / `#adjust` / loot-menu residue.  The L3
   trampoline (`mmove` / `_monster_turn` as generators) stays
   deliberately deferred (PLAN-MHITM-PURE.md §6).

**Wave-133 fixture notes (for the next polymorph-adjacent wave):**
the form-row fixtures rebuild a `PerMonst` through
`dataclasses.replace` (the row is frozen; the `mnum` / `mdata` pair
must be set TOGETHER -- test_polymorph's module-docstring rule); the
`_poly_form` helper in `tests/test_worn.py` is the pattern, including
the size-override divergence note.  `PM_MINOTAUR` lives in
`core.mondata_data` (NOT `core.monst_defs` -- that module's PM_ block
is a partial anchor set; `PM_NAMES.index(name)` is the general
recipe).  The snake / minotaur C rows are nohands -- a polymorphed
hero in those forms is refused ALL armor by the port's whole-form gate
(the recorded divergence); a pin that needs their slithy / horn arm to
answer must say so.

**The `--retired` step is DONE (Wave 118), the marking pass is DONE
(Wave 117), the identification system part 1 is DONE (Wave 119), the
gold-detection scroll + the detection-map group are DONE (Wave 120),
the food-detection scroll is DONE (Wave 121), the all-class
`object_detect` core is DONE (Wave 122), the potion of seeing is DONE
(Wave 123), the appearance layer's `doname` BUC gate is DONE
(Wave 124), `object_detect`'s detector-gated arms are DONE (Wave 125)
and the map-overlay display half (`do_mapping` / `show_map_spot` / the
magic-mapping scroll) is DONE (Wave 126 -- the `read.c 2102-2154` row
is CLOSED), the crystal ball (`use_crystal_ball` /
`furniture_detect` / `monster_detect` / `crystal_ball_vision`) is
DONE (Wave 127), the `oc_charged` ring rungs are DONE (Wave 128), the
scroll of genocide + the scroll of amnesia are DONE (Wave 129), the
self-genocide arm's missing test is CLOSED (Wave 130) and the
stinking cloud -- the LAST scroll STUB, on the port's first gas-cloud
/ region machinery (`core.region`) -- is DONE (Wave 131): the scroll
`seffects()` queue is EMPTY.  Stay on the feature queue: the
polymorph wave's phase-E leftovers are THE next wave (ARCHITECTURE.md
item 4 -- the system itself LANDED, Wave 132).**
The candidate shortlist is `tools/list_skips.py --retired` (the
histogram is in Wave 118's CHANGES entry).

1. **The scroll STUB queue is EMPTY (Wave 131)**: every ported
   `seffect_*` handler has landed -- the stinking cloud was the last
   (see §2; `core.region` is its home, the gas-cloud subset of
   region.c).  The wave's named skips that a LATER wave may want to
   revisit: the region-rects / monster-list machinery (the port scans
   squares -- fine until a level carries many clouds), the
   `clear_regions`-on-level-change hook (World.regions is a World
   field today; a goto_level hook must clear it -- the field's
   comment says so), the fog-cloud ttl arm, the towel halving, the
   `region_dialogue` per-turn lines (the breathing wave), and the
   getpos prompt layer itself (the decision-5 collapse -- the hero's
   own square -- would reopen every prompt collapse with it).
   The
   potion of seeing's non-hero
   drinker arm, a no-op since Wave 123, reopens with a monster-AI
   quaff arm.  The detector arms' dormant leftovers stay named skips
   (strange_feeling's trycall / flags.beginner, observe_object's
   Hallucination guard -- o_init.c 447, apply_discovery takes no
   actor); C's defchars class ladder stays the front-end's (the
   `defchars` ledger row).  The ring rung's own leftovers stay named
   skips: C's otense agreement (the `vtense` row), the cursed
   `costly_alteration` (the `shop-billing` row), and the getobj
   prompt's refusal of an UNIDENTIFIED ring pick (the port's
   EXCLUDE_SELECTABLE collapse keeps the item reachable -- the
   documented divergence, pinned by
   `test_charging_unidentified_ring_still_charges_when_picked`).
2. **Then the rest of the queue**: the polymorph wave's phase-E
   leftovers (PLAN-POLYMORPH.md -- see the numbered list above), the
   monster-AI
   residues, the genesis residue, PLAN-SPLEV.md, the endgame surface
   and the gods, one home per C function, and the ring / `#adjust` /
   loot-menu residue.  The L3 trampoline (`mmove` / `_monster_turn`
    as generators) stays deliberately deferred (PLAN-MHITM-PURE.md §6).

**The feature queue is ARCHITECTURE.md's "Suggested next steps"**: the
polymorph wave's phase-E per-module arms (item 4 -- THE next wave;
item 9's `can_wear` form checks LANDED as Wave 133), the monster-AI
residues, the genesis residue, PLAN-SPLEV.md, the endgame surface and
the gods, one home per C function, and the ring / `#adjust` /
loot-menu residue.
The L3 trampoline (`mmove` / `_monster_turn` as generators) stays
deliberately deferred (PLAN-MHITM-PURE.md §6).

**Housekeeping (every wave):**
- keep this file to these 5 sections; §2 carries the CURRENT wave (and
  at most the previous one) -- per-wave history goes to CHANGES.md;
- keep every PLAN status header and `done/README.md`'s tables in sync
  in the same commit; the per-wave definition of done is
  ARCHITECTURE.md's "Definition of done for a wave";
- `nethack_index/INDEX.md` is regenerated when the wave changed the
  pyhack tree (still open -- see §4's tooling note).
