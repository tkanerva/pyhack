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

**H1b-2c-iv LANDED (this session) -- see §2n. THE IMMEDIATE TASK: PLAN-ITEMS phase H, wave H2 -- the transforms / revival / terrain family (cancel_item / cancel_monst / drain_item / poly_obj / polyuse / create_polymon / revive / revive_egg / unturn_dead / melt_ice / fracture_rock / break_statue / the location probes; the melt-ice timer waits for PLAN-STATE phase 0/C -- land the timer-free arms and keep the timer a named skip), then H3 (the wish: makewish / wishcmdassist / wish_history_* / item_what / spell_hit_bonus).**  PLAN-
EQUIPMENT phase B is DONE (B1 `32e9515`, B2 `86330d1`; ledger
**2004 rows / 461 tokens**, suite **5886 passed / 64 skipped**).
The phase-A/B prerequisites are landed.  Grounding found H1 as
planned is partly landed already, so it splits into three waves,
in order:

0. **H1a (this session) -- the dispatch ends in `core/zap.py`**, all
   pure or intent-driven, all pinned in `tests/test_zap_h1a.py`:
   `zappable` (2530-2536, WAND_WREST_CHANCE 121 / WAND_BACKFIRE_
   CHANCE 100, charges the Item.spe), `learnwand` (123-151, over
   `o_init.discover_object` / `observe_object` on `world.obj_tables`
   + `exercise(A_WIS, TRUE)` only via `weffects`' disclosure arm),
   `zapnodir` (2553-2616: LIGHT via `scrolls.litroom` +
   `lightdamage`, SECRET_DOOR via `detect.findit`, STASIS (World.
   stasis_until, new field), CREATE_MONSTER via
   `makemon.create_critters`, WISHING (named skip: `makewish` is
   H3), ENLIGHTENMENT via `do_enlightenment_effect`), `zapsetup` /
   `zapwrapup` (3428-3441, `World.obj_zapped` scratch flag),
   `do_enlightenment_effect` (2538-2546: "self-knowledgeable" +
   `exercise(A_WIS, TRUE)`), `backfire` (2619-2628, `d(spe+2, 6)`
   -> `DamageEvent` + `useupall` + `exercise(A_STR, FALSE)`),
   `skiprange` (3592-3602), `exclam` (3560-3567) + `hit`/`miss`
   (3569-3590, the `_hit_line`/`_miss_line` rendering folded -- do
   NOT duplicate), `maybe_explode_trap` (3607-3637:
   `dig.undestroyable_trap` / `is_magical_trap` / `deltrap`,
   explosion via `scrolls.explode_generic` driven by `run_effects`,
   `World.trap_at` lookup), `resist` (6113-6172, the alev/dlev
   lottery, damage halved, `DamageEvent`), `ubuzz` / `buzz`
   (4772-4782, thin `dobuzz` wrappers), `ubreatheu` (3030-3036:
   `dtyp = 20 + adtyp - 1`, `zhitu` with `flash_str`), `boxlock_invent`
   (2700-2716: boxes are `Is_box` LARGE_BOX/CHEST carried by the
   hero; the `boxlock` mechanics are a named skip -- no `boxlock`
   exists in `lock.py`, `Is_box` lives at lock.py:202).  `dozap`
   itself is NOT a wave here: its getobj / getdir / shop halves
   stay named skips; `use_wand` stays the entry point.  Ledger
   rows this closes: `zap.c 2552-2628` (zapnodir/backfire),
   `zap.c 2538-2546` (do_enlightenment_effect), `zap.c 6113-6172`
   (resist), `zap.c 3592-3602` (skiprange), `zap.c 3560-3590`
   (exclam/hit/miss), `zap.c 4772-4782` (ubuzz/buzz), `zap.c
   3428-3441` (zapsetup/zapwrapup).  Rows that stay open, narrower:
   `zap.c 2640-2697` (dozap), `zap.c 3428-3490` (`weffects` itself
   is H1b), `zap.c 2132-2520` (bhito/bhitpile -- H1b), `zap.c
   2718-3155` (zapyourself/zap_steed/lightdamage -- H1b).
1. **H1b-2 -- bhitm / zapyourself / bhito / bhitpile / zap_map /
   zap_updown / weffects** (H1b-1 landed `lightdamage` /
   `release_hold` / `zap_steed`'s teleport arm / `boomhit` -- see
   §2b).  The 415-line `bhitm` switch needs H2's poly/cancel
   arms; land the damage arms now, keep poly/cancel as named
   skips; `zap_map`'s engraving arms over `engrave.engr_at` /
   `wipe_engr_at` / `del_engr` are in reach.  `zap_updown` and
   `zap_map`'s drawbridge/stairs arms stay named skips.  `dozap`
   stays a named skip (getobj / getdir / shop halves).
2. **H2 -- transforms, revival, terrain** (cancel_item /
   cancel_monst / drain_item / poly_obj / polyuse / create_polymon /
   revive / revive_egg / unturn_dead / melt_ice / fracture_rock /
   break_statue / the location probes).  The melt-ice timer waits
   for PLAN-STATE phase 0/C -- land the timer-free arms and keep
   `melt_ice`'s timer a named skip.
3. **H3 -- the wish** (makewish / wishcmdassist / wish_history_* /
   item_what / do_enlightenment_effect / spell_hit_bonus / ubuzz).
   `do_enlightenment_effect` lands in H1a; `spell_hit_bonus` is
   already ported (`zap.py:1101`); keep `makewish` gated on a
   `World.wizard` flag (default False, the create_particular
   precedent) if the front-ends cannot ask.

**2e. WAVE PLAN (H1b-2a -- zapyourself, grounded 2026-12-29, this session).**
H1b-2 is too large for one wave (bhitm / zapyourself / bhito /
bhitpile / zap_map / zap_updown / weffects).  Split: **H1b-2a =
`zapyourself` (zap.c 2718-3027)** first -- the most self-contained
switch, whose damage arms reuse the landed lightdamage / flashburn /
destroy_items / burnarmor / explode_generic and whose hero-prop gates
read `has_property`.  Then H1b-2b = bhitm + bhito + bhitpile (the
beam-hit switches), H1b-2c = weffects + zap_map + zap_updown.

`zapyourself(world, item, ordinary, rng) -> (damage, events)` -- a
LIST-RETURNING ENTRY POINT (not a producer: it calls apply_damage /
monstseesu / monstunseesu / lightdamage directly, exactly C's inline
losehp / monstunseesu -- the purity gate scans only PRODUCERS, so this
stays outside it, like lightdamage / use_wand).  C returns the raw
SELF-BEAM damage; dozap applies `losehp(Maybe_Half_Phys(damage))`.
The port keeps that split: the beam arms (STRIKING / LIGHTNING / FIRE /
COLD / MAGIC_MISSILE) RETURN raw damage and do NOT apply it; the
inline arms (DEATH ray, FIREBALL explode, the destroy_items /
flashburn / lightdamage tails) apply themselves.  The test stands in
for dozap and applies the returned damage.

LIVE arms (machinery present): WAN_STRIKING/SPE_FORCE_BOLT,
WAN_LIGHTNING, SPE_FIREBALL, WAN_FIRE/FIRE_HORN,
WAN_COLD/SPE_CONE_OF_COLD/FROST_HORN, WAN_MAGIC_MISSILE/
SPE_MAGIC_MISSILE, WAN_POLYMORPH/SPE_POLYMORPH (polyself),
SPE_DRAIN_LIFE (losexp), WAN_MAKE_INVISIBLE (add_timeout INVIS +
_self_invis_message), WAN_SLEEP/SPE_SLEEP (put_to_sleep),
WAN_TELEPORTATION/SPE_TELEPORT_AWAY (tele + the zap_steed gate),
WAN_DEATH/SPE_FINGER_OF_DEATH (nonliving/demon gate + lethal
apply_damage), SPE_HEALING/SPE_EXTRA_HEALING (healup),
WAN_LIGHT/EXPENSIVE_CAMERA (lightdamage + flashburn), and the empty
WAN_DIGGING/SPE_DIG/SPE_DETECT_UNSEEN/WAN_NOTHING no-op arms.

NAMED SKIPS (machinery absent): WAN_CANCELLATION/SPE_CANCELLATION
(cancel_monst, H2), WAN_SPEED_MONSTER + WAN_SLOW_MONSTER (speed-system:
speed_up / u_slow_down), WAN_UNDEAD_TURNING/SPE_TURN_UNDEAD (revival,
H2), WAN_OPENING/SPE_KNOCK + WAN_LOCKING/SPE_WIZARD_LOCK (trap-holding
+ boxlock machinery), WAN_PROBING (probe_objchain, H2),
SPE_STONE_TO_FLESH (fix_petrification + the bhito inventory loop).

Fidelity notes recorded in the code: the death-ray killer text
("shot <him|herself> with a death ray"); the teleport gate reads
`dist2(old_pos, hero.pos) >= 16` (C's distu is SQUARED Euclidean;
the landed zap_steed gate reads Chebyshev >= 16 -- a recorded
divergence to reconcile, zapyourself stays C-faithful); the
self_invis_message See_invisible half rides the potions helper's
existing scope.

**2f. SESSION NOTE (H1b-2a -- LANDED).**  `core/zap.py` gained
`zapyourself` (zap.c 2718-3027), the self-zap tail -- a
LIST-RETURNING ENTRY POINT (not a beam producer; the purity gate
scans only PRODUCERS, like lightdamage / use_wand).  C returns the
raw SELF-BEAM damage and dozap applies `losehp(Maybe_Half_Phys)`:
the port keeps that split -- the self-beam arms (striking / force
bolt, lightning, fire / fire horn, cold / cone of cold / frost horn,
magic missile) RETURN raw damage; the inline arms (death ray's
lethal apply_damage, fireball's explode_generic, the
destroy_items / flashburn / lightdamage tails, sleep / heal / poly /
tele / losexp) apply themselves.  Dispatch keys off the fine
`Item.otyp` through `_otyp_name`; the disclosure tail runs
`learnwand`.  14 live arms, 9 named-skip arms (cancellation /
speed / revival / trap-type / probe-monster / petrification + the
display glyphs + the mummy-wrapping absorb + the sleep draw).
Ledger **1952 -> 1969 rows / 458 -> 459 tokens** (the 2718-3027
header row closed into a LANDED line, 18 finer rows opened, 1 new
token `mummy-wrapping-block`).  22 new pins
(`tests/test_zap_h1b2a.py`); one mutation killed (the striking arm's
`d(1 + spe, 6)` dropped the +1).  Gotchas hit: SeqRng values are the
RAW draws, so `roll(rng, 6, 12)` with 12 twos sums to 24 (NOT 12x3);
`exercise()` draws one `_rn2(2)` per call (budget it); the fire arm's
`burnarmor` walks up to 5 rolls on an armoured hero; `destroy_items`
draws its remainder roll even on an empty pack; `healup` caps at
max_hp (a healing pin needs max_hp > hp); there is no `PM_GOLEM` --
use `PM_IRON_GOLEM` for the nonliving death-ray gate.

**2g. WAVE PLAN (H1b-2b -- bhitm / bhito / bhitpile, grounded this session).**
The three beam-hit switches, ported as ONE wave with the SAME
list-returning-entry-point shape as zapyourself (they apply their own
effects inline; the purity gate scans only PRODUCERS, so all three
stay outside it).  Grounding found most machinery already landed:
resist / learnwand / hit_line / miss_line / exclam / release_hold /
mon_adjust_speed / mon_set_minvis / find_mac / u_teleport_mon /
seemimic / newcham / can_polymorph / heal / _healmon / _mcureblindness
/ _sleep_monst / _wakeup / mdrop_obj / _rloco / hero_breaks / breaks /
items_at / monster_at / role_if / adjalign / more_experienced /
newexplevel / _engulfing_u / monflee / is_undead / is_undead_or_demon /
monhp_per_lvl / spell_damage_bonus / _drli_resisted / is_whirly /
mindless / hides_under / is_obj_mappear / set_mimic_sym /
can_see / could_see / mon_visible.

`bhitm(world, mon, item, rng) -> (ret, events)` (C 159-573) --
C's `ret` is 1 only for the SPE_KNOCK arm (the knock-back); everything
else returns 0.  LIVE arms: WAN_STRIKING/SPE_FORCE_BOLT (d(2,12), x2
knight-with-questart, spell_damage_bonus, resists_magm "Boing!", the
rnd(20)<10+find_mac hit check, seemimic reveal), WAN_SLOW_MONSTER +
SPE_SLOW_MONSTER (mon_adjust_speed -1 + the whirly engulfer expel),
WAN_TELEPORTATION/SPE_TELEPORT_AWAY (u_teleport_mon), WAN_MAKE_INVISIBLE
(mon_set_minvis FALSE + the turns-transparent / vanishes lines),
SPE_HEALING/SPE_EXTRA_HEALING (heal + mcureblindness + the looks-better
line + the healer adjalign / more_experienced), SPE_DRAIN_LIFE
(monhp_per_lvl x2 + _drli_resisted + the mhp/max_hp drain + the killed /
m_lev-- arms), WAN_SLEEP (sleep_monst d(1+spe,12) + slept_monst),
WAN_NOTHING (wake=FALSE no-op), the mimic reveal (disguised_mimic ->
seemimic).  NAMED SKIPS (machinery absent): WAN_UNDEAD_TURNING /
SPE_TURN_UNDEAD (unturn_dead + revive, H2), WAN_POLYMORPH /
SPE_POLYMORPH / POT_POLYMORPH (system shock + newmcorpsenm + bypass,
H2 -- the poly itself stays the landed _zap_polymorph path),
WAN_CANCELLATION / SPE_CANCELLATION (cancel_monst, H2), WAN_LOCKING /
SPE_WIZARD_LOCK + WAN_OPENING / SPE_KNOCK (the trap-holding / boxlock /
saddle machinery), WAN_PROBING (probe_monster, H2), SPE_STONE_TO_FLESH
(petrification).  The wake tail (wakeup + m_respond + hot_pursuit),
the reveal_invis tail (map_invisible) and the learn_it tail (learnwand)
ride the function's own tails.

`bhito(world, obj, otmp, rng) -> (res, events)` (C 2132-2438) --
`res` is C's "affected object" flag.  LIVE arms: the obj==otmp guard,
the SPE_DRAIN_LIFE drain_item stand-in, WAN_TELEPORTATION /
SPE_TELEPORT_AWAY (_rloco), WAN_MAKE_INVISIBLE (no-op), the
slow/speed/nothing/healing res=0 arms.  NAMED SKIPS: WAN_POLYMORPH /
SPE_POLYMORPH (obj_unpolyable / poly_obj / do_osshock, H2),
WAN_PROBING (the container / egg / tin / statue probe, H2),
WAN_STRIKING / SPE_FORCE_BOLT (the boulder / statue fracture, H2's
boulders token), WAN_CANCELLATION / SPE_CANCELLATION (cancel_item,
H2), WAN_UNDEAD_TURNING / SPE_TURN_UNDEAD (revive / revive_egg, H2),
the boxlock arms (boxlock, H2), the uball / uchain arms (no punishment
ball), SPE_STONE_TO_FLESH (stone_to_flesh_obj, H2).

`bhitpile(world, otmp, tx, ty, zz, rng) -> int` (C 2441-2520) --
the pile walk: for each floor item at (tx,ty) call bhito; accumulate
C's hitanything.  The hidingunder skip logic + the statue-trap /
create_polymon / boulder-restack / fill_pit tails are named skips
(their machinery is absent); the walk itself is live.

Draw budgets (SeqRng gotchas, §3.6): the striking arm's `rnd(20)` hit
check draws ONE; `resist()` draws ONE `_rn2(100+alev-dlev)`;
`spell_damage_bonus` draws NONE; `monhp_per_lvl` draws; `_sleep_monst`
draws through `_resist`; `roll(rng, die, times)` is C's d(die, times).
The wake tail draws nothing itself (wakeup is a state clear).

**THE IMMEDIATE TASK (next session): H1b-2c -- `weffects` (3444-3490)
+ `zap_map` (3641-3815) + `zap_updown` (3232-3425).**  Ground first:
read `NetHack/src/zap.c` 3444-3490 (weffects -- the wand -> (ZapEffect,
d6) dispatch the port's `WAND_ZAPS` table already holds), 3232-3425
(zap_updown -- the up/down stair wands) and 3641-3815 (zap_map -- the
map-wand family).  `weffects` is the dispatch the port's `use_wand`
currently bypasses with the reduced `_zap_immediate` walk; landing it
reunifies the IMMEDIATE-wand walk with C's.  `zap_map` / `zap_updown`
need the map-wand / stair-wand machinery (no map wands exist yet --
likely named skips or a small live subset).  Then H2 (transforms,
revival, terrain) and H3 (the wish).

**2h. SESSION NOTE (H1b-2b -- LANDED, committed at `bfec41b`).**  `core/zap.py` gained the
three beam-hit switches -- `bhitm` (zap.c 159-573), `bhito` (2132-
2438) and `bhitpile` (2441-2520) -- all LIST-RETURNING ENTRY POINTS
(the purity gate scans only PRODUCERS, so they stay outside it, like
zapyourself / lightdamage / use_wand).  Dispatch keys off the fine
`Item.otyp` through `_otyp_name`.  `bhitm` returns C's `ret` (1 only
for the SPE_KNOCK arm, a named skip; else 0); `bhito` returns C's
`res` (the "affected object" flag); `bhitpile` accumulates `res` over
the floor pile.  LIVE bhitm arms: striking / force bolt (the
`rnd(20) < 10 + find_mac` hit check, d(2,12), spell_damage_bonus,
resists_magm "Boing!"), slow / speed (mon_adjust_speed + the whirly
engulfer expel), teleport (u_teleport_mon), make invisible
(mon_set_minvis + a new `_knowninvisible` helper over the hero's prop
set), healing / extra healing (_healmon + _mcureblindness + the
healer adjalign / more_experienced / newexplevel), drain life
(monhp_per_lvl + _drli_resisted + the mhp / m_lev drain + the
killed arm), sleep (_sleep_monst d(1+spe,12)), nothing (wake=FALSE).
The wake tail (wakeup + hot_pursuit), the reveal_invis tail
(map_invisible) and the learn_it tail (learnwand) ride the function's
own tails; the emitted DamageEvents are driven through
`process_events` so the mutation lands (the resist / drain-life arms
emit DamageEvents that a bare return would leave un-applied).  Ledger
**1969 -> 1990 rows / 459 -> 461 tokens** (21 named-skip rows opened
in core/zap.py; 2 new tokens `mimic-reveal` + `quest-art`).  16 new
pins (`tests/test_zap_h1b2b.py`); one mutation killed (the striking
arm's `d(2,12)` dropped to `d(1,12)` -- the pin died 5 != 0, restored
by read-back).  Gotchas hit: `ObjectType` has NO `ROCK` member (use
`BOULDER`); `mon_set_minvis(mon, cursed_potion=False)` makes the
monster INVISIBLE (perminvis=1), not visible; `monhp_per_lvl` calls
`rng.rnd(8)` so a drain-life pin needs the real `Rng`, not `SeqRng`;
`resist()`'s third parameter is annotated `ObjClass` (cast
`item.oclass` with `ObjClass(...)` at the call site); the
disguised-mimic healing reveal and the knight quest-art gate are the
two new named-skip tokens.

**2i. WAVE PLAN (H1b-2c -- weffects, grounded 2026-12-29, this session).**
The split is confirmed against the tree: **H1b-2c-i = `weffects`
(zap.c 3444-3490)** first, then H1b-2c-ii = bhit's ZAPPED_WAND
walk, H1b-2c-iii = zap_map, H1b-2c-iv = zap_updown.

`weffects(world, item, dx, dy, dz, rng) -> List[Event]` -- a
LIST-RETURNING ENTRY POINT (like zapyourself / bhitm / use_wand;
the purity gate scans only PRODUCERS).  Dispatch, in C's order:

1. `exercise(A_WIS, True)` FIRST (C 3450) -- ONE rn2(19) draw per
   call (the AVAL cap / polymorph gate may return first).
2. steed arm (C 3451-3453): `u.usteed and oc_dir != NODIR and
   dx == 0 and dy == 0 and dz > 0` -> `zap_steed(item)`; its True
   result sets disclose.  (The port has no dz yet; the gate reads a
   `dz` parameter, default 0 -- the arm stays dormant.)
3. IMMEDIATE arm (C 3454-3465): `zapsetup()`; swallowed ->
   `bhitm(ustuck)`; `dz` -> `zap_updown` (NAMED SKIP, no stair-wand
   machinery); else the beam.  The beam half stays the REDUCED
   `_zap_immediate` walk this wave (the full bhit ZAPPED_WAND walk
   is H1b-2c-ii); `zapwrapup()` rides the tail.
4. NODIR arm (C 3467-3468): `zapnodir(item)` -- disclose stays
   False (zapnodir owns its own disclosure tail).
5. RAY arm (C 3470-3483): `ubuzz(BZ_U_WAND(...), 6)` (magic
   missile 2 dice); disclose = True.  (SPE_DIG -> zap_dig stays a
   named skip; the spell branch `ubuzz(BZ_U_SPELL(...), ulevel/2+1)`
   stays in spells.py -- C's spelleffects builds a pseudo-object and
   calls weffects, the port keeps the split.)

The disclosure tail (C 3484-3488): `disclose` -> `learnwand(item)`
+ `more_experienced(0, 10)` when `was_unkn`.  `was_unkn` reads
`item.otyp not in world.obj_tables.name_known`.

`use_wand` routes through `weffects` (the beam path gains the
leading `exercise(A_WIS)` draw + the disclosure tail).  PIN RE-
GROUNDING: every `use_wand` SeqRng pin must prepend ONE draw (the
WIS exercise) -- test_zap.py, test_zap_intents.py, test_breathb.py,
test_breathc.py, test_experience.py.  Compute the new sequences
from the formula (C wins), never by observing the run.

`ZapCommand` gains NO field this wave (the dz / up-down axis lands
with H1b-2c-iv); `use_wand`'s signature stays unchanged.

Draw budget per zap after the wave: exercise WIS (1) + the beam's
own draws.  Ledger: `zap.c 3445-3490` closes (-> LANDED line);
`apply.c 4008-4093` STAYS open (reduced walk until H1b-2c-ii).
New named-skip rows: the `zap_updown` + `zap_dig` call sites (both
standing tokens).  NO new tokens expected.

**2j. SESSION NOTE (H1b-2c-i -- LANDED, this session).**  `core/zap.py` gained `weffects` (zap.c 3444-3490), the wand / spell effect dispatch C's dozap calls -- a LIST-RETURNING ENTRY POINT (like zapyourself / bhitm / use_wand; the purity gate scans only PRODUCERS, so it stays outside it).  `use_wand` now routes through it, so every zap gains C's leading `exercise(A_WIS, TRUE)` draw + the disclosure tail (`learnwand` + `more_experienced(0, 10)` when `was_unkn`).  Dispatch in C's order, keyed off the real objects-table row (`object_type(item.otyp).dir`): the steed arm (dormant -- no `dz` on ZapCommand yet), the IMMEDIATE arm (zapsetup / swallowed -> bhitm / dz -> zap_updown named skip / else the reduced `_zap_immediate` beam + zapwrapup), the NODIR arm (zapnodir), the RAY arm (`ubuzz(BZ_U_WAND(...), 6)`; a new `WAND_RAY_ZAPS` otyp-keyed table carries the effect + dice count -- C keys the RAY branch off the fine otyp, 3477-3479: the magic-missile wand fires 2 dice, every other ray wand 6, and `WandType` has NO MAGIC_MISSILE member, so the otyp table is the faithful dispatch).  SPE_DIG -> `zap_dig` stays a named skip; the SPELL branch stays in spells.py (C's spelleffects builds a pseudo-object; the port keeps the split).  `_wand_dir(item, otyp)` is the dispatch-key reader: the real table row when the item carries a fine `otyp`, the port's `RAY_WANDS` / `WAND_ZAPS` tables as the fixture fallback (a hand-built wand carries only the coarse `wand_type`).  Ledger **1990 -> 1991 rows / 461 -> 461 tokens** (the 3445-3490 header row CLOSED into a LANDED line; 2 narrower named-skip rows OPENED inside the new function -- the zap_updown call site 3459-3460 (`weffects` token) + the zap_dig call site 3473-3474 (standing `zap-dig` token); no new tokens).  PIN RE-GROUNDING: every `use_wand` SeqRng pin prepends ONE draw (the WIS exercise) -- test_zap.py (5), test_breathb.py (6), test_zap_intents.py (6), test_breathc.py (1), test_experience.py (1) -- computed from the formula (C wins).  5 new pins (`tests/test_zap_h1b2c.py`); one mutation killed (the magic-missile power 2 -> 6 -- the pin died with an IndexError mid-beam), restored by read-back.  Suite **5853 -> 5858 passed / 64 skipped**.  Gotchas hit: the RAY arm initially dispatched off `item.wand_type` (a WandType), but WandType has NO MAGIC_MISSILE member -- the fine-otyp dispatch (C's own) needed the `WAND_RAY_ZAPS` table; the `events.extend(ubuzz(...))` call must sit OUTSIDE the per-branch spec assignment (a branch-local call left the otyp branch driving no beam); the fixture wands carry no `otyp`, so `_wand_dir`'s fallback to the port's tables is what keeps the engine choice identical for both shapes.

**THE IMMEDIATE TASK (next session): H1b-2c-iii -- `zap_map` (zap.c 3641-3815: the engraving subset over `engrave.engr_at` / `wipe_engr_at` / `del_engr`, the probing reveal, the maybe_explode_trap head; drawbridge / map-mem / show_map_spot arms = named skips), then H1b-2c-iv (`zap_updown` 3232-3425: the TRAPDOOR<->HOLE write, the probe-down bhitpile, the stone-to-flesh blood lines; drawbridge / stairs / quest / holding-trap tails = named skips).  Then H2 (transforms / revival / terrain) and H3 (the wish).**

**2k. WAVE PLAN (H1b-2c-ii -- bhit ZAPPED_WAND, grounded this session).**
The immediate task, grounded against the C clone:

`bhit`'s ZAPPED_WAND half (zap.c 3933-3938 / 4008-4093): the per-square
`zap_map` call (zap_map is H1b-2c-iii -- a named skip at the call site;
the terrain re-read at 3937 stays), the monster arm (4044-4051:
`fhitm(mtmp, obj)` -> the bhitm port; non-zero -> stop; else
`range -= 3` and CONTINUE THROUGH the monster -- HANDOFF's "range -= 2"
wording was a dobuzz confusion, C's bhit is 3 at 4050), the bhito
bhitpile half (4059-4061), the door arm (4070-4089 -- ported now, it
is the draw-free doorlock call), the terrain stop (4090-4094) and the
water / wallwater non-stop (3909-3912).  The IMMEDIATE wands (striking
/ cancellation / teleportation / polymorph / undead turning -- the
WAND_ZAPS rows whose dir is IMMEDIATE) route through it; the five RAY
wands stay on dobuzz untouched (no draw-stream change for them).

Draw budget per IMMEDIATE zap: exercise WIS (1) + range rn1(8,6) =
`_rnd(rng, 8) + 5` (ONE draw) + the monster's own (striking: one
_rnd(20) hit lottery in bhitm; the others: their own draws) + bhitpile
(the floor pile at every square the flight passes).

New: `core/lock.py` gains `doorlock` (lock.c 1103-1273) -- the wand /
spell door arm (SDOOR head, the LOCKING / OPENING / STRIKING arms,
the loudness wake_nearto tail; rogue level, shop billing, mb_trapped,
picking_at are named skips).  **2k CORRECTION (executing session): the walk stays IN
`zap.py`** -- `core/bhit.py`'s `bhit` is deliberately pure (no rng, no
events; PLAN-THROW phase I defers merging the walkers), so option (b):
`weffects` drives a C-shaped `_zap_beam` walk itself (range
`_rnd(rng, 8) + 5`, the registry monster arm via `run_effects`,
`range -= 3` pass-through, per-square `bhitpile`, the `doorlock` door
arm, `!is_obstructed || closed_door` stop, water NON-stop for
ZAPPED_WAND), and `bhit`'s ZAPPED_WAND mode stays a named skip
(test_bhit.py's parametrization drops that case).  The registry
(`ZAP_EFFECTS[spec.effect]`) drives the monster arm, NOT `bhitm`
(PLAN-BREATH decision 7): the fixture wands carry no `otyp`, and
`bhitm` dispatches off the fine otyp -- striking's `rnd(20)` lottery
stays its existing named skip (zap.py:958, the `needs bhit` token
row).  C's constant is `range -= 3` (zap.c 4050), NOT the "range -= 2"
of the old wording (that is dobuzz's).

Ledger: the 3909-3912 / 4059-4061 / 4070-4089 rows stay open until
ported (this wave ports the door arm; the zap_map call site + the
drawbridge / web / bars arms are the named skips).  New named-skip
rows: the zap_map call site (the `weffects` token), the web /
drawbridge / iron-bars arms (standing tokens).

**2k. SESSION NOTE (H1b-2c-ii -- LANDED, this session).**  `_zap_beam`
(zap.py, replacing the deleted `_zap_immediate`) + `doorlock`
(lock.py, lock.c 1103-1273) landed: the full C-shaped IMMEDIATE-wand
walk (range `_rnd(rng, 8) + 5` = C's `rn1(8,6)`, the registry monster
arm via `run_effects`, `range -= 3` written but unreachable for the
five IMMEDIATE wands -- C's `bhitm` returns 1 only for SPE_KNOCK,
403, the per-square `bhitpile`, the `doorlock` door arm + `learnwand`
tail, the `!is_obstructed || closed_door` stop, water NON-stop).
`weffects`' IMMEDIATE arm walks; opening / locking joined the walk
through a new `DOOR_WANDS` set + the private `NONE_EFFECT` sentinel
(their weffects half is bhit's DOOR arm, not a registry effect --
striking KEEPS its `WAND_ZAPS` effect, C's bhitm WAN_STRIKING is the
force bolt).  `doorlock` returns `(bool, events)` and is DRAW-FREE.
Ledger **1991 -> 1997 rows / 461 -> 461 tokens** (the reduced walk's
`apply.c 4008-4093` row CLOSED; 7 narrower rows OPENED -- zap.py's
zap_map call site `weffects`, the probing invisible-object arm
`invisible-state`, the shop-door damage tail `shop-billing`; lock.py's
rogue-level / mb_trapped / shop-billing / occupation-interrupt -- all
standing tokens; NO new tokens).  PIN RE-GROUNDING: the range formula
change (dobuzz's `7+rnd(7)` -> C's `rn1(8,6)`) moved every IMMEDIATE
pin's range draw; ALL existing pins survived (verified by running).
5 new pins (`tests/test_zap_h1b2c.py`: water non-stop, closed-door
stop, opening unlock, locking lock + the cansee-gated line, SDOOR
terrain stop).  One mutation killed (the registry guard flipped --
two pins died), restored by read-back.  Suite **5858 -> 5862 passed /
64 skipped**.  Gotchas hit: (1) the walk must NOT re-`_apply` its
events -- `run_effects` / `bhitpile` already applied them, and
re-applying the concrete `DamageEvent`s double-hits (the first
undead-turning pin died on exactly that); (2) `STRIKING` was wrongly
in `DOOR_WANDS` at first -- it shadows its `WAND_ZAPS` registry
effect, so the door set is OPENING / LOCKING only; (3) `doorlock`'s
message arm is cansee-gated (C 1258) -- a pin without
`vision_recalc` sees no line; (4) `ZapSpec.effect` stays typed
`ZapEffect` and the sentinel rides a `cast` (widening the annotation
rippled through four `ZAP_EFFECTS[...]` index sites).

**2l. SESSION NOTE (H1b-2c-iii -- LANDED, this session).**  `zap_map`
(zap.py, zap.c 3641-3815) landed as a LIST-RETURNING ENTRY POINT and
was wired into `_zap_beam` at C's call site (3933-3938) with the
terrain re-read following.  Arms: the cancellation head (`maybe_explode_trap`
+ the trap re-read); the zapping-down engraving subset WRITTEN but
dormant (only `zap_updown` passes dz > 0 -- H1b-2c-iv wires it); the
WAN_PROBING reveal (SDOOR -> DOOR + the cansee-gated line, SCORR ->
CORR + line, the trap reveal with the `You find %s%c` lottery +
`invocation_lev` / hallucination arms); the `learn_it` -> `learnwand`
tail INSIDE (C's 3812-3813 shape).  `NONE_WANDS = DOOR_WANDS |
{PROBING}` -- C marks probing IMMEDIATE (objects.h 1484) and its whole
weffects half is the per-square zap_map in the walk (no registry
effect; bhitm's WAN_PROBING arm is the container/egg/tin/statue probe,
H2).  Named skips: the drawbridge arms (`drawbridge`), the map-terrain
half (`mapseen`: lastseentyp / show_map_spot / force_decor), the
rogue-level draft tail (`rogue-level`), the WAN_POLYMORPH re-etch
(`namegen`: random_engraving).  **engrave.py fix**: `wipe_engr_at`'s
guard was over-broad (protected every non-DUST/non-BLOOD type); C 275
protects ONLY HEADSTONE -- MARK / ENGRAVE squares now erode.  Ledger
1997 -> 2001 rows / 461 -> 461 tokens (2 rows closed, 6 narrower rows
opened, NO new tokens).  8 new pins
(`tests/test_zap_h1b2c_iii.py`); one mutation killed (the trap-reveal
gate flipped).  Suite 5862 -> 5870 passed / 64 skipped.  Gotchas hit:
(1) the sandbox's `write_text` is LIVE even when the script later
raises -- an assert failure mid-script can leave earlier writes in;
re-read to confirm rather than assume; (2) the `_world` test helper
needed a `traps=` kwarg (make_world has it, the local helper did not);
(3) the token vocabulary: use STANDING tokens (`weffects`, `namegen`,
`mapseen`, `rogue-level`, `drawbridge`) -- a new token must be added
to tools/list_skips.py KNOWN_NEED_TOKENS in the same commit.

**2n. SESSION NOTE (H1b-2c-iv -- LANDED, this session).**  `zap_updown`
(zap.py, zap.c 3232-3425) landed as a LIST-RETURNING ENTRY POINT and was
wired into `weffects`' IMMEDIATE arm at C's call site (3459-3460), and
the `dz` axis landed with it: `ZapCommand.dz` (default 0), `use_wand`'s
`dz` kwarg, `step.py`'s pass-through, and the prompts' `z` ladder now
asks the THROW want so the `<` / `>` vertical keys are offered (the
vertical answer rides `ZapCommand.dz`).  **REACHABILITY (a C-fidelity
fact, recorded not papered over):** C's plain `getdir` (dozap 2667) binds
only the 8 movement keys (`N_DIRS`, cmd.c 3470), so `u.dz` is 0 for a zap
and `zap_updown` is DEAD CODE in stock C NetHack (its live callers are the
up-down-aware `getdir_up_down`, `use_pick_axe2`, the throw).  The port
nonetheless lands it faithfully and threads the axis so the arms are
reachable and pinnable -- a deliberate, written divergence (the
player-facing reach is WIDER than C's); C's semantics for every branch
that IS reached stay byte-faithful.  Arms: the WAN_PROBING up line
("You probe towards the %s.", `ceiling`) + the down arm's bhitpile +
zap_map + "You probe beneath %s." (`surface`) + "Your probe reveals
nothing."; the WAN_OPENING / SPE_KNOCK skeleton (named skips); the
striking + dz < 0 falling-rock arm (the `rn2(3)` gate + `rnd(hard_helmet
? 2 : 6)` + `losehp(Maybe_Half_Phys)` + `mksobj_at(ROCK)` + the dknown
write through `apply_discovery` + `stackobj`); the dz > 0 trap arm
(striking + TRAPDOOR -> HOLE with the three shatter lines + `tseen` +
`dotrap` through `traps._trigger_trap`; locking + HOLE -> TRAPDOOR with
the two swirls lines + `tseen`; `disclose` only in the SEEN branches,
C 3344-3347 / 3359-3363); the SPE_STONE_TO_FLESH blood lines (the
air/water/quest gates read constantly FALSE); the dz > 0 bhitpile +
zap_map tail.  Named skips: the probing map-terrain half +
display_binventory (`mapseen`), the opening/knock trap-holding arms
(`hole-trap`), the drawbridge arms (`drawbridge`), closeholdingtrap
(`utrap-type`), the dotrap fall-through tail (`hole-trap`), the Is_qstart
disjunct (`quests`), the hides_under upward arm (`hiding`).  The
`zap_map` 3659-3697 engraving row CLOSED (the dz path landed, the subset
is reachable).  Ledger **2001 -> 2004 rows / 461 -> 461 tokens** (4 rows
closed -- the 3232-3425 header, the 3659-3697 engraving row, the two
3459-3460 call-site rows; 7 narrower rows opened; NO new tokens).  16 new
pins (`tests/test_zap_h1b2c_iv.py`); one mutation killed (the trapdoor
striking gate flipped to locking -- the pin died on `disclose`).  Suite
5870 -> 5886 passed / 64 skipped.  PIN RE-GROUNDING: the `z` ladder
question's `want` moved DIRECTION -> THROW (the `<` / `>` offer), moving
the prompt-text pins in test_prompts.py (x3), test_console.py (x1) and
test_web.py (x1) -- re-grounded, never silently.  Gotchas hit: (1) C's
probing `ptmp` counts ONLY the bhitpile hits + the ICE/furniture
lastseentyp diff + display_binventory -- a trap reveal feeds NEITHER, so
C prints BOTH "You find a pit." AND "Your probe reveals nothing." (the
pin asserts the quirk); (2) the `disclose` flag on the trap arm is set
ONLY in the SEEN branches (an unseen trapdoor / hole prints its line and
stays quiet); (3) the stone-to-flesh dz > 0 tail still runs `zap_map`,
whose SPE_STONE_TO_FLESH arm erodes an ENGRAVE (drawing d(2,4) + the wipe
roll) and speaks its own line -- the pin budgets the draws and asserts
the BLOOD line's absence, not silence.

**2m. WAVE PLAN (H1b-2c-iv -- zap_updown, grounded 2026-12-30, this session).**
The immediate task, grounded against the C clone (`NetHack/src/zap.c`
3232-3425 re-read in full, plus weffects 3444-3490, trapeffect_hole
2016-2070, fall_through 602-642, dozap 2640-2697, cmd.c getdir
3964-4127 + move_funcs 2076-2089 + decl.c zdir 79):

`zap_updown(world, item, dz, rng) -> (disclose, events)` -- a
LIST-RETURNING ENTRY POINT (like zap_map / weffects / zapyourself: it
writes state directly and returns the lines; the purity gate scans only
PRODUCERS).  C keys the switch off the fine otyp through `_otyp_name`
(the port's single home for C's `obj->otyp`).  The arms, in C's order:

- **WAN_PROBING (3250-3276)**: `u.dz < 0` -> "You probe towards the
  %s." (`ceiling`, throw.py) and early-return TRUE; `u.dz > 0` -> the
  probe-down: `bhitpile` (the landed walk) + the `zap_map` call (the
  landed entry, which runs the probing reveal + the learn_it tail) +
  "You probe beneath %s." (`surface`, throw.py) + "probe reveals
  nothing" when nothing was found.  `display_binventory` + the
  map-terrain `lastseentyp` diff = NAMED SKIPs (no display_binventory;
  the `mapseen` token).
- **WAN_OPENING / SPE_KNOCK (3277-3303)**: the stairway walk + the
  quest-ripple arm + `openholdingtrap` / `openfallingtrap` = NAMED
  SKIPS (the port never asks a vertical direction for a zap -- see the
  reachability note below -- and `openfallingtrap` / `openholdingtrap`
  are unported).  The arm is written as a dormant skeleton.
- **WAN_STRIKING / SPE_FORCE_BOLT (fall-through) + WAN_LOCKING /
  SPE_WIZARD_LOCK (3304-3368)**: the drawbridge arms = NAMED SKIPs;
  the striking + `u.dz < 0` falling-rock arm (the `rn2(3)` lottery, the
  `rnd(hard_helmet ? 2 : 6)` damage, `losehp(Maybe_Half_Phys)`,
  `mksobj_at(ROCK)` + `xname` + `stackobj`) -- the port has `hard_helmet`
  (worn.py) and `mksobj_at` (mkobj.py), so this arm is LIVE but dormant
  (the reachability note); the `u.dz > 0` trapdoor arm is LIVE: striking
  + TRAPDOOR -> HOLE (the three shatter lines + `tseen = 1` + `dotrap`
  -> `traps._trigger_trap`), locking + HOLE -> TRAPDOOR (the two swirls
  lines + `tseen`).  The `closeholdingtrap` arm = NAMED SKIP (utrap-type).
- **SPE_STONE_TO_FLESH (3369-3391)**: the air/water/quest gates + the
  "Blood drips on your %s." (up) + the "Blood %ss %s your %s." (down,
  the engrave / pool / lava / Levitation arms) = LIVE (the port has
  `is_pool` / `is_lava` / `is_ice` / `has_property(Prop.LEVITATION)`).
- **the tails (3396-3422)**: `u.dz > 0` -> `bhitpile` + `zap_map` (the
  `map_zapped` guard is C's own; the port keeps it); `u.dz < 0` -> the
  hides_under upward arm = NAMED SKIP (no `hideunder` writer; the
  `hiding` token).

**REACHABILITY (a C-fidelity fact, recorded not papered over):** C's
plain `getdir` (dozap 2667) binds only the 8 movement keys (`N_DIRS`,
cmd.c 3470) -- `u.dz` is 0 for a zap -- so `zap_updown` is DEAD CODE in
stock C NetHack (its callers are the up-down-aware `getdir_up_down`,
`use_pick_axe2`, the throw).  The port nonetheless lands `zap_updown`
faithfully and threads a `dz` axis (ZapCommand.dz + use_wand's kwarg +
step.py + prompts' `<`/`>` for the `z` prompt, C's own vertical keys) so
the arms are reachable and pinnable.  This is a deliberate, written
divergence (the user-facing reach is WIDER than C's); C's semantics for
every branch that IS reached stay byte-faithful.

Draw budget: the probing / trapdoor / stone-to-flesh arms are DRAW-FREE;
the falling-rock arm draws `rn2(3)` (the gate) + `rnd(2|6)` (the damage)
+ the `mksobj_at(ROCK)` gen draws (a MINERAL rock is `may_generate_eroded`
False -> the gen is draw-free); `bhitpile` / `zap_map` draw their own.

Ledger: the `zap.c 3232-3425` header row (zap.py:201) CLOSES into a
LANDED line; the `weffects` 3459-3460 call-site row (4293) + the
in-function 4330 row CLOSE (the call is live); the `zap_map` 3659-3697
dormant-engraving row (4111) CLOSES (the dz path lands).  New named-skip
rows OPEN inside zap_updown (all STANDING tokens: drawbridge, utrap-type,
hiding, mapseen, level-system, hole-trap).  The `weffects` token STAYS
(rows 192 / 198 -- bhito / bhitpile / dozap -- still carry it; row 192
is stale, bhito / bhitpile landed in H1b-2b, but retiring it is a
separate cleanup).  Recompute the pin from the sandbox recount.

**THE IMMEDIATE TASK (next session): execute the plan above -- land
`zap_updown` + the `dz` axis, then H2 (transforms / revival / terrain)
and H3 (the wish).**

**2b. SESSION NOTE (H1b-1 -- LANDED).**  `core/zap.py` gained the
four self-contained H1b ends: `lightdamage` (3039-3070, the H1a
stub replaced -- gremlin gate, `_rnd` reduction ladder, cap 20,
`apply_damage` with HALF_PHDAM halving, `(dmg, events)` return;
`zapnodir`'s LIGHT call site updated), `release_hold` (577-609,
over `steed.set_ustuck` / `unstuck` and `mhitu.expels` driven
through `run_effects`), `zap_steed` (3100-3155, teleport arm
only -- the PROBING and `bhitm` default blocks are named skips),
`boomhit` (4161-4247, over `getpos.XDIR` / `YDIR` / `xytodir`,
`throw.throwit_mon_hit`, `mthrowu.thitu`; `counterclockwise`
defaults True -- no handedness field).  Ledger **1943 -> 1952
rows / 453 -> 458 tokens** (3 header rows narrowed, 9 narrower
rows opened; 5 new tokens: `rehumanize`, `handedness`,
`m-respond`, `multishot`, `probe-monster`).  19 new pins in
`tests/test_zap_h1b1.py`; one mutation killed (`lightdamage`
cap 20 -> 25).  Gotchas hit: `make_monster` sets no `mdata`
(holder fixtures need `MONS[...]`); `dmgval` needs a real `Rng`
(`SeqRng` has no `rnd()`); `Rng(seed=...)` takes bytes; the
flight lands on the hero's square at ct 9 (C 4216) -- an
"empty flight" still fires the catch lottery.  `probe_monster`
(zap.c 625-640) is H2's location-probe family; `zapyourself` is
H1b-2.

**2c. SESSION NOTE (H1a -- LANDED, previous session).**  `core/zap.py` gained the
dispatch ends: `zappable` (Tuple[bool, List[Event]] -- the wrest
line rides the return, C's bool contract), `learnwand` over
`world.obj_tables` (discover_object(mark_as_known=True) is
makeknown; observe_object is the seen-mark), `zapnodir` keyed off
the fine `Item.otyp` (ObjType WAN_*/SPE_* -- WandType has no
LIGHT/STASIS/CREATE_MONSTER/WISHING/ENLIGHTENMENT), `zapsetup` /
`zapwrapup` over the new `World.obj_zapped`, `do_enlightenment_effect`,
`backfire` (DamageEvent + useupall + exercise(A_STR, FALSE)),
`skiprange` (returns (tmp, skipend)), `exclam` + `hit_line` /
`miss_line` (the _hit_line/_miss_line renderers keep their own
beam shapes), `maybe_explode_trap` (explode_generic driven by
run_effects, deltrap), `resist` (oclass strings, DamageType.
MAGIC_MISSILE, halving), `ubuzz` / `buzz` (dobuzz wrappers),
`ubreatheu`, `boxlock_invent` (named skip).  `World.stasis_until`
is new (svl.level.flags).  Ledger 1941 -> 1943 rows / 452 -> 453
tokens (3 closed, 4 opened, new `boxlock` token in tools/list_skips.py
KNOWN_NEED_TOKENS); 40 new pins in tests/test_zap_h1a.py; one
mutation killed (resist halving, strengthened pin via mr-1).
`lightdamage` landed in H1b-1.  Gotchas hit: `burnarmor`'s _rn2(5) walk re-rolls
while nothing is affected (case 0 then case 1 = 2 draws, not 1);
`create_critters` draws through rng.rn2 (needs the real `Rng`,
not SeqRng); `_rnd` is _rn2+1, so SeqRng(2) draws 3, not 2.

**Already-landed facts (do not redo):** `zhitm` is ported
(`zap.py:1680`); `adtyp_to_prop` lives in `core/destroy.py:149`
(`_ADTYP_TO_PROP`, read by `u_adtyp_resistance_obj`); `spell_hit_bonus`
is `zap.py:1101`; `flashburn` / `zap_over_floor` / `dobuzz` /
`zap` are live.  `Item.dknown` exists; `world.obj_tables` is the
per-World discovery state; `more_experienced` is `experience.py:218`;
`exercise` is `attrib.py:791` and draws one draw per call (budget it
in pins).  `ObjType` has NO WAN_* members -- zapnodir keying goes
off `Item.wand_type` (a `WandType`) and `Item.spell_type`, not
`otyp`.  There is no `Half_physical_damage` flag and no `boxlock`
in `lock.py`.

**Phase B result (landed).**  B1 (`32e9515`): the 16
`<Type>_on`/`_off` + the toggles + `dragon_armor_handling` /
`Armor_gone` / `Ring_gone` / `adj_abon` (C `adjust_attrib`) /
`fingers_or_gloves` / the `cantweararm` body check / `welded`,
computed-not-cached throughout (`_other_worn_prop` recomputes
`oldprop`; state changes through the phase-A writers only).
`attrib.abon` computes the brilliance / dexterity spe and the
cornuthaum +-1 CHA (role via an optional `world` on `abon` /
`acurr` / `current_ability`).  B2 (`86330d1`): `Blindf_on` /
`Blindf_off` over the `W_TOOL` eyewear slot (Blindf-local `_blind`
reader; `Blindf_on` calls `setworn` itself), the apply.c
4244-4258 toggle arm, and the ring stealth / invisibility tails
in `rings.py`.  `blindfold` retired to `LANDED_SYSTEMS`.  Ledger
1940 -> 1941 rows / 449 -> 452 tokens; suite 5706 -> 5746.

**Work order after H1b-2:**

1. **PLAN-ITEMS H2** (transforms, revival, terrain: `cancel_item` /
   `cancel_monst` / `drain_item` / `poly_obj` / `revive` /
   `melt_ice` + the timer half) and **H3** (the wish: `makewish` /
   `wishcmdassist` / `wish_history_*`, `spell_hit_bonus`).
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
family), H1a, H1b-1.**  Remaining: **H1b-2, H2, H3**, then
**J** (the closure sweep).  PLAN-EQUIPMENT
landed: **0, A (A1 + A2), B (B1 + B2)**; remaining: **C, D, E, F,
G1-G3, H**.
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
