# SESSIONLOG test_zap.py

Ground truth: `../NetHack` only.  In this review snapshot `core/` holds only
`types.py`, so `core.zap.use_wand` cannot be read: every *port* claim in the
file was either left alone or relabelled "PORT MODEL", and only the claims the
file makes **about C** were settled for real.

## Verified C ground truth

The path a hero's wand zap actually takes:

* `dozap` (zap.c 2641-2697): `getobj("zap", zap_ok, ...)` -> ECMD_CANCEL if
  null (2652-2654) -> `need_dir = objects[obj->otyp].oc_dir != NODIR` (2658)
  -> **`zappable(obj)`** (2659) -> cursed backfire `!rn2(WAND_BACKFIRE_CHANCE)`
  (2661) -> `getdir` (2667) -> `weffects(obj)` (2687) -> "turns to dust" +
  `useupall(obj)` only when `obj->spe < 0` (2691-2693) -> ECMD_TIME.
* `zappable` (2527-2536) is where the charge goes: `if (wand->spe < 0 || (wand->spe
  == 0 && rn2(WAND_WREST_CHANCE))) return 0;` then, for a `spe == 0` wand,
  "You wrest one last charge from the worn-out wand." and `wand->spe--`.
  `WAND_BACKFIRE_CHANCE` = 100, `WAND_WREST_CHANCE` = 121 (hack.h 1427-1428).
* `weffects` (3444-3490) ray branch: `otyp >= WAN_MAGIC_MISSILE && otyp <=
  WAN_LIGHTNING` -> `ubuzz(BZ_U_WAND(BZ_OFS_WAN(otyp)),
  (otyp == WAN_MAGIC_MISSILE) ? 2 : 6)` (3477-3479) -- so **nd = 6 for fire,
  cold, sleep, death and lightning** and 2 for magic missile.
  `BZ_OFS_WAN`/`BZ_U_WAND` are hack.h 1493-1497, `ZT_* = AD_* - 1` is zap.c
  45-52, and `zhitm` re-derives it as `zaptype(type) % 10` (4259).
* `dobuzz` (4793-5051): `range = rn1(7, 7)` (4837) -- **this tree's
  `rn1(x,y)` is `rn2(x) + y`** (hack.h 1552), not the old `rnd(x)+y-1`, so the
  range is 7..13 -- then per step: off-map/STONE -> `make_bounce` (4848-4849),
  `zap_over_floor` (4872), the monster at the square, the to-hit
  `zap_hit(find_mac(mon), spell_type)` (4886), reflection, `zhitm` (4899), the
  kill/heal branches, the plain `hit(flash_str(...), mon, exclam(tmp))` for a
  surviving target (4949-4950), `range -= 2` (4965).  It does **not** stop at
  a monster (only the fireball and the Riders do).
* `zap_hit` (4718-4734): `chance = rn2(20)`; `!chance` -> `rnd(10) < ac`, else
  `3 - chance < AC_VALUE(ac)`.  A real extra draw the port does not model.
* `zhitm` (4251-4412) per arm:
  - **ZT_FIRE** (4274-4291): `resists_fire(mon) || defended(mon, AD_FIRE)` ->
    shield and no damage; else `tmp = d(nd, 6)` = **6d6**, `+7` if
    `resists_cold(mon)`, then `burnarmor` and `!rn2(3)` item destruction.
  - **ZT_SLEEP** (4306-4312): `tmp = 0;` then `sleep_monst(mon, d(nd, 25),
    WAND_CLASS)` = **6d25**.
  - **ZT_DEATH** (4313-4355): `mon->data == &mons[PM_DEATH]` -> `healmon(...)`
    and `tmp = 0`; else `nonliving(mon->data) || is_demon(mon->data)
    || is_vampshifter(mon) || resists_magm(mon)` -> shield, `tmp = 0`; else
    `tmp = mon->mhp + 1` (instant kill, no saving throw).
  - tail: `resist(mon, type < ZT_SPELL(0) ? WAND_CLASS : '\0', 0, NOTELL)` and
    `tmp /= 2` when `tmp > 0` (4403-4405).
* `sleep_monst` (**mhitm.c 1222-1246**): `resists_sleep(mon) ||
  defended(mon, AD_SLEE) || (how >= 0 && resist(mon, how, 0, NOTELL))` ->
  `shieldeff` only; else `amt += mon->mfrozen; mon->mcanmove = 0;
  mon->mfrozen = min(amt, 127)`.  It never touches `msleeping` -- a zapped
  monster is **paralysed**, not asleep.  `amt <= 0` is the
  "sleep until awakened" arm (`msleeping = 1`), which a `d(nd, 25)` ray never
  reaches.
* `slept_monst` (mhitm.c 1248-1257) is only the "grip relaxes" line;
  `slept_monst`/`sleep_monst` print nothing else.  "falls asleep" belongs to
  the *potion* (potion.c 1805) and the *trap* (trap.c 1588, `rnd(25)` with
  `-1` as `how`), and the sleeping-gas trap's own `sleep_monst` call takes
  `-1` so that `resist()` is skipped.
* `shieldeff` (**display.c 1109-1124**) draws sparkle glyphs and prints **no
  text**.  So "the goblin is unaffected" is nowhere on the monster side of the
  zap path: C's only line for a resisted ray is the generic
  `hit()` = "%s %s %s%s" (zap.c 3569-3582) with `exclam(tmp)`
  (3560-3567: `force == 0` -> ".").  "You seem unaffected." (zap.c 4509) and
  "The <mon> is unaffected." (mthrowu.c 436, acid venom) are other paths.
* resistance sources: `resists_fire(mon)` = `Resists_Elem(mon, FIRE_RES)`
  (monst.h 286) tests `(mresists | mextrinsics | mintrinsics) & MR_FIRE`
  (mondata.c 129-172), plus wielded artifacts and worn dragon armor.  The
  **demon bit is not consulted**: `is_demon(ptr)` is `mflags2 & M2_DEMON`
  (mondata.h 110), not `mlet == S_DEMON`, and the Riders are S_DEMON without
  it (monsters.h 3141-3143).  Every M2_DEMON row in monsters.h does carry
  MR_FIRE, but the djinni (monsters.h 3188-3194) is mlet S_DEMON with
  `MR_POISON | MR_STONE` only -- it burns.
* `nonliving(ptr)` = `is_undead(ptr) || ptr == &mons[PM_MANES] ||
  weirdnonliving(ptr)`, `weirdnonliving` = `is_golem(ptr) || mlet == S_VORTEX`
  (mondata.h 218-220); `is_undead` is M2_UNDEAD (95), `is_golem` is S_GOLEM
  (108).
* wand rows: `WAN_MAGIC_MISSILE, WAN_FIRE, WAN_COLD, WAN_SLEEP, WAN_DEATH,
  WAN_LIGHTNING` are contiguous and all `oc_dir == RAY` (objects.h 1488-1500);
  generated charges are `rn1(5, (oc_dir == NODIR) ? 11 : 4)` = **4..8 for a
  RAY wand** (mkobj.c 1115-1127).
* a missing wand never reaches dozap's switch: `zap_ok` accepts WAND_CLASS
  only (zap.c 2631-2637) and getobj answers `You("don't have anything %sto
  %s.", ...)` -> "You don't have anything to zap." and a null object
  (invent.c 1912-1914).

## What was wrong (and was fixed)

1. **`test_fire_wand_deals_flat_six_damage` promised a flat 6** (name) while
   its own comment said six d6.  C is `d(6, 6)` = 6..36 (zap.c 3477-3479 +
   4279).  Renamed `test_fire_wand_deals_six_d6_damage`.
2. **the presets could not tell 6d6 from a flat 6.**  Seven presets, all 1s,
   sums to 6 either way -- exactly the "a port constant equal to the die's
   maximum" trap.  Now `SeqRng(2, 1, 1, 1, 1, 1, 2)` = 7 damage, so the goblin
   ends on **1** hp and a flat-6 model fails.  The first and last preset are
   equal on purpose: the port may draw the beam's range before or after the
   dice, and a 2 in either slot still reaches a target two squares away.
3. **"the first draw is the beam range (C: 7 + rnd(7))"** -- C is
   `rn1(7, 7)` = `rn2(7) + 7` = **7..13** (zap.c 4837 + hack.h 1552), not
   8..14.  Comment rewritten, and it now names the range draw and the six
   damage dice separately.
4. **`test_death_wand_resisted_by_undead` attributed the port's set to C.**
   C's escapes are `nonliving` (undead | manes | golem | vortex) `|| is_demon
   || is_vampshifter || resists_magm`; the port's "undead / demon / golem" is
   three of those seven.  The docstring now quotes the C predicate and labels
   the port's a simplification.  (The docstring's other two claims -- the
   death ray kills outright with `mhp + 1`, and C heals only the *Death*
   monster -- were right and keep their citations, 4354 / 4315-4321.)
5. **"is unaffected" is not a C message for a monster.**  `shieldeff` is
   sparkle glyphs only (display.c 1109-1124); C's only line on this hit is the
   generic `hit()` line.  The assertion stays (it pins the port's rendering,
   a port-wide wording like `test_potions.py`'s) but is now labelled PORT
   MODEL with the C line quoted next to it.  The state assertion
   (`hp == 3`, neither healed nor hurt) is the C part.
6. **`test_sleep_wand_puts_to_sleep`: `sleeping == 25` is not C.**  C is
   `sleep_monst(mon, d(6, 25), WAND_CLASS)` = 6d25, capped at 127, stored in
   `mfrozen` with `mcanmove = 0` -- and it is *not* `msleeping`.  The 25 is a
   port constant that equals the die's maximum, and `test_potions.py` already
   pins the same 25 for the sleeping-gas trap and for this wand, so it is a
   port-wide duration: assertion kept, docstring now says all of that.
   "falls asleep" is the potion's/trap's line, never the wand's.
7. **`test_demon_resists_fire_wand` pinned a port shortcut as if it were the
   rule.**  C tests with `resists_fire(mon)`, i.e. the permonst row's
   `MR_FIRE` (plus instance resistances and artifacts), never the demon bit;
   the djinni is the counter-example.  Assertion kept, docstring relabelled
   PORT MODEL with the C rule and the counter-example cited.
8. **`assert_item_locations(w)` in the fire test was vacuous**: the wand is
   deleted, so `w.items` is empty and the helper's loops have nothing to walk.
   Removed with its import; `w.items == {}` already says the one thing that
   was being checked.
9. **`test_missing_wand_is_a_message_not_a_crash` checked `ev[0].text`.**
   Now it collects the `MessageEvent`s (asserting there is at least one -- the
   point of the test is "a message, not a crash"), still requires the port's
   word "wand", and adds `hp == 8` so the refusal is also "nothing happened".
   C's own line here is "You don't have anything to zap."
   (invent.c 1912-1914) -- the port's wording is its own rendering, labelled.
10. **"a beam with no target" presets were too small to pin a hit.**  The
    death and demon tests left `hp` unchanged, which a beam that fell short
    would also do; both now use `SeqRng(2)` (range 9 via `rn2(7)+7`, or 2 via
    a `randint`, either way enough to cross two squares).  The sleep test got
    the same treatment (there a short beam would have shown up as
    `sleeping == 0`).

## Deliberately NOT changed

* **`sleeping == 25`** (see 6) and the port's flat-duration family: a
  port-wide value, documented here, not to be "fixed" in one suite.
* **`w.items == {}`** after a zap: the port deletes the spent wand, C leaves
  it at `spe == 0` (dozap 2691-2693, mkobj.c 1123-1124).  The assertion is the
  port's model; the module docstring and the two tests around it now say so.
  Nothing was changed to make the port imitate C here.
* **the off-map goblin fixture** in `test_no_target_still_consumes_charge`
  (`m_at` never sees such a square in C) and the port's "the wand must be
  named in the refusal" wording: port fixtures/rendering, both labelled.
* the charge *consumption* half of that test **is** C's: `zappable` decrements
  before `getdir`, so cancelling a direction is not free either.
* `use_wand`'s signature, the `WandType` enum, `Monster.sleeping`, and the
  whole "one straight beam" model: port shapes with no C counterpart, labelled
  in the module docstring rather than searched for in C.
* No test was run (static analysis only; `core/zap.py` is not in the
  snapshot).  `flake8` on the file is clean.
