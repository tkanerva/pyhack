# Plan: Wave 7 — throwing and shooting (`dothrow.c` + `mthrowu.c`)

**Status: ALL PHASES LANDED -- phases ✅ 0, ✅ A, ✅ B, ✅ C, ✅ D,
✅ E, ✅ F, ✅ G, ✅ H-item-1 (spit), ✅ H-item-2 (the gold), ✅
H-item-3 (the aklys tether) and ✅ H-item-4 (the cursed / greased
slip).  PLAN-THROW is COMPLETE (Wave 44 landed H item 2:
`throw.throw_gold` + `kick.ghitm`).  Wave 92 closed §5.14's first
half: `ok_to_throw`'s `check_capacity` gate is LIVE (the
SKIP_AUDIT §1 #2 row; the stamina drop, §5.14's second half, stays
named).**
Phase 0
(the substrate audit and its helpers), phase A (`core/bhit.py`, the
flight walker), phase B (`core/throw.py`, the hero's `t`), phase C
(the volley: the multishot block, the count line, the volley loop with
the projected-hp abort, the `3t` count prefix), phase D (`f`, the
quiver: `autoquiver` / `find_launcher` / `dofire`, the
`FireCommand` + the console's `f` / `f<letter>` / `3f` spellings),
phase E (up and down: `toss_up` / `hitfloor` / `harmless_missile` /
`breaktest` / `ceiling` / `surface`, the `rn2(5)` hitsroof draw, the
falling-object damage) and phase F (breakage and the object-hit half:
`breakobj` / `breakmsg` / `hero_breaks` / `breaks`,
`should_mulch_missile`, the `BREAK_EFFECTS` / `BREAK_MESSAGES`
registries, the landing / roof / hit-floor breakage arms, the
egg / pie / venom / potion consume arms of `thitmonst`), phase G
(monsters that throw: `thrwmu` / `monshoot` / `monmulti` /
`m_throw` / `thitu` / `drop_throw` / `m_useup` / `m_carrying` /
`linedup`, the `select_rwep` + `mon_wield_item` fill-ins,
`Monster.weapon_check`, and `mattacku`'s `range2` gate with the
PHASE FOUR call site in `step._monster_turn`), phase H item 1
(the spit: `spitmu` / `spitmm`'s hero-target half -- the venom build,
the `rn2(BOLT_LIM - dist)` gate, `m_throw`'s blinding-venom arm with
the `rnd(25)` blindinc, the acid venom's damage arm, and
`mattacku`'s `AT_SPIT` at-range2 route) and phase H item 3 (the aklys
tether: `throw.auto_return` / `return_throw_to_inv`, `throwit`'s
return branch and the tethered range cap, the ceiling-return arm,
`mthrowu.return_from_mtoss` with `m_throw`'s tethered arms), phase H
item 4 (the cursed / greased slip: `throwit`'s `rn2(7)` grip roll at
C's own position -- the misfire / slip lines, the `rn2(3) - 1`
re-aim, the (0, 0) pair's straight-down drop and the `impaired =
TRUE` -- and `m_throw`'s 622-637 half with its (0, 0) pair's
`drop_throw`) are in the tree and tested — `tests/test_bhit.py` (20 cases),
`tests/test_throw.py` (substrate + the phase B, C, D, E, F and the
phase H tether sections), `tests/test_mthrowu.py` (22 cases, the
phase G + the phase H spit and tether sections),
plus the cases in `test_weapon.py` / `test_invent.py` /
`test_worldgen.py`.  The hero can now throw (a stack volleys; the
keymap commit of §3.8 landed with phase B: `t` is C's throw key, talk
is `#talk`; phase C added the `3t` prefix), can fire (phase D: the
quiver, refilled by C's autoquiver when empty), can throw up or
down at its own square (phase E), breakables shatter (phase F;
the potion / camera / pyrolisk contents arms stay named for their
owning waves) and a monster armed with a throwable now fights back
from range (phase G), a wielded aklys returns to the hand -- hero
and monster, catch / miss-return / fail included (phase H item 3),
and a cursed or greased object slips from the grip -- hero AND
monster (phase H item 4); gold (H item 2) is not in the tree yet
(needs PLAN-INVENT E).  Everything in F–H was
proposed, and the audit that gated it has been re-run against the code:
its seven stale claims are corrected below (§2, §3.10, §4 phase 0, §6,
§7), and phase B's landing corrected one more (item 5's "beyond it",
below).  Its external prerequisites have all landed (the drop / wield
wave: PLAN-DROP C/D, the weapon slots `setuwep` / `W_WEP` / `welded`,
`setuqwep` / `W_QUIVER` / `doquiver_core`; the "genesis residue"
session: `splitobj` / the merge rules, the monster ammo kits).  The
open rest of the §7 needs table is PLAN-INVENT C/D/E (naming, weight,
gold), plus §5.14's `check_capacity` skip. `INDEX.md` rows:
`src/dothrow.c` 2,793 lines / 27k tokens / 39 functions / pyhack state
`partial` (the phase B single-shot path — 9 of the 39 functions,
`core/throw.py`; the rest are named per §1.1); `src/mthrowu.c`
1,561 lines / 15k tokens / 28 functions / state `none` (0%) — the
shared walker and the hero's file are in, the monster's file is not.
Baseline when phase B landed: 1570 tests green, mypy clean over
114 files; after the round-3 review fixes (find_mac in the to-hit, the
to-hit boundary pinned): 1573 green; after the round-4 review fixes
(`mkobj.obj_no_longer_held` -- the crysknife reversion this wave's
landing path was silently skipping, §2.3): 1583 green.  After phase C
(the volley): 1794 green, mypy clean over 128 files.  After phase D
(`f` + launcher + quiver): 1803 green, mypy clean over 128 files.
After phase E (up and down): 1811 green, mypy clean over 128 files.
After phase F (breakage + the object-hit half): 1818 green, mypy
clean over 128 files.  After phase G (monsters that throw):
1832 green, mypy clean over 130 files.  After phase H item 1
(the spit): 1836 green, mypy clean over 130 files.  After phase H
item 4 (the cursed / greased slip): 1855 green, mypy clean over 130
files.

**Goal:** the two halves of one mechanic. **The hero** throws (`t`) and
shoots a launcher (`f`): a stack splits, a volley leaves the pack, the
projectile walks a line of tiles, stops at a wall / a monster / the edge
of its range, resolves a hit that is *not* melee, breaks sometimes, and
lands on the floor where it can be picked up again. **Monsters** do the
same back (`thrwmu` → `monshoot` → `m_throw` → `thitu`), which is the
first monster behaviour in the port that reaches beyond `distmin == 1`.
Both halves need the same three things pyhack does not have: an item
that can leave a stack and come back to the floor, a flight path, and a
hit resolution that reads range and a mobile target.

**Ground truth:** `../NetHack` through `nethack_index`. Spans from
`symbols/dothrow.json` and `symbols/mthrowu.json`; the hero's flight
walker is `zap.c#bhit` (`symbols/zap.json`, span 3840-4153) — it lives
in `zap.c`, not in `dothrow.c`, and that is the reason
`core/bhit.py` exists in §3.1. Never read either `src/` file whole.

---

## 1. What the C code does (reference)

### 1.1 `src/dothrow.c` — the hero throws (39 functions)

| C function | span | what it does | port target |
|---|---|---|---|
| `dothrow` | 351-376 | `#throw`: `ok_to_throw` → `getobj("throw", throw_ok)` → `throw_obj` | `throw.dothrow` |
| `ok_to_throw` | 296-313 | the two refusals (`notake` / `nohands`) + the encumbrance check + the count prefix (`shotlimit`) | `throw.ok_to_throw` |
| `throw_ok` | 316-348 | the `getobj` filter: weapons / coins / ammo-with-launcher / boulders suggest, the wielded item down-plays | `throw.throw_ok` (a *filter*, the console picks) |
| `throw_obj` | 86-293 | **the entry**: direction, the gold branch, the five refusals (`canletgo`, welded, too heavy, self), the multishot computation, the volley loop `splitobj` → `freeinv` → `throwit` | `throw.throw_obj` |
| `multishot_class_bonus` | 38-83 | the per-role volley bonus (cave dweller / monk / ranger / rogue / ninja / samurai) | `throw.multishot_class_bonus` (data) |
| `throwit` | 1510-1905 | **the flight**: the cursed/greased slip roll, the stamina drop, the `dz` split (`toss_up` up / `hitfloor` down), the range from strength and weight, `bhit`, the return-to-hand branch, breakage, landing | `throw.throwit` |
| `throwit_mon_hit` | 1482-1507 | the "the missile reached a monster" hand-off to `thitmonst` | `throw.throwit_mon_hit` |
| `thitmonst` | 2066-2362 | **the projectile hit**: the to-hit (`-1 + Luck + find_mac + uhitinc + ulevel + dex + distance`), the ammo / launcher / throwing-weapon adjustments, the per-`otyp` damage branches, `hmon`, `should_mulch_missile` | `throw.thitmonst` |
| `tmiss` | 2006-2023 | "the X misses" (+ wake the target) | `throw.tmiss` |
| `omon_adj` | 1968-2003 | the monster's closeness / sleep / `M_AP` adjustments to the thrower's to-hit | `throw.omon_adj` |
| `throwing_weapon` | 1429-1438 | "is this `otyp` a weapon meant to be thrown?" (dart, shuriken, spear, …) — the `+2`/`-2` to-hit choice | `weapon.throwing_weapon` |
| `should_mulch_missile` | 2031-2058 | whether a *hit* missile is used up (ammo / missile, erosion- and `spe`-scaled, blessed survives, hard gems resist) | `throw.should_mulch_missile` |
| `endmultishot` | 589-601 | the "you stop shooting" early-cancel message | `throw.endmultishot` |
| `autoquiver` | 380-442 | `f` with an empty quiver: pick the best ammo / throwable and ready it | `throw.autoquiver` |
| `find_launcher` | 446-465 | find a launcher for a piece of ammo in the pack | `throw.find_launcher` |
| `dofire` | 468-586 | `#fire`: the quiver, auto-quiver, `fireassist` (auto-wield the launcher, auto-swap) and then `throw_obj` | `throw.dofire` |
| `throwit_return` | 1460-1466 | the `gt.thrownobj` cleanup at every `throwit` exit | folded into `throw.throwit`'s return (§3.4) |
| `return_throw_to_inv` | 1910-1965 | a throw-and-return missile arriving in the pack (re-wield, re-quiver) | `throw.return_throw_to_inv` |
| `sho_obj_return_to_u` | 1442-1458 | the display-only return flight | no-op (`ui` has no animation) |
| `toss_up` | 1255-1426 | `dz < 0`: the ceiling, the egg / potion / boomerang specials (`monster_yields` is NOT in this span — it belongs to the boomerang path's `boomhit`, phase H) | `throw.toss_up` |
| `hitfloor` | 605-647 | `dz > 0`: throw at your own feet (altar / sink / `hero_breaks` / `dropz`) | `throw.hitfloor` |
| `breakobj` | 2537-2632 | **the break**: first the *crackable* armour (`is_crackable` → `erode_obj(…, ERODE_CRACK)`, i.e. the already-ported `worn.erode_obj`), then mirrors (Luck −2), all potions (oil explodes, otherwise `potionbreathe`), eggs (Luck, pyrolysk explodes), boulders / statues (shop only); everything else is `delobj` | `throw.breakobj` (+ a `BREAK_EFFECTS` registry) |
| `breaktest` | 2639-2667 | will it break at all: glass material, potions, egg, cream pie, melon, both venoms, camera | `throw.breaktest` |
| `breakmsg` | 2669-2711 | the "the potion shatters!" / "the egg splatters" lines | `throw.breakmsg` |
| `hero_breaks` | 2474-2494 | break-on-the-floor with the shop-ownership branch folded in | `throw.hero_breaks` |
| `breaks` | 2501-2512 | the caller-side wrapper over `breakobj` | `throw.breaks` |
| `harmless_missile` | 1219-1248 | "this object cannot hurt anything when it lands" (sling, leaf, scroll, cloth, empty bag) | `throw.harmless_missile` |
| `throw_gold` | 2713-2789 | **LANDED (Wave 44):** throwing coins: the whole pile, or one coin from the quiver; the leprechaun bribe (`kick.ghitm`, dokick.c 294-407) | `throw.throw_gold` |
| `walk_path` | 655-735 | "walk from A to B calling a proc at each square" — the *knockback* walker | deferred with `hurtle` (§5.2) |
| `hurtle_jump` / `hurtle_step` / `will_hurtle` / `mhurtle_step` / `hurtle` / `mhurtle` | 741-752 / 772-972 / 976-989 / 991-1068 / 1077-1126 / 1129-1178 | knockback (force bolt, explosions, throne) | deferred — `zap.c`/`explode.c`'s wave (§5.2) |
| `check_shop_obj` | 1180-1214 | billing for a thrown item | deferred — shops (§5.3) |
| `swallowit` | 1468-1476 | the missile vanishes into the swallower | deferred — no swallow (§5.4) |
| `gem_accept` | 2366-2440 | a gem thrown at a co-aligned unicorn | deferred — no unicorns in the subset (§5.5) |
| `release_camera_demon` | 2514-2528 | a broken camera frees a demon | deferred — `apply.c` (§5.6) |

### 1.2 `src/mthrowu.c` — monsters throw (28 functions)

| C function | span | what it does | port target |
|---|---|---|---|
| `thrwmu` | 1173-1264 | **the monster's decision**: wield if needed, `select_rwep`, the polearm thrust, the throw-and-return range, `lined_up`, the "hero is retreating" roll, `monshoot` | `mthrowu.thrwmu` |
| `monshoot` | 261-314 | the "the orc throws a dagger!" line and the **multishot loop** (`m_shot.i = 1..n`) | `mthrowu.monshoot` |
| `monmulti` | 200-258 | the monster's volley count (lord / prince / mplayer, elven gear, launcher `spe`, `rnd`) | `mthrowu.monmulti` |
| `m_throw` | 571-845 | **the flight** for everyone who is not the hero: the `splitobj`, the slip roll, `MT_FLIGHTCHECK` (edge / wall / closed door / bars), the per-tile monster check, the hero branch, `thitu`, `drop_throw` | `mthrowu.m_throw` |
| `thitu` | 74-155 | **the hero is hit**: `u.uac + tlev <= rnd(20)` → miss / "almost hit", else `losehp`; acid venom, silver, potion, egg specials | `mthrowu.thitu` |
| `drop_throw` | 161-196 | the landing: break (pie / venom / hit egg / mulch), `flooreffects`, `place_object`, `passive_obj`, `stackobj` | `mthrowu.drop_throw` |
| `m_useup` | 1161-1170 | `quan--` or `m_useupall` | `mthrowu.m_useup` |
| `m_useupall` | 1153-1158 | remove from `minvent` + free | `mthrowu.m_useupall` |
| `m_carrying` | 1404-1414 | "does this monster carry that `otyp`?" | `mthrowu.m_carrying` |
| `m_has_launcher_and_ammo` | 57-70 | the wielded weapon is a launcher *and* the pack has matching ammo | `mthrowu.m_has_launcher_and_ammo` |
| `linedup` | 1329-1373 | the straight / diagonal line test from the monster to the hero, `BOLT_LIM`, a walk over `blocking_terrain` | `mthrowu.linedup` |
| `linedup_callback` | 1294-1327 | the walker: sets `gt.tbx/tby` (the direction), checks terrain, calls the per-square predicate | `mthrowu.linedup_callback` |
| `m_lined_up` | 1375-1393 | `linedup(mtarg, mtmp, …)` — is this monster lined up with that target | `mthrowu.m_lined_up` |
| `lined_up` | 1397-1401 | `linedup(&youmonst, mtmp, …)` | `mthrowu.lined_up` |
| `blocking_terrain` | 1281-1288 | wall / closed door / bars block a thrown line | `mthrowu.blocking_terrain` |
| `spitmu` | 1267-1271 | `spitmm(mtmp, mattk, &youmonst)` | `mthrowu.spitmu` |
| `spitmm` | 1015-1077 | spit venom: `mksobj(BLINDING_VENOM / ACID_VENOM)` + the `rn2(BOLT_LIM - dist)` gate + `m_throw` — the *hero-target half only* | `mthrowu.spitmm` |
| `ohitmon` | 320-502 | a thrown object hits a **monster** (monster-vs-monster) | deferred — `mhitm.c` wave (§5.7) |
| `thrwmm` | 968-1012 | monster throws at a monster | deferred with `ohitmon` |
| `return_from_mtoss` | 849-965 | the monster's tether/aklys return flight | deferred (§5.8) |
| `ucatchgem` / `u_catch_thrown_obj` | 505-529 / 532-550 | the hero *catches* a thrown gem / object (needs a free hand, a polymorphed hero) | deferred (§5.9) |
| `hit_bars` / `hits_bars` | 1416-1495 / 1498-1559 | iron bars stop / break a missile | deferred — no `IRONBARS` terrain is ever generated (§5.10) |
| `breamm` / `breathwep_name` / `breamu` / `rnd_hallublast` | 1092-1150 / 1082-1089 / 1274-1278 / 51-55 | **breath weapons** — `dobuzz(BZ_M_BREATH(...))`, i.e. the `zap.c` beam engine with a monster breather | **not this plan** — ✅ LANDED by PLAN-BREATH.md (waves 29 + 33: the name tables in `zap.py` per its decision 4, `breamm` / `breamu` in this port's `mthrowu.py`) (§5.11) |

Seventeen of the 28 are in scope, 28 of 39 in `dothrow.c`. The eleven
deferred functions are named so that nobody re-decides them, and each
has the wave that owns it.

### 1.3 The walker that is in neither file

`throwit` does **not** walk the line itself: it calls `bhit()` in
`zap.c` (span 3840-4153, 313 lines) with `THROWN_WEAPON`, the range and
an object pointer, and `bhit` returns the monster it stopped at (or
`NULL`) with `gb.bhitpos` left on the last legal square. `bhit` is where
"thrown things stop at" lives: the map edge, water walls, iron bars,
webs, sinks, closed doors, the `ZAP_POS` test, and the "it passes a
shade / a monster pretending to be an object" cases.

pyhack has a *degenerate* cousin of it — `rules.find_target_in_line`
(straight line, first monster, wall = stop, no landing position, no
range from weight) used by the beam engine. It is not enough for
throwing (a thrown object must be able to stop in empty air and land
there, and it may pass *over* things `find_target_in_line` stops at),
and it is too little for the day `zap.c` grows `bhit`'s terrain cases.
Hence `core/bhit.py` (§3.1) — one reduced walker, two callers.

### 1.4 Data and machinery that already exist in pyhack

| exists | where | used by |
|---|---|---|
| `is_ammo` / `is_launcher` / `is_missile` / `is_multigen` / `matching_launcher` / `ammo_and_launcher` / `greatest_erosion` / `weapon_type` | `core/weapon.py` | `throw_ok`, `multishot`, `thitmonst`, `monmulti` |
| `dmgval(otmp, pm, rng)` / `hitval` / `weapon_hit_bonus` / `uwep_skill_type` / `abon` | `core/weapon.py` | the projectile damage and to-hit |
| `RWERP` / `PWERP` / `HWEP` / `ARWEP` / `BOLT_LIM` / `AKLYS_LIM` / `autoreturn_weapon` / `monmightthrowwep` | `core/weapon.py` 1202-1279 | `select_rwep`, `thrwmu`, `monmulti` |
| `Skills` / `P_SKILLED` / `Skill.P_BOW` … | `core/weapon.py` | the multishot skill switch |
| the 480-row object table with `wsdam` / `wldam` / `weight` / `material` / `prob` / `skill` | `core/objects*.py` | every damage and range number |
| `AT_WEAP` / `AT_SPIT` / `getmattk` / `distance_atk_type` / `attacktype` / `NATTK` | `core/monst*.py`, `core/mondata.py` | the `mattacku` dispatch |
| `DamageEvent` + `rules.apply_damage` + `process_events` | `core/events.py`, `core/rules.py` | every projectile hit |
| `apply_poison` / `put_to_sleep` / `apply_blind` | `core/rules.py` | poisoned ammo, blinding venom |
| `W_WEP` / `W_QUIVER` / `W_SWAPWEP` + `worn.which_armor(world, mon, mask)` | `core/objects_defs.py` 303-321, `core/worn.py:243` | "which weapon is this monster wielding" (`MON_WEP`) |
| `distmin` / `dist2` / `sgn` / `online2` | `core/hacklib.py` 172-195 | range, `arw->range`, `linedup` |
| `occupation.start_occupation` / `run_occupation` / `stop_occupation` | `core/occupation.py` 116/122/158 | `m_throw`'s "your meal is interrupted" (§2.6 — ✅ landed) |
| `ask` / `prompt_for` / `answer` / `interview` (C: `getobj` / `getdir`) | `ui/prompts.py` | the object and direction prompts of both front-ends |

---

## 2. Where pyhack stands

### 2.1 Nothing throws

`Command` has twenty-three members and none of them is a throw;
`step` has no branch that could reach one; `core/` has no module that
mentions a trajectory (only `core/bhit.py`, phase A's walker, which
nothing calls yet). The demo carries exactly one throwable weapon
(`weapon_0`, a dagger on the floor at (18,10)) and one wielded weapon
(`sword_0`), and neither can leave the pack.

### 2.2 An item CAN leave a stack (and come back onto the floor) — ✅ landed

*Corrected: this section claimed `types.Item` had no `quan` and no
weight.  PLAN-MKOBJ A / PLAN-INVENT A landed, and so did the stacking
group (PLAN-INVENT B) and `mkobj.splitobj` / `unsplitobj` (the "genesis
residue" session).*

`types.Item` has `quan`, `owt`, `invlet` and `carrier`, and the split
half C's `throw_obj` opens with (`splitobj(obj, 1L)`, one object off
the stack) is `core/mkobj.splitobj` — it hands back a *free* child with
`quan == num`, `owornmask == 0`, a fresh id from `World.new_id()` and
its `invlet` cleared, and it stamps both halves' `owt`
(`tests/test_stacking.py` pins all of it).  `should_mulch_missile`'s
"ammo must stay around on average" therefore has stacks to talk about.

### 2.3 An item CAN go back onto the floor — ✅ landed

*Corrected: this section claimed nothing wrote `Item.pos` outside
`worldgen`, and that `invent.place_object` was PLAN-INVENT A's.  The
writer is `core.mkobj.place_object` (there is no
`invent.place_object`), and `core.drop.dropz` is already its caller.*

`core.mkobj.place_object(world, item, pos, lev)` sets `pos`, `carrier =
None` and `lev`, and calls `obj_no_longer_held` first (C's own first act,
mkobj.c 2345 -- landed with this wave's review; the rng it takes is for
that function's proofed-crysknife roll).  The drop family calls it
(`core/drop.py:331`, `dropz`) and follows it with
`invent.stackobj` (`drop.py:332`) — the merge into the floor pile.  The
throw path is the *next* caller of that same chain, not the first.

### 2.4 The hero's weapon is a raw id string

`Monster.wielded: Optional[str]` with `items.wielded_of` validating it
by hand. Throwing the wielded weapon must clear that slot **once**
(C `setuwep(0)`); a throw path that leaves `hero.wielded` pointing at a
floor item is the exact bug PLAN-DROP decision 2 exists to make
unrepresentable. PLAN-DROP phase C owned that refactor — **landed**
(the drop / wield wave): the field is gone, the wielded state is
`Item.owornmask & W_WEP`, read by `worn.which_armor` and written only
by the `setu*` writers of `core/wield.py`; a dangling wielded weapon
is unrepresentable.

### 2.5 Monsters carry no gear in the demo

`Monster.inventory` exists and `worn.which_armor` already scans it for
every actor, and PLAN-MAKEMON phase E's species kits (`initweap` /
`initthrow` / `initinv`, `mongets`) can fill a pack — but
`demo_monster` leaves it empty, and the demo's three kinds get no kit.
So `thrwmu` can be written today and will have nothing to throw in the
demo until the demo arms a monster. That is acceptable — but it means
phase G needs a test that *fills* a pack by hand (`conftest.equip`,
phase 0), and the demo's own monsters stay unarmed (which is also what
keeps the pinned seed honest, §6.2).

### 2.6 `occupation.stop_occupation` exists — ✅ landed

*Corrected: this section claimed `stop_occupation` was missing and that
`run_occupation` dropped the interrupted generator's events.  Both are
false — it landed with the hunger/occupation work; phase 0 lost one of
its three helpers.*

`core/occupation.py:158` has `stop_occupation(world) -> List[Event]`
(C `allmain.c#stop_occupation` 691-703): it throws `OccupationStopped`
into the generator at its suspension point, returns the generator's
cleanup events **plus** the "You stop <text>." line, clears
`world.occupation`, and closes a generator that wrongly yields instead
of returning.  `run_occupation`'s own interruption path (the
`monster_nearby` check after the tick) goes through it, so nothing
drops a return value.  `tests/test_occupation.py` pins the meal case.

`m_throw` (mthrowu.c:786) and `thrwmu`'s `nomul(0)` (mthrowu.c
1239/1263) are its next callers, so the throwing wave is the second
user, not the first — which is exactly what phase G's "a monster's
throw interrupts a running meal" test asserts.

### 2.7 The key `t` is take-off *and* talk, and `f` is unbound

*Corrected: the line number moved with the keymap wave, and there are
TWO colliding bindings, not one.*

`ui/console.py:270` binds `t<letter>` / `T<letter>` to
`TakeOffCommand` (C's own key for that is `T`), and `console.py:223`
binds a lone `t` to `TalkCommand` (C: `dotal`).  C's `t` is *throw*, and
`f` is unbound.  So taking `t` for throwing takes the take-off *alias*
**and** the talk key: the house move is C's own — talk becomes an
extended command (`#talk`, like `#pray` / `#offer`), which lands in the
same commit as the keymap change (§3.8, phase B).  `README.md`,
`main.py`'s help and the talk tests move with it.

### 2.8 The hero has a `PerMonst` — ✅ landed

*Corrected: this section claimed `MONS[PM_HUMAN]` was `None` and the
hero's row was never filled.  It is a real row — `core/monst_data.py:8690`
(`PM_HUMAN = 260`, `S_HUMAN`, AC 10, `AT_WEAP/AD_PHYS 1d6` first,
`M1_HUMANOID | M1_OMNIVORE`, `MZ_HUMAN`), written by the
`monsters.h` converter like the other 383.  Phase 0 set
`hero.mdata = MONS[PM_HUMAN]` in both hero constructors.*

`m_throw`'s damage is `dmgval(singleobj, &gy.youmonst)`; pyhack's
`weapon.dmgval` takes a `PerMonst`, so the hero needs the row.
`worldgen._make_hero` and `conftest.make_hero` both pass
`mdata=MONS[PM_HUMAN]` now (the plan named only the first — the test
heroes are the ones the phase-G suites throw at).  The demo's flat `ac`
/ `damage` overrides stay on top.  Consequences, all benign for the
pinned seed: `passiveum`'s scan finds `NO_ATK` (`damn == damd == 0`, no
roll, no branch) so a monster's hit still draws exactly what it drew;
`uhitm.hmonas` becomes live but no generated monster is a human
(`G_NOGEN`); `could_seduce` becomes live (a nymph *can* seduce the
hero now) and has no production caller.  §3.9.

---

## 3. Design decisions

1. **Three modules, split where C splits them.**
   `core/throw.py` = `dothrow.c` (the hero), `core/mthrowu.py` =
   `mthrowu.c` (the monsters), `core/bhit.py` = `zap.c#bhit` (the
   walker both the hero's flight and, later, the beams use). The
   `core/mhitu.py` / `core/uhitm.py` precedent (a module per C file,
   named after it) is what makes the provenance table in the docstring
   readable, and the alternative — one `combat_projectiles.py` — would
   merge a 39-function file with a 28-function file that only share a
   data structure.
2. **`core/bhit.py` is a reduced `bhit`, and it is a *walker*, not a
   resolver.** C's signature is `bhit(dx, dy, range, type, fhitm,
   fhito, &obj)` returning the monster it stopped at; the port keeps
   the shape with the two call sites we have
   (`BhitType.THROWN_WEAPON`, `BhitType.THROWN_TETHERED_WEAPON`) and
   drops the `fhitm`/`fhito` callbacks entirely — pyhack has one
   object-in-flight at a time, and the caller knows what it threw. It
   returns a `Flight` value (§3.4), never mutates.  **✅ landed**: the
   six C `bhit_call_types` names are the enum, the other four raise
   `NotImplementedError` naming the wave that owns them, and the
   walker takes no rng at all (C's two thrown-path draws are the rock
   skip and the web, and neither terrain exists).
3. **The projectile is one `Item` with `quan == 1`, split off the
   stack.** `mkobj.splitobj` / `unsplitobj` (spans `mkobj.c#splitobj`
   456-503, `#unsplitobj` 555-622) were deferred by PLAN-MKOBJ §3.6 to
   this wave ("throwing one dart out of ten") and **landed early**, with
   the merge rules, in the "genesis residue" session (CHANGES.md) --
   PLAN-INVENT phase B's `splittable` and the pickup merge wanted them
   too.  The `quan` writers are `mksobj_init`, `merged` (the sum),
   `splitobj` (the difference) and `useup` (the decrement);
   `tests/test_stacking.py` pins all four.
4. **No `gt.thrownobj` global: a `Flight` value.** C carries the
   in-flight object in a global that `drop_throw`, `breakobj`,
   `passive_obj` and `return_throw_to_inv` all read. pyhack has no
   globals, so the object travels as a parameter and the walker returns
   a frozen `Flight(pos, target, blocked, destroyed, returned)` — the
   `ZapSpec` pattern. `throwit_return(TRUE/FALSE)` (C's "which exit am I
   on") disappears: the return *value* is the exit.  The walker fills
   the first three (its own answer); `destroyed` / `returned` are the
   caller's half (phase F's breakage, phase H's tether) and travel in
   the same value.
5. **Two mutation channels, and the split is C's own.** Item movement
   (`freeinv`, `place_object`, `useup`, `splitobj`) goes through
   `core/invent.py` + `core/mkobj.py` directly — the "single writer"
   rule, exactly as `pickup` and `drop` do it. Hit-points go out as
   `DamageEvent` intents and are applied by `rules.process_events` —
   exactly as `uhitm` / `mhitu` do it. A phase that applies damage
   directly, or that moves an item by assigning `pos`, breaks one of the
   two invariants.
6. **Range is C's formula, verbatim.** `urange = (crossbow ? 18 :
   ACURRSTR) / 2`; `range = urange - owt / 40` (`owt / 100` for the
   heavy iron ball); minimum 1; ammo without its launcher halves it and
   says so ("You aren't wielding a bow, so you throw your arrow by
   hand."); a boulder is 20; a tethered weapon is
   `min(range, isqrt(arw->range))`; and under levitation C's
   `urange -= range; range -= urange` applies the *recoil* rule — the
   throw loses one square and the hero is pushed back the rest of it
   (the push is deferred with `hurtle`, the lost square is not).
7. **`ThrowCommand(item_id, dx, dy, dz)` and `FireCommand(dx, dy, dz)`.**
   Throwing needs the third axis (`u.dz` in C: up at the ceiling, down
   at your feet); `Direction` is 8-way with no up/down and extending it
   would ripple into `ZapCommand`. A raw delta triple matches C's
   `u.dx/u.dy/u.dz`, which every `dothrow.c` function reads.
8. **The console keymap is settled once, in phase B, and `t` becomes
   throw.** C: `t` throw, `f` fire, `Q` quiver, `T` take off, `w`
   wield, `W` wear, `d` drop. PLAN-DROP decision 4 already makes
   `read_command` case-sensitive and moves take-off to `T`; this plan
   takes the lowercase `t` *alias* away (its stated reason was "so the
   existing console tests keep passing" — those tests are updated in the
   same commit).  **`t` is bound twice today** (`ui/console.py:270`
   take-off with a letter, `:223` a lone `t` for talk), so the commit
   also moves talk to C's own extended command `#talk` (the
   `#pray` / `#offer` shape) — `README.md`, `main.py`'s help and the
   talk tests move with it.  Up/down at the direction prompt: `u` / `d`
   keys, and `>` / `<` stay stairs.
9. **The hero gets a `PerMonst` (`MONS[PM_HUMAN]`) so `dmgval` can be
   called with `&gy.youmonst`.** ✅ **landed in phase 0** — and the row
   already existed (`core/monst_data.py:8690`, from the `monsters.h`
   converter), so this was one line in `worldgen._make_hero` **and**
   one in `conftest.make_hero` (the plan named only the first; the
   phase-G suites build heroes with the conftest constructor).  Keeping
   `ac` / `damage` overrides. This does *not* reroute combat:
   `step`'s gates read the **attacker's** `mdata` for monster→hero and
   the **defender's** for hero→monster, and the hero is never a
   defender in the second test. It does light up `uhitm.hmonas` (hero
   vs. same type — no `PM_HUMAN` monster exists in the subset),
   `passiveum` (which finds `NO_ATK`: 0 dice, no branch, no draw) and
   `could_seduce` (no production caller), and
   `bigmonst(&youmonst)` in `thitu`, which is the point. A regression
   test pins `test_same_seed_same_game`.
10. **`select_rwep` and `mon_wield_item` are this plan's, not `mon.c`'s.**
    Both are `NotImplementedError` STUBs in `core/weapon.py:1505`
    (`select_rwep`) and `:1528` (`mon_wield_item`) — not at
    1281-1308 — and `thrwmu`'s first two statements call them. They need
    the *monster's* weapon slot, which is
    `worn.which_armor(mon, W_WEP)` after PLAN-DROP C — no new state,
    plus one small enum `Monster.weapon_check`.  **All seven C members
    already exist** as module constants (`core/weapon.py:1360-1371`),
    but with an invented order's values (`NEED_WEAPON = 0` …
    `NO_WEAPON_WANTED = 6`); C's order is `NO_WEAPON_WANTED = 0`,
    `NEED_WEAPON = 1`, `NEED_RANGED_WEAPON = 2`, `NEED_HTH_WEAPON = 3`,
    `NEED_PICK_AXE = 4`, `NEED_AXE = 5`, `NEED_PICK_OR_AXE = 6`
    (`monst.h` 29-35), and there is no `NEED_NOTHING` in C.  Phase 0
    renumbered them to C's values and added the comment naming the
    readers (`mthrowu.c` 1184, `mhitu.c` 894).  `possibly_unwield`,
    `mwepgone` and `setmnotwielded` stay stubs; nothing in the throwing
    path needs them once m_wepgone is a mask clear.
11. **The monster's ranged attack is gated by `range2` before it is
    enabled.** C's `mattacku` computes `range2 = !monnear(mtmp, mux,
    muy)` and every *melee* case starts with `if (!range2)`. pyhack's
    `mattacku` has no such gate because `step._monster_turn` only calls
    it at `distmin == 1`. Phase G adds the gate **first**, with a test
    that a goblin at distance 5 with `AT_WEAP` does not claw the hero
    through the wall — otherwise the first phase that calls `mattacku`
    from range turns every goblin in the dungeon into a sniper.
12. **The remembered hero position is the live one.** C's `range2`,
    `lined_up` and `URETREATING` all read `mtmp->mux/muy` (where the
    monster *thinks* the hero is). pyhack monsters have no memory
    (ARCHITECTURE: "remembered positions" is deferred with `mmove`), so
    `mux/muy` = `hero.pos`. Documented divergence, one line per call
    site.
13. **A volley is one command and one turn, and it re-checks the target
    between shots.** C's loop stops when the thrower dies; the target
    dying mid-volley keeps the remaining shots flying in C (they may hit
    whatever is behind). pyhack tracks *projected* hp (the `mhitu`
    `hero_hp` trick) so the volley stops when the target is provably
    dead, and the abort goes through `endmultishot`.
14. **`fshoot`/`f` keeps `fireassist` but not the command queue.** C's
    `dofire` re-queues `doswapweapon` + `dowield` + `dofire` to
    auto-wield the launcher. pyhack has no command queue (one command
    per turn), so `dofire` *reports* what it would do ("You are not
    wielding a bow.") and the player presses the keys — a documented
    simplification of the ergonomics, not of the rules.
15. **`Item.charges` is not touched by this plan** beyond what
    PLAN-INVENT A already does (`charges` → `spe`); `breakobj`'s
    `spe`-charged branch reads `spe`.

---

## 4. Phases

**Build order.** A (walker) and B (hero throw) are the spine and can be
written in either order; C–F are additive on B; G needs PLAN-DROP C
(`W_WEP`) and its own `range2` gate; H needs G. The one hard *external*
dependency is PLAN-INVENT A — do not start before `core/invent.py`
exists, or phase B will invent a second location writer and the plan
after this one will have to unpick it.

### Phase 0 — the substrate audit and the missing helpers — ✅ landed

1. ✅ Verified (by grep, not by memory) that PLAN-INVENT A/B/C, PLAN-DROP
   C/D and PLAN-MKOBJ A have landed — with three corrections to the
   list this item asked for: the floor writer is
   `core.mkobj.place_object` (not `invent.place_object`), there is no
   `core/objnam.py` (PLAN-INVENT C is open; the reduced
   `core.invent.doname` serves, as it does for the drop lines), and
   `occupation.stop_occupation` exists already.  The audit lives in
   §2's corrected entries; `core/throw.py`'s docstring carries the
   needs list when phase B creates it.
2. ✅ Two helpers, not three — `stop_occupation` was already there
   (§2.6):
   - `weapon.throwing_weapon(otmp)` (`dothrow.c` 1429-1438) with the
     `_THROWING_WEAPONS` frozenset (war hammer, aklys);
   - `invent.mshot_xname(item, shot, shots)` (`objnam.c` 1088-1102) —
     "the 2nd arrow", placed next to `invent.doname` because that is
     where the reduced naming lives.  It takes the volley numbers as
     parameters: C reads them out of the `gm.m_shot` global, the port
     passes a value (§5.12).
3. ✅ `hero.mdata = MONS[PM_HUMAN]` in **both** constructors
   (`worldgen._make_hero` and `conftest.make_hero`), with the
   seeded-game regression test.  The row needed no work — it is a real
   `mons[]` entry (§2.8).
4. ✅ `conftest.equip(world, mon, item, wield=…, quiver=…)` — the
   test-only "put this in the pack and give it a slot bit" helper, so
   phase G's tests do not each re-implement
   `world.items[id] = it; mon.inventory.append(it)` (the fourth
   location writer PLAN-INVENT §6 is trying to kill).
5. ✅ Two decisions this plan left open, both taken here:
   - **`owt` is initialised at build time**, not special-cased in the
     range formula: `worldgen._stamp_weights` gives every hand-built
     demo item the `obj->owt = weight(obj)` mksobj would have given it
     (`_new_world_demo` and `_new_world_generated`), so
     `range = urange - owt / 40` reads a real weight.  No draws; the
     demo is byte-identical.
   - **the `weapon_check` constants were renumbered to C's values**
     (§3.10).

**Exit:** ✅ the helpers have tests (`tests/test_bhit.py`,
`tests/test_throw.py`, `test_weapon.py`, `test_invent.py`,
`test_worldgen.py`); `pytest` 1523 → 1555 green; the hero has a
`PerMonst` and the demo game is byte-identical.

### Phase A — the walker (`core/bhit.py`) — ✅ landed

1. ✅ `BhitType` — all six C `bhit_call_types` names in C's order
   (`hack.h` 119-126); the four the throw path does not use raise
   `NotImplementedError` naming the wave that owns each.  `Flight`
   with `pos` / `target` / `blocked` / `destroyed` / `returned`.
2. ✅ `bhit(world, start, delta, range, kind) -> Flight`: the C loop
   reduced to what a thrown object needs — the map edge (restore the
   last legal square), the water wall and the lava wall (stop ON the
   square, no restore), the first living monster
   (`world.monster_at`), the sink, `is_obstructed` / a closed door
   (restore, stop in front), and the "range exhausted" exit.  No
   animation, no `tmp_at`, no `fhitm`/`fhito`, and **no rng**: the two
   draws C's thrown path can make (the rock skipping across a pool,
   the web) need terrain the port never generates, so both branches
   are named and empty.
3. ✅ `blocking_terrain` / `closed_door` live in `core/bhit.py`;
   `core.mthrowu` imports them (one predicate, one home — C has it
   twice).  `closed_door` uses C's mask (`D_CLOSED | D_LOCKED`), not
   `Tile.is_door_open` (which also treats `D_TRAPPED` as shut).
4. ✅ Tests (`tests/test_bhit.py`, 20 cases): the edge stop, the wall
   stop, the closed-door stop (and the open door that does not stop),
   the first-monster stop with a second monster behind it, "range 0
   lands on the thrower's own square", the diagonal walk, the two
   stops that do not back up (sink, water wall), the pool that is not
   a stop at all, and the four unported call types.

**Exit:** ✅ `bhit` returns the right square for a table of hand-built
maps, and `rules.find_target_in_line` still passes its tests untouched
(it is in `core/rules.py`, not `zap.py`; migrating the beams onto
`bhit` is phase I, and optional).

### Phase B — the hero throws, once, straight ahead (~1.5 sessions) — ✅ landed

1. ✅ `throw.dothrow` / `ok_to_throw` / `throw_ok` / `throw_obj` (the
   single-shot path: `shotlimit` received as a value (decision 12 /
   §5.15), the multishot count fixed at 1), `throwit` (`dz == 0`,
   plus the minimal `dz != 0` landings — the item on the thrower's own
   square with C's own line, no draw, no damage — until phase E's
   `toss_up` / `hitfloor` replace them), `throwit_mon_hit`,
   `thitmonst` (the weapon / ammo / `HEAVY_IRON_BALL` / `BOULDER`
   branches; the egg / pie / venom / potion / befriend arms take C's
   final else until phases E/F), `tmiss`, `omon_adj`, `breaktest`-less
   landing (`flooreffects` → `place_object` → `stackobj` —
   `stackobj`'s second caller after `dropz`).  **`thitmonst` has no
   `hmon` to call**: `core/uhitm.py` has the
   C-port producer (`uhitm`, which emits `DamageEvent`s;
   `uhitm._weapon_attack` is the table-driven half) and `hmon_hitmon`
   only as a raising STUB.  So `thitmonst` **emits** its
   `DamageEvent` / `MessageEvent`s (the `uhitm` / `mhitu` producer
   pattern) and `step` runs them through `rules.process_events` —
   never "call hmon".  The phase-0 needs list and the named skips
   (each with its C span) are in `core/throw.py`'s docstring.
2. ✅ The refusals in C order: `notake` / `nohands` (the hero is a
   human, so neither arm fires — the row is read anyway), `canletgo`
   (the drop wave's gate — it already carries the welded refusal, C's
   `welded` arm at do.c 672-684, whose message the port reproduces;
   C's later `welded` / `weldmsg` arm (dothrow.c 150-154) is
   unreachable once `canletgo` has refused, and C's own comment there
   says "no weldmsg()"), "It's too heavy" (boulder without
   `throws_rocks`), "You cannot throw an object at yourself.",
   `dry_a_towel`.  The welded check lives in `canletgo` (before
   too-heavy / self); C's own `welded` arm (150-154) sits later in
   C's order — the observable order (worn / welded / loadstone →
   too-heavy → self) is what the test pins.  **`ok_to_throw`'s
   `check_capacity()` WAS a NAMED skip** (§5.14) — CLOSED in Wave 92
   (the `near_capacity >= EXT_ENCUMBER` gate, reports/SKIP_AUDIT.md
   §1 #2; the boulder refusal pin re-grounded: C's dothrow 368 runs
   the gate before throw_obj 371).  The historical note: the
   encumbrance machinery (`near_capacity` / `calc_capacity` /
   `weight_cap`) is PLAN-INVENT D's, so the "you are carrying too
   much to throw" refusal could not fire when this plan was written —
   the C call site got a
   comment and its C span, in the same style as `drop.py`'s
   divergences, and PLAN-INVENT D deletes the note.
3. ✅ `ThrowCommand(item_id, dx, dy, dz)` + the console: `t<letter>`
   then the direction prompt (`u`/`d` accepted for `dz`; `>` / `<`
   stay the stairs; an unknown answer is the east default), a bare
   `t` asks which item first (C's getobj half), a cancelled prompt is
   a wait (C: ECMD_CANCEL), the case-sensitive keymap change of §3.8
   **and the `t` → `#talk` move** (talk's lone `t` is the second
   binding on that key), `main.py` help text, `README.md` — both
   bindings pinned in the keymap table test.
4. ✅ `step` wiring: one new branch in the hero phase (through
   `process_events`, the uhitm / mhitu shape), plus the two status
   effects the hit resolution rides on (`rules._apply_status_event`:
   `"wake"` for tmiss's wake, `"unstick"` for omon_adj's 1/10
   un-freeze).
5. ✅ Tests: throw the demo dagger east → the dagger is on the floor at
   the wall, out of the pack, `world.turn` +1, "You throw the dagger.",
   draw-free (an empty `SeqRng` is the tripwire); a `SeqRng`-forced hit
   at a goblin 1 tile away → a `DamageEvent` of the table's `wsdam`
   (±`spe`); the same with a miss → "The dagger misses the Goblin." and
   the dagger lands **on the target's square** (*corrected: the plan
   said "beyond it" — it does not; C's `bhit` stops the missile ON the
   monster's square and the landing uses `gb.bhitpos`, the C and the
   walker both say the target's square*).  The to-hit die is pinned at
   its boundary, not just "a hit": a goblin one square away is hit by a
   17 and missed by an 18 (and by a 15 / 16 once it wears leather
   armour) — that pair is what makes the arithmetic a test instead of a
   tautology (a `SeqRng(1, …)` cannot tell 3 from 7 from 17).  The
   arithmetic is C's, including the two terms this plan's own numbers
   got wrong: C 2242's **+2** for a throwing weapon (a dagger DOES
   pierce, so `weapon.throwing_weapon` is true — the plan said the
   dagger took C 2244's −2, which it does not; `-2` is the arm for a
   weapon not meant to be thrown), and `find_mac(mon)` (C 2092 →
   `worn.find_mac`), the target's row `ac` worth +10 for a bare goblin
   — it was listed as a named skip, but its base is the `PerMonst` row
   every ported monster has, so leaving it out made a thrown dagger a
   third as likely to hit as C's (and disagree with the port's own
   melee, which reads `mdata.ac`).  The `Skills()` default of
   P_ISRESTRICTED (whose `weapon_hit_bonus` is −4) is the term the plan
   did get right — the test sets the hero's weapon skill to P_BASIC
   (the C fresh-hero state, C's u_init starts the role's weapon there)
   so the arithmetic is C's; throwing
   the wielded weapon empties the hands (`W_WEP` clear, no
   "(wielded)" tail); throwing with a wall adjacent stops at the wall
   (the own square); the refusals in C's order (too-heavy before self,
   C 127 < 133); the split / merge landing exits (the §6 two); the
   by-hand arrow (halved range + the C line); the `dz` landings; the
   `omon_adj` arms; the `throw_ok` ladder; `ok_to_throw` reading the
   hero's row.

**Exit:** ✅ `t` is playable end to end, the item leaves the pack and
comes back onto the floor, and no test in the suite holds a stale item
id across a throw (§6.5 — the split / merge tests look the floor up
by position).

### Phase C — stacks and the volley (~1.5 sessions) — ✅ landed

1. ✅ **Already landed** (the "genesis residue" session, ahead of this
   phase): `mkobj.splitobj` / `unsplitobj` (spans above), with the
   `quan`/`owt`/`invlet` rules -- the parent keeps its letter, the
   child is a new id from `World.new_id()`, and `unsplitobj` merges the
   child back into the parent if both are still in the same list (C's
   `save_osplit` restore; the pair lives on `World.split_parent` /
   `split_child`).  Two divergences this phase must live with: the
   child comes back **free** (the caller places it -- C links it into
   the parent's chain), and its `invlet` is cleared.
2. ✅ `throw_obj`'s multishot block (`core.throw._multishot`, C
   171-260 in C's order): the entry gate (`quan > 1` + the
   ammo-with-launcher / WEAPON_CLASS rule, the Confusion half read,
   the Stunned / Fumbling terms named skips -- no such property),
   the skill ladder (`P_SKILL(weapon_type(obj))`: expert +1 falling
   through to skilled's +1, weakmultishot = `ACURR(A_DEX) <= 6` --
   the Role_if wizard / cleric / healer / tourist terms are named
   skips, no role selection), `multishot_class_bonus` (NAMED SKIP --
   the port has no role selection, C's default arm answers: no
   bonus), the race bow / quest-artifact arms (named skips), the
   crossbow-strength rule (C's human 18; the gnome 16 named; the arm
   spends C's own extra `rnd(multishot)` draw so the stream stays
   C's), the final `rnd(multishot)`, the `quan` and `shotlimit`
   clamps, and the "You shoot 3 arrows." line (C 243-268, the
   `multishot > 1 || shotlimit > 0` gate -- a prefixed throw of one
   is voiced, an unprefixed single keeps the port's line, the
   documented divergence).
3. ✅ The volley loop (C 271-284): one `splitobj` per shot, the slot
   clear on the whole-object arm (C's order, the setu* writers),
   `freeinv`, `throwit` (the shot / shots pair rides through to the
   miss line -- §5.12's value, not C's `gm.m_shot` global), and the
   projected-hp abort through `endmultishot` (C 589-601: "You stop
   throwing after the 1st toss."; the port's abort is decision 13 --
   C's loop keeps throwing past a dead target).
4. ✅ `mergable`/`merged` (PLAN-INVENT B) on landing so a second arrow
   stacks with the first -- landed; the landing's writer is
   `invent.stackobj` (C's `drop_throw` calls `place_object` then
   `stackobj`), and it already has a caller: `core.drop.dropz`
   (`drop.py:325-326`).  This phase adds the second caller, not the
   first.
5. ✅ Tests (`tests/test_throw.py`'s phase C section, 9 cases): the
   count ladder and both clamps (the `rnd(1)` draw pinned -- a stack
   throw is NOT draw-free in C), the ammo-with-launcher gate ("You
   shoot 3 arrows." vs the by-hand arm), the crossbow double draw,
   the one-turn / `sum(quan)` conservation exit, the miss line's
   volley ordinal ("The 2nd dagger" -- C's `The()` strips the
   ordinal's own article), the projected-hp abort with C's stop line,
   and `endmultishot`'s last-shot silence; the console's `3t` prefix
   in the keymap table (`ThrowCommand.shotlimit`).  The phase B test
   `test_a_stack_splits_and_one_flies` was re-grounded with the wave:
   its empty `SeqRng` pinned the PORT's old single-shot model; C
   spends `rnd(1)` on every stack throw (rnd.c 60-64), which the
   docstring itself said -- the preset 1 is C's draw now.

**Exit:** ✅ one command, N projectiles, one turn; `quan` arithmetic is
conserved (a `sum(quan)` invariant test over the pack + the floor).

### Phase D — fire, launcher, quiver (~1 session) — ✅ landed

*Needs PLAN-DROP D (`W_QUIVER`, `setuqwep`, `Q`) — ✅ landed (the drop / wield wave).*

1. ✅ `find_launcher` (446-465; C's `bknown` arms reduce to the
   curse field — no belief bookkeeping, so the first non-cursed match
   wins), `autoquiver` (380-442: C's four candidates `oammo` /
   `omissile` / `altammo` / `omisc` and its pick order 432-439, the
   occupied quiver's early return; the `dknown` / artifact /
   `uslinging` rock ladder / `AKLYS` arms are named skips with their
   C spans), `dofire` (468-586: `ok_to_throw` → the quiver → the
   autoquiver refill with C's "You ready:" feedback (the port's prinv
   clears-and-restores the `W_QUIVER` bit around the name, C
   534-536) → C's refusal line (538) → `throw_obj` (582)).
   `endmultishot`'s message landed with phase C.  The fireassist arms
   (557-580: the auto-wield / auto-swap re-queue, the `use_pole`)
   are out with the command queue and the polearm (§3.14 — quivered
   ammo without its wielded launcher takes `throw_obj`'s own by-hand
   path); C's throw-and-return opening (506-509) is phase H's.
2. ✅ `FireCommand(item_id, dx, dy, dz, shotlimit)` + the console's
   three spellings: a bare `f` asks the throw's getdir (the shared
   `f` question, `ui/prompts.ask`); `f<letter>` carries the letter
   through the command (C's doquiver_core fallback, 543-555 — the
   core readies it through `doquiver_core` and throws in one command);
   the `3f` count prefix rides in like `3t` (C's dofire reads
   `gc.command_count` in its `ok_to_throw`, 498).  `step` runs
   `dofire` through `process_events` (the dothrow pattern).
3. ✅ The `ammo_and_launcher` to-hit bonus in `thitmonst` landed with
   phase B (C 2217-2238: `wep.spe - greatest_erosion(wep)` +
   `weapon_hit_bonus`, the −4 by-hand arm), and so did "You aren't
   wielding a bow, so you throw your arrow by hand." with the halved
   range (1637-1650) — phase D's tests pin both through `f`.
4. ✅ Tests (`tests/test_throw.py`'s phase D section, 9 cases): `f`
   with a bow wielded and the quiver full → the volley (the count
   line, the whole-stack slot clear, the wall landing); `f` with no
   quiver → autoquiver readies the arrows and fires in the same
   command; the autoquiver's scan and pick (the occupied quiver
   untouched, oammo over the rest, altammo over omisc, the rock arm,
   the empty pack); `f` with arrows but no bow → the by-hand line and
   half range; the nothing-to-fire refusal (one turn, the world
   undisturbed); `f<letter>` the doquiver_core fallback (+ the stale
   id's refusal); the quiver emptied → the `W_QUIVER` bit gone;
   `find_launcher` (the match, the cursed skip, the NULL guard);
   the one-command / one-turn choke-point exit through `step` (the
   to-hit boundary pinned at its die, the ammo arm's arithmetic).
   The keymap table pins `f` / `3f` / `f<letter>` / ESC.

**Exit:** ✅ `f` and `t` differ exactly where C says they do (the
source of the item and the launcher bonus), and the quiver has one
writer (`wield.setuqwep`; the throw path's slot clears go through it).

### Phase E — up and down (~1 session) — ✅ landed

1. ✅ `toss_up` (`dz < 0`): the ceiling line (C's "%s %s the %s, then
   falls back on top of your %s."), the hitsroof argument's `rn2(5)`
   draw SPENT at C's call site (1591), the potion arm (`potionhit`,
   §5.6 — NAMED skip; since phase F the hitfloor tail's
   `hero_breaks` shatters and destroys the bottle) and the breaktest
   arm (`breakobj` / `breakmsg` — landed with phase F: the object
   shatters on the roof), the `harmless_missile` arm ("It doesn't
   hurt.") and the
   damage arm (`dmgval` / the weight-based fallback, the
   `hard_helmet` cap and its "Fortunately" line, `hitfloor` then
   `losehp` in C's order 1420/1423).  The plan's own item-1 parenthetical
   ("an egg that hits the ceiling breaks") is phase F's `breakobj`
   and landed with it; the plan's
   `monster_yields` mention was wrong — it is not in this span (it
   belongs to `boomhit`, phase H; §1.1 corrected).
2. ✅ `hitfloor` (`dz > 0`): `IS_SOFT` (AIR / CLOUD / IS_POOL →
   `dropy`, no line) / altar (`doaltarobj`, named) / the `surface()`
   line with the seen-trap adjust (TRAPDOOR / pit; C's HOLE arm named
   — the port's `TrapType` has no HOLE member) / `hero_breaks`
   (landed with phase F) / `dropz` (`core.drop.dropz` is C's chain).
   `ceiling()` and `surface()` ported from dungeon.c 1724-1799,
   reduced to the port's terrain set; `harmless_missile` and
   `breaktest` ported whole (pure); `worn.hard_helmet` / `is_metallic`
   (do_wear.c 566-573).
3. ✅ Range-1 / range-0: `u.dz != 0` skips `bhit` entirely (the
   dispatch is before the walk, C's own structure).
4. ✅ Tests (`tests/test_throw.py`'s phase E section, 8 cases): the
   hitsroof boundary (the 0 vs 1..4 die), the potion / egg intact
   landing (the E/F tripwire), the harmless arm, the damage arm in
   C's order, the weight fallback (no draw), the hard helmet (capped
   + the soft hat's other verdict), the `hitfloor` surface arms
   (pool / ice / trapdoor seen vs unseen), and the pure table reads
   (`ceiling` / `surface` / `harmless_missile` / `breaktest`).  The
   phase B test `test_the_dz_landings_are_the_throwers_own_square`
   was RE-GROUNDED with the wave (its empty `SeqRng` pinned the port's
   draw-free up-line; C spends the hitsroof draw and the damage die).
   A lit potion of oil thrown up is still not a special case (§5.6).

**Exit:** ✅ all three `dz` branches are exercised, and `u.dz == 0` is
byte-identical to phase B (the phase B/C/D tests are unchanged apart
from the one re-grounded landing test).

### Phase F — breakage and the object-hit half (~1.5 sessions) ✅ LANDED (Wave 19)

1. `throw.breaktest` / `breakobj` / `breakmsg` / `hero_breaks` /
   `breaks`, `should_mulch_missile`, `harmless_missile`, and a
   `BREAK_EFFECTS: Dict[oclass|otyp, Callable]` registry (the
   `FLOOR_EFFECTS` pattern from PLAN-DROP decision 7) with the
   potion-shatter and egg-splatter entries and *named* empty entries
   for the ones that need `potion.c` / `explode.c`.
2. The `breakobj` branches: the **crackable armour** arm is already
   ported machinery — `is_crackable` calls `erode_obj(ERODE_CRACK)`,
   which is `core/worn.erode_obj` (crystal plate mail and the helm of
   brilliance crack four times before they shatter); mirror Luck −2,
   eggs, boulders / statues. The potion arm is a `BREAK_EFFECTS` entry
   with no body (§5.6); the camera and the pyrolysk stay deferred with
   the waves that own `explode.c` and `apply.c`.
3. `thitmonst`'s `should_mulch_missile` call and the "your arrow is
   gone" path (C: `obfree`, then `return 1` so the caller does not
   place it).
4. Tests: throw a potion at a wall → it shatters (no item, a message,
   no `DamageEvent` — the potion effects are not ported); throw 40
   arrows at a wall → some survive, roughly the C rate (a range test,
   not an exact count); a blessed arrow survives more often than a
   cursed one on the same seed.

**Exit:** breakage is data-driven, every branch names its C, and no
unported branch silently destroys an item (the "no item leak" invariant
of §6.5 covers the destroyed case too).

### Phase G — monsters that throw (`mthrowu.c`, ~2 sessions) — ✅ LANDED (Wave 20)

*Needs PLAN-DROP C ✅ landed (the `W_WEP` bit — on the item, read by
`which_armor`) and, for anything to be *observable*, PLAN-MAKEMON E ✅
landed (the species kits). The phase is writable and testable before E
lands: the tests fill the pack with `conftest.equip`.*

1. ✅ **`mattacku`'s `range2` gate** (§3.11): `range2 = distmin != 1`
   (the remembered position is the live one, §5.13), the melee forms
   (CLAW / KICK / BITE / STNG / TUCH / BUTT / TENT) `continue` at
   range2, AT_EXPL / AT_HUGS / AT_ENGL gated the same way, and
   `AT_WEAP` at range2 routes to `thrwmu` (AT_SPIT's `spitmu` stays a
   named skip until phase H); `step._monster_turn` gains C's PHASE
   FOUR (monmove.c 962-973): a monster that can see the hero and has
   an `AT_WEAP` attack takes the shot after the sight check, before
   the chase step — through `process_events`, the producer pattern.
2. ✅ `m_carrying`, `m_useup`, `m_useupall`, `m_has_launcher_and_ammo`,
   `linedup` (the hero-target shape; the boulder arms named skips),
   `m_lined_up` / `lined_up`, `monmulti`, `monshoot`, `thrwmu`.
   `linedup_callback` (1294-1327) is NOT ported as a separate
   function: its only consumer is the deferred `thrwmm`, and the
   direction it computes (`gt.tbx/tby`) is `sgn(hero - mon)` at
   `thrwmu`'s call site — one line, named in the module docstring.
3. ✅ `select_rwep` + `mon_wield_item` + `Monster.weapon_check`
   (§3.10).  The two selection functions live in `core/mthrowu.py`
   (their only callers are in this file; `core.weapon` keeps the
   raising stubs and the `test_weapon.py` stub-surface test stays
   green).  `weapon_check` is a `Monster` field defaulting to
   `NEED_WEAPON` — a DOCUMENTED divergence from C's zeroed struct
   (makemon.c 1235): C's `NO_WEAPON_WANTED` default would skip the
   wield attempt and never arm a kit monster; the port's default is
   the state the throw path actually drives.
4. ✅ `m_throw` (the hero branch of the per-tile switch; the
   `MT_FLIGHTCHECK` macro as `_flight_blocked`; the per-tile monster
   branch SKIPS — §5.7's no-ohitmon consequence; the flight walks
   here, NOT on `core.bhit` — C's loop is its own), and `drop_throw`.
5. ✅ `thitu`: the `u.uac + tlev <= rnd(20)` differential (the
   computed `worn.uac`, the §6 trap), "X misses you." / "You are
   almost hit by X." / "You are hit by X!", the acid / silver /
   potion / stoning / poison specials reduced to named skips, `losehp`
   → `DamageEvent` + `process_events`, `stop_occupation` (§2.6 — the
   meal-interruption test pins the path; the generator must be primed
   first, the occupation protocol).
6. ✅ Tests (`tests/test_mthrowu.py`, 14 cases -- 1818 -> 1832):
   the pack helpers,
   `thitu`'s miss band (`tlev` 8 vs. the computed AC 5, the boundary
   pinned at 13 / 12), `drop_throw`'s pie-break / dagger-land / mulch
   arms, `monmulti`'s gates and draw, `select_rwep`'s preference and
   the zero-draw empty pack, `mon_wield_item`'s wield / already-wielded
   / empty-pack arms, `linedup`'s straight / diagonal / L-shaped / walled
   lines, the §6.2 tripwire (an unarmed goblin neither throws nor
   draws — the empty `SeqRng`), the end-to-end `thrwmu` throw (the
   miss and the hit, every draw in C's order: monmulti's
   `rnd(multishot)`, dmgval's die, thitu's `rnd(20)`, the landing's
   mulch roll), `m_throw`'s monster-skip and wall-stop, the stack
   split, the `range2` gate (a distant goblin does not claw through
   the room), and the meal interruption.

**Exit:** ✅ `mthrowu` is 17/28 ported with the eleven deferrals named;
`mattacku` cannot melee at range; the demo's seeded game is unchanged
with unarmed monsters (the §6.2 tripwire test pins the zero-draw
path), and changes *only* where a monster is armed.

**Landed notes (the recovery-round lessons applied):** the volley
loop's SeqRng must carry EVERY draw in C's order — `monmulti`'s
`rnd(multishot)` comes FIRST (it is computed before the first
`m_throw`), then per shot: dmgval's die, `thitu`'s `rnd(20)`, the
landing's mulch roll; and a `DamageEvent` is an INTENT — a test that
asserts hero hp must run `process_events` (the step pattern).  A
monster that wields a NEW weapon spends its action on the wield
(C 1187-1188: `mon_wield_item` returns 1, `thrwmu` returns) — the
test that wants the throw in the same turn pre-wields with
`conftest.equip(wield=True)`.

### Phase H — spit, gold, and the throw-and-return (~1 session)

1. ✅ `spitmm` (hero-target half) + `spitmu`: the
   `mksobj(BLINDING_VENOM)` / `ACID_VENOM` (a no-draw `_NoDrawRng`
   stand-in pins C's init=FALSE), the `rn2(BOLT_LIM - dist)` gate
   (spent at C's call site; a miss frees the venom), the blinding
   effect through `m_throw`'s 755-778 arm (the `rnd(25)` blindinc +
   the "blind" StatusEvent -- `apply_blind` is the choke point's;
   the `resists` / visor / blindfold reads are named skips, the props
   wave) and the acid venom's damage arm (`thitu`'s new
   `damage_type` parameter carries C's acid kill-type).  The
   monster-target half (`gm.mtarget`) rides `ohitmon`'s wave; the
   dry-rattle (no `mcan`), `nomul` and pet-hunger arms are named
   skips.  `mattacku`'s `AT_SPIT` arm now routes at range2 (C
   878-881).  Tests: the blinding hit (the StatusEvent applied
   through `process_events`, the venom broken on the hit landing),
   the acid damage + the miss-gate free, the no-line no-draw
   tripwire + the wall refusal, and the `mattacku` route (spit at
   range, bite at melee).
2. ✅ `throw_gold` (`dz == 0`): the whole pile, the quiver coin, the
   leprechaun-bribe message; needs PLAN-INVENT E.
   **Landed (Wave 44):** `throw.throw_gold` (dothrow.c 2713-2789 --
   the whole pile as ONE object, the zero-direction refusal with the
   unsplitobj merge-back, the dz arms with C's literal "gold" lines,
   the first-square probe with NO water-wall arm, the bhit flight and
   the monster hand-off) + `kick.ghitm` (dokick.c 294-407, where
   C's lives: the three gates -- the forced wake + draw-free miss,
   the stuck harmless hit, the catch -- and the verbalize ladder:
   the shopkeeper robbed / credit arms, the priest, the mercenary
   bribe with the four PM rows; the isgd arm a named skip).  The
   throw_obj branch (C 104-116) runs BEFORE canletgo / the MJOLLNIR /
   boulder / zero-direction refusals, with the quiver exception
   (`obj != uquiver`: quivered gold flies as ordinary ammo, one coin
   per shot).  Tests: `tests/test_throw_gold.py` (20 cases), the
   quiver exception mutation-checked.  C facts pinned: throw_gold's
   range has NO `max(1)` clamp (unlike throwit); C's lines read the
   LITERAL "gold" (pline_The), not the flyer's doname; ghitm's wake
   is FORCED (not tmiss's rn2(3)) and its miss() is draw-free; the
   setmangry rn2(4) is SPENT even though anger is a named skip.
3. ✅ The throw-and-return weapon (aklys): `ARWEP` is already data;
   `throwit`'s `return_throw_to_inv` / `impaired` branches and
   `sho_obj_return_to_u` as a no-op; C's `rn2(100)` return, the
   "returns to your hand!" and the miss-return hit for `rn2(2)`.
   **Landed (Wave 22):** `throw.auto_return` (the AutoReturn macro,
   30-34 -- the wielded-aklys arm only; the Mjollnir / boomerang arms
   named out), `throw.return_throw_to_inv` (1910-1965: the split-undo
   half named -- the aklys row never merges), `throwit`'s return
   branch (1721-1834: the journey / catch / miss-return / fail arms,
   the tethered slip-from-the-hand rules, the `wep_mask` /
   `twoweap` parameters threaded from `throw_obj`'s loop), the
   tethered range cap (1666-1669: `min(range, isqrt(arw->range))`),
   the ceiling arm (1582-1589: the aklys thrown up hits the ceiling
   and returns -- BEFORE the hitsroof draw, so no `rn2(5)` is spent),
   and `mthrowu.return_from_mtoss` (849-965: the monster's tether --
   the journey / catch / miss-return arms, the loud-snap fail, the
   notcaught floor chain) with `m_throw`'s tethered arms (584-587,
   787-833).  The boomerang branch (1603-1613) stays named: its
   flight is `boomhit`, not ported.
4. ✅ The cursed / greased slip (`rn2(7)` → a random direction):
   **landed (Wave 23)** -- `throwit`'s 1528-1549 half at C's own
   position (the top of `throwit`, so a cursed / greased stack
   volleys with a roll PER SHOT): the `rn2(7)` spent only when the
   item is cursed or greased AND the throw has a horizontal
   component, the misfire line (ammo with its launcher), C's "slips
   as you throw it!" (greased OR a throwing weapon), the
   `rn2(3) - 1` re-aim with the (0, 0) pair's `dz = 1`, and the
   `impaired = TRUE` the return / ceiling arms read; `m_throw`'s
   622-637 half with its own (0, 0) pair's `drop_throw` at the
   thrower's feet (the verbose line spoken unconditionally -- the
   module's no-vision-gating rule; C's misfire verb arm named: the
   monster's ammo is never cursed / greased in the port's kit data).
   The stamina drop (`calc_capacity` + the hp/weight rule, C
   1551-1562) stays §5.14's named skip (PLAN-INVENT D).
5. Tests: spit venom at the hero from 3 tiles (blinded, 0 damage);
   throw 50 gold → the pile lands, `hero_gold` drops by 50; a cursed
   dagger sometimes goes sideways (✅ the slip half: 5 hero cases +
   3 monster cases, both sides mutation-checked -- the gate tests
   stay green under the mutation, the slip tests turn red); the
   aklys comes back to the hand (✅ the aklys half: 7 hero cases in
   `test_throw.py` + 4 monster cases in `test_mthrowu.py`, both
   mutation-checked).

**Exit:** `dothrow.c` is 28/39 and `mthrowu.c` 20/28 (`spitmu` +
`spitmm` landed with item 1, `return_from_mtoss` with item 3), with
every deferred function in §5 and a test naming the wave that owns
it.  The slip roll (item 4) is in `throwit` / `m_throw` (both spans
ported, NOT a shared helper -- C has the roll twice, so the port
does too); only gold (item 2) waits for PLAN-INVENT E.

### Phase I — deferred, listed so nobody re-decides

1. Migrate `zap.py`'s beam onto `core/bhit.bhit` (the two walkers
   should be one; the beams' "always hit the first monster, no landing"
   semantics have to be expressed as a `BhitType.ZAPPED_WAND` mode
   first). **Not in this wave** — it would put the pinned zap tests
   inside a throwing change.
2. `hurtle` / `mhurtle` / `walk_path` (knockback) → the `zap.c` /
   `explode.c` wave.
3. ~~Breath weapons (`breamm`/`breathwep_name`/`rnd_hallublast`)~~ →
   **DONE by PLAN-BREATH.md** (waves 29 + 33): they are
   `dobuzz(BZ_M_BREATH(...))`, i.e. a *beam*, and they share nothing
   with this file but the `m_lined_up` predicate (which this plan
   landed and breath consumes).
4. Monster-vs-monster (`ohitmon`, `thrwmm`) → `mhitm.c`.
5. Iron bars (`hit_bars`/`hits_bars`) → the day `IRONBARS` terrain is
   generated.

---

## 5. Deliberate divergences

1. **No animation.** C flashes the glyph along the path (`tmp_at`,
   `nh_delay_output`). The console redraws per turn; the flight is
   invisible and the events say where it went.
2. **No knockback.** `hurtle`, `mhurtle`, `walk_path` and the
   levitation recoil in `throwit` (1683-1684) are deferred; the *range*
   halving under levitation is kept, the movement is not.
3. **No shops.** `check_shop_obj`, `ship_object`, `unpaid` billing in
   `dothrow.c` / `throwit` / `drop_throw` are PLAN-SPECIAL-ROOMS; a
   thrown item is never billed.
4. **No swallow.** `swallowit`, the `u.uswallow` branches of `throwit`
   and `throw_obj`'s `ball.c` bookkeeping do not exist (`AT_ENGL` is a
   STUB in `mhitu`).
5. **No unicorns, no gems-as-gifts.** `gem_accept`, `ucatchgem`,
   `u_catch_thrown_obj` — the demo's bestiary has no unicorn and the
   hero cannot polymorph.
6. **Reduced breakage effects.** The potion's contents are not applied
   (no `potionhit`), the camera releases no demon, a wand that breaks
   does not explode. The *object* is destroyed, the *effect* is a
   registry entry with its C span and no body.
7. **No monster-vs-monster throw.** `ohitmon` is 183 lines of
   `mhitm`-shaped combat (`mdefend`, `monkilled`); it lands with
   `mhitm.c`, not here. Consequence: a monster's missile passes through
   another monster (C would stop it) — visible only once monsters fight
   each other.
8. ~~**No monster tether return** (`return_from_mtoss`): a monster's
   aklys is thrown and stays thrown.~~  **LANDED with phase H item
    3** (Wave 22): `return_from_mtoss` is ported and `m_throw`'s
   tethered arms route the WIELDED aklys home.  The hero's tether
   (`throwit`'s return branch, `auto_return` / `return_throw_to_inv`)
   landed with it.  The tether's display flight stays §5.1's no-op.
9. **No hero catching.** A missile aimed at the hero always resolves as
   a hit or a miss; there is no "you catch it".
10. **No iron bars.** `IRONBARS` is never generated, so `hit_bars` /
    `hits_bars` are named and not ported; `blocking_terrain` treats the
    terrain value as blocking, which is what C does for everything else.
11. ~~**Breath weapons are a different plan.**~~ They live in the same
    C file only by history; the machinery is `zap.c#dobuzz` with
    `BZ_M_BREATH`, plus `mspec_used` bookkeeping — **RESOLVED:**
    PLAN-BREATH.md landed all of it (waves 28-33; `breamm` / `breamu`
    in `core/mthrowu.py`, the `mspec_used` cooldown in `step`), without
    waiting for `mcastu.c`.
12. **`m_shot` is a local, not a global.** C's `gm.m_shot` (the volley
    counter) exists so `pline` can say "the 2nd arrow misses"; the port
    passes a `Volley` value.
13. **Monsters have no remembered hero position** (§3.12) and no
    `mavenge`/`mux`; `linedup` and `range2` read the live position.
14. **No encumbrance refusal.** `ok_to_throw` (dothrow.c 310) calls
    `check_capacity()`, and `throwit` drops the hero's stamina by the
    weight thrown; `near_capacity` / `calc_capacity` / `weight_cap`
    are PLAN-INVENT D's and do not exist, so the "carrying too much to
    throw" refusal and the stamina drop are named skips (not silent
    gaps) until that phase lands.  Nothing else in the throw path
    reads capacity.
15. **`mshot_xname` takes the volley number instead of a global.**
    C reads `gm.m_shot.i` / `.n` (`objnam.c` 1095); the port's helper
    takes `shot` / `shots` parameters — the same `Volley`-as-a-value
    rule as §5.12.

---

## 6. Traps

- **`mattacku` has no distance gate today.** Verified: `mattacku`
  (`core/mhitu.py:531`) loops over `NATTK`, skips
  `distance_atk_type(aatyp)` (SPIT / BREA / MAGC / GAZE) and `AT_EXPL` /
  `AT_ENGL`, and runs *everything else* through the melee hit test.
  `AT_WEAP` is not a distance type, so a distant monster with `AT_WEAP`
  would claw the hero across the room. Only `step._monster_turn`'s
  `distmin(...) == 1` call site keeps that from happening. Add the
  `range2` guard **before** the first ranged call site (§4 G1), and give
  the guard its own test.
- **The pinned seed is the real risk of this wave.** `PM_GOBLIN` has
  `AT_WEAP` (`monst_data.py:2858`) and goblins are one of the demo's
  three monster kinds. The moment `_monster_turn` calls `mattacku` from
  range, every distant goblin takes a turn it did not take before. The
  demo's monsters carry no items, so `thrwmu`'s early return must draw
  **nothing** — `mon_wield_item` with an empty pack, then `select_rwep`
  → `None`. Prove it with a `SeqRng` that would raise on exhaustion and
  a `test_same_seed_same_game` that must not move.
- **`owt == 0` means infinite range — resolved in phase 0.**
  `range = urange - owt / 40`; the demo's hand-built items had
  `owt = 0`, so every dagger would have flown its full `ACURRSTR / 2`.
  The range function does NOT special-case 0: `worldgen._stamp_weights`
  gives every hand-built item the `obj->owt = weight(obj)` mksobj would
  have given it (`_new_world_demo` / `_new_world_generated`, no draws),
  so the formula reads a real table weight from the start.
  `tests/test_throw.py` asserts both arms (the stamped boulder flies
  1 square, an unstamped one 6) so a regression fails there.
- **`consume_item` will eat the stack.** `items.consume_item` pops from
  `world.items` unconditionally; a thrown item goes through
  `invent.freeinv` (pack → loose) and `useup` (one at a time), and a
  stack that goes to zero is `useupall`. A phase that calls
  `consume_item` on the split child deletes an item that is still on
  the floor and takes its id out of `world.items` — the suite will not
  notice (§2.3, §6.5).
- **A split child is a new object with a new id; the parent keeps the
  letter.** Every test that wants to assert something after the throw
  must look the item up (`world.items_at(pos)`) rather than hold the
  `Item` or its id across the split — the child is what flies, and it
  may merge into another stack or be destroyed on landing
  (`should_mulch_missile`). The three exits (landed, merged, destroyed)
  must each be a test.
- **`place_object` must set `pos`, `lev` and nothing else.** The floor
  is the `lev`-filtered `world.items`; an item placed with the
  thrower's stale `lev` on a level change is a cross-level ghost
  (PLAN-STAIRS decision 3). The throw path never changes level, so it
  copies `lev` from the thrower — one line, one test.
- **Clear `owornmask` on the flying copy — already true.** C does
  `singleobj->owornmask = 0L` right after the split (mthrowu.c:618,
  "threw one of multiple weapons in hand?"); `core.mkobj.splitobj`
  sets `owornmask=0` and clears `invlet` in the same
  `dataclasses.replace` (`mkobj.py:779-780`), so there is nothing for
  the throw path to clear.  *What still matters*: the item the hero
  throws may be the WIELDED one (`throw_obj` reads `obj == uwep`), and
  THAT slot is the caller's to clear (`setuwep(0)` before `freeinv`) —
  the split child's mask is a different question from the parent's.
- **`_item_by_letter` does not drift — already fixed.** It reads
  `Item.invlet` (`ui/console.py:84-97`), not an index into the pack, so
  the "item 2's letter changes under the player's fingers" defect
  PLAN-INVENT A fixed is not a throw-wave risk.
- **`t` collides with take-off AND with talk** (§2.7). Change the
  keymap in the same commit as the command, move talk to `#talk`,
  update `main.py`, `README.md` and `tests/test_console.py`, and keep
  the case-sensitivity change PLAN-DROP decision 4 makes — `w`/`W`,
  `t`/`T`, `d`/`D`, `f`/`F` all depend on it.
- **Throwing the wielded weapon.** `throw_obj` reads `obj == uwep` for
  the `W_WEP` mask (the throw-and-return path needs it back) and clears
  the slot with `setuwep(0)` before `freeinv`. Without PLAN-DROP C this
  cannot be written correctly — `hero.wielded` would dangle at a floor
  item, and `items.wielded_of`'s "validate the id" fallback would hide
  it. **Landed** (the drop / wield wave): the field is gone — the slot
  is the `W_WEP` bit and `wield.setuwep` its single writer, so the
  dangling-id class of bug is unrepresentable and the gate is
  satisfied.
- **Direction has no `dz`.** The demo prompt returns a `Direction`; a
  throw needs `u.dx/u.dy/u.dz`. Passing a `Direction` and treating "no
  monster" as "land at the wall" silently turns "throw up" into "throw
  east".
- **The volley outlives the target.** Damage is applied by
  `process_events` *after* the producer returns, so a naive loop throws
  all N missiles at a monster the first one already killed and each hit
  emits a `DamageEvent` against a dead actor (`apply_damage` no-ops,
  but the messages lie). Track projected hp, as `mhitu.mattacku` does.
- **`thitu`'s differential is `u.uac + tlev > rnd(20)`, and
  `u.uac` is not `hero.ac`.** It is C's 10-based AC (lower is *better*
  for the defender, negative is possible) fed straight into the sum —
  the opposite convention from `known_hitum`'s `20 - mdat.ac` on the
  monster side. In pyhack the hero's effective AC is the **computed**
  `worn.uac(world, hero)` (`10` base, `5` in chain mail), exactly as
  `mhitu.mattacku` already reads it; using the raw `hero.ac` skips every
  piece of worn armour. `tlev` then carries the distance and the
  launcher bonus. Pin both sides of the boundary with a `SeqRng` test,
  or the first monster volley is inverted.
- **`select_rwep`/`mon_wield_item` raising from a live path.**
  `thrwmu` calls both on its first line; if a phase wires `AT_WEAP` →
  `thrwmu` while they are still `NotImplementedError`, the demo becomes
  a traceback the first time a goblin has a stick. They are phase G3,
  *before* the wiring in G2.
- **`stop_occupation` keeps its events** (§2.6). It exists and returns
  the generator's `StopIteration` value plus the "You stop …" line
  (`core/occupation.py:158`), so `m_throw`'s "your meal is interrupted"
  and the meal's own reset line both ride on IT — the phase-G test is
  what proves the path, not the helper.
- **Spit creates an object from nothing.** `spitmm` does
  `mksobj(BLINDING_VENOM, TRUE, FALSE)`; that object needs an id
  (`World.new_ident`), a `quan`, and a `world.items` entry, and it is
  *not* in the monster's inventory, so `m_useup` cannot free it —
  `m_throw`'s "VENOM is not in minvent" comment (mthrowu.c:600) is the
  rule: a venom object is `OBJ_FREE` and dies in `drop_throw`.

---

## 7. What this unblocks / what blocks it

| unblocked | was |
|---|---|
| `t` / `f` — the two missing combat commands | no command at all |
| the hero's first ranged attack | melee only (bump to attack) |
| monsters that can hurt the hero from more than one tile | `distmin == 1` |
| `splitobj` / `unsplitobj` | ✅ landed early (the "genesis residue") |
| `stackobj`'s second caller, `place_object`'s next one | `dropz` is already both (`drop.py:325-326`) |
| `select_rwep` / `mon_wield_item` / `weapon_check` | three STUBs |
| a real second user of the weapon tables (RWERP/ARWEP/BOLT_LIM) | data with no consumer |
| `stop_occupation` as a second caller | ✅ exists (`occupation.py:158`); the meal already stops |
| a reduced `bhit` (✅ landed: `core/bhit.py`) for the beams to migrate onto later | `rules.find_target_in_line` (a straight line, no landing square) |
| quiver / launcher semantics (`f`, `W_QUIVER`) | state with no behaviour |
| `dmgval` against the hero (`&gy.youmonst`) | ✅ landed: `hero.mdata = MONS[PM_HUMAN]` |
| shop theft by throwing, monster-vs-monster throws | listed, owned elsewhere |

| needs | from |
|---|---|
| `Item.quan` / `owt` / `invlet`, `invent.{freeinv,useup,useupall,delobj}`, `carrier` | PLAN-INVENT A ✅ landed |
| `mkobj.place_object` (the floor writer — not `invent.place_object`) | PLAN-INVENT A ✅ landed |
| `mergable` / `merged` / `stackobj` (landing stacks) | PLAN-INVENT B ✅ landed |
| `xname` / `doname` / `an` / `the` / `singular` (every line) | PLAN-INVENT C — the reduced `invent.doname` / `mshot_xname` serve until then |
| `near_capacity` / `calc_capacity` / `weight_cap` (the stamina drop, the encumbrance refusal) | PLAN-INVENT D ✅ landed; the encumbrance refusal closed in Wave 92 (§5.14's first half); the stamina drop stays a named skip |
| `hero_gold` (throwing coins) | PLAN-INVENT E |
| `World.new_ident` (split children, venom objects) | PLAN-MAKEMON B ✅ in substance (`splitobj`'s child uses `world.new_id`) |
| `setuwep` / `W_WEP` / `welded` (throwing the wielded weapon) | PLAN-DROP C ✅ landed (**hard**) |
| `setuqwep` / `W_QUIVER` / `doquiver_core` (`f`) | PLAN-DROP D ✅ landed |
| `mksobj` (venom, and ammo for monsters to carry) | PLAN-MKOBJ B |
| `m_initweap` / `m_initthrow` / `mongets` (monsters with ammo) | PLAN-MAKEMON E ✅ landed |
| `potionhit` (a broken potion's contents) | a potion-throwing wave |
| the breath engine (spit is not breath; breath is not here) | ✅ PLAN-BREATH.md — landed (waves 28-33; `breamm` / `breamu` in `core/mthrowu.py` consume the `range2` gate this plan landed) |

---

## 8. Definition of done

- [x] `core/bhit.py` exists with the C spans in its docstring and the
      deferrals named (phase A ✅); `core/throw.py` exists with the
      phase-0 needs list and the named skips (phase B ✅);
      `core/mthrowu.py` is phase G's
- [x] `t<letter>` + direction throws (✅ phase B — the keymap is
      case-sensitive and its table test pins the `t` / `#talk` move);
      `f` fires from the quiver (✅ phase D — the `f` / `f<letter>` /
      `3f` spellings, the autoquiver refill, the quiver's one writer)
- [ ] a stack splits, one object flies, it lands / merges / is
      destroyed — all three exits tested
- [x] `multishot` is one turn for N missiles, with the skill /
      launcher rules and `shotlimit` respected (phase C ✅; the role /
      race rules are named skips -- the port has no role selection and
      no race)
- [x] `bhit` returns the landing square for the edge / wall / closed
      door / first-monster / range-exhausted cases (`tests/test_bhit.py`)
- [ ] `breaktest` / `breakobj` / `breakmsg` / `should_mulch_missile` /
      `harmless_missile` ported, with a `BREAK_EFFECTS` registry whose
      unported entries name their C
- [ ] `mattacku` has the `range2` gate and a test that a distant
      `AT_WEAP` monster cannot melee
- [ ] `thrwmu` / `monshoot` / `monmulti` / `m_throw` / `thitu` /
      `drop_throw` / `m_useup` ported; a monster with ammo throws,
      one without draws nothing
- [ ] `select_rwep` / `mon_wield_item` no longer raise;
      `Monster.weapon_check` exists
- [x] `occupation.stop_occupation` exists and interrupts a meal
      (already true before phase 0 — §2.6)
- [x] `hero.mdata == MONS[PM_HUMAN]`; `test_same_seed_same_game`
      unchanged; the unarmed demo draws exactly what it drew before
- [ ] `mypy` clean, `flake8` clean, the suite green
- [ ] `ARCHITECTURE.md` gains the `dothrow.c` / `mthrowu.c` / `bhit`
      rows, `CHANGES.md` a Wave 7 entry, `README.md` / `main.py` the
      new keys
