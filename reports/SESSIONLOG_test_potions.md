# Session log: `tests/test_potions.py` (verified)

Verified against `src/potion.c` (`itimeout` 56-64, `itimeout_incr`
66-71, `ghost_from_bottle` 480-500, `drink_ok` 503-521, `dodrink`
525-615, `dopotion` 617-641, `peffect_sleeping` 900-911,
`peffect_sickness` 963-1011, `peffect_confusion` 1013-1027,
`peffect_healing` 1118-1125, `peffect_extra_healing` 1127-1141,
`peffects` 1332-1425 with the dispatch at 1376-1401, `healup`
1427-1458), `src/mkobj.c` 1871-1875 (`bcsign`), `src/invent.c`
1319-1333 (`useup`/`useupall`), 1913 ("don't have anything ... to"),
2058-2073 (getobj's retry lines + `silly_thing` call), 2094-2131
(`silly_thing`), `src/decl.c` 43 (`silly_thing_to`),
`include/objects.h` 1125-1177 (the 26 potion rows), and for the two
other sleep sites this port has: `src/trap.c` 1565-1591
(`trapeffect_slp_gas_trap`: `fall_asleep(-rnd(25))`) and
`src/zap.c` 2865-2880 / 480-489 (WAN_SLEEP vs. the hero: `rnd(50)`;
vs. a monster: `d(1 + otmp->spe, 12)`).

## Verdict

The **healing** assertions were wrong about the game rule and are
fixed; the rest needed documentation only (plus one added C assertion,
the potion's deletion).

## Corrections made (assertions that were wrong)

`healup()` (potion.c 1427-1458) does **not** cap healing at
`u.uhpmax`.  It does

```c
u.uhp += nhp;
if (u.uhp > u.uhpmax) {
    u.uhp = (u.uhpmax += nxtra);
    if (u.uhpmax > u.uhppeak) u.uhppeak = u.uhpmax;
}
```

and `peffect_healing` (1118-1125) calls it as
`healup(8 + d(4 + 2*bcsign(otmp), 4), !otmp->cursed ? 1 : 0,
!!otmp->blessed, !otmp->cursed)` -- so an **uncursed or blessed** potion
that overflows raises the hero's *maximum* HP by 1 (that is the
"quaff a healing potion at full health to gain a max HP" mechanic), and
only a cursed one (`nxtra` 0) leaves the max alone.

| test | old assertion | C (and now) |
| --- | --- | --- |
| `test_healing_potion` (20/25) | `hp == 25` | 20 + 12..24 > 25 -> `hp = max_hp += 1` = **26/26** |
| `test_healing_caps_at_max` (24/25) | `hp == 25` | **26/26** -- same case as above one point higher, so the test was replaced |
| `test_healing_respects_max_hp` (24/26) | `hp == 26` "capped, not 24+12" | **27/27**, renamed `test_healing_overflow_raises_max_hp_by_one` |

The three tests are now:

1. `test_healing_potion` -- 20/25, the overflow arm, 26/26, and the
   potion is *deleted* (new assertion `"pot_0" not in w.items`: C's
   `useup` -> `useupall` -> `freeinv` + `obfree`,
   invent.c 1319-1333).  The old test only checked the now-empty pack,
   which a port that dropped the empty bottle on the floor would also
   satisfy.
2. `test_healing_overflow_raises_max_hp_by_one` -- 24/26 -> 27/27.
3. `test_healing_below_max_hp_leaves_the_maximum_alone` (new, honest
   replacement for `test_healing_caps_at_max`) -- 5/40: heal 12..24
   never reaches 40, so `hp` lands in 17..29 and `max_hp` stays 40.
   This is the case that actually pins the dice formula (8 + 4d4).

## Documentation added (assertions kept)

* `test_confusion_potion` -- the pinned 20 is C's
  `make_confused(itimeout_incr(HConfusion, rn1(7, 16 - 8*bcsign)), FALSE)`
  (potion.c 1024-1026) = 16 + rn2(7) = 16..22 turns uncursed (8..14
  blessed, 24..30 cursed); 20 is 16 + rn2(7) == 4.  `itimeout_incr`
  *adds* to a running timeout, so the field stacks.
* `test_sleeping_sickness` -- `PotionType.SLEEPING_SICKNESS` has **no
  single C row**.  C's sleeping potion is
  `fall_asleep(-rn1(10, 25 - 12*bcsign(otmp)), TRUE)` (900-911)
  = 25..34 turns uncursed; C's sickness potion (963-1011) does not put
  anyone to sleep ("Yecch!  This stuff tastes like poison." + `rnd(10)`
  damage + an `adjattrib` loss).  The pinned 15 is therefore a port
  duration, *below* C's 25-turn minimum; the port's other two sleep
  sites (sleeping-gas trap, wand of sleep) both use 25.  Left pinned as
  the port's value, with the C rule written down next to it.
* `test_unknown_item_is_rejected` -- "You don't have such a potion." is
  a **port rendering**; C's getobj says "You don't have that object."
  (invent.c 2059) for a letter the pack lacks and `silly_thing`'s
  "That is a silly thing to drink." (2130, decl.c 43) for a carried
  non-potion (`drink_ok` allows `POTION_CLASS` only, 517-520).  The same
  port line is documented in `tests/test_console.py`'s quaff-keymap
  docstring, so it is port-wide wording, not this file's to change.
  Added `hp == 25` / empty pack to prove the refusal is a no-op.

## Reusable facts (also in KEY_DISCOVERIES.md)

* The quaff path is `dodrink` -> `getobj("drink", drink_ok)` ->
  `dopotion` -> `peffects` -> `useup`.  `peffects` is the *only* POT_*
  dispatcher (1376-1401); the second switch over potion types further
  down the file belongs to the other paths (`potionhit`, `boh_loss`,
  the `cursed` arms), not to quaff.
* `drink_ok` is `oclass == POTION_CLASS` -> `GETOBJ_SUGGEST`, everything
  else `GETOBJ_EXCLUDE` -- "silly thing to drink" comes from getobj's
  callback check, not from `peffects`.
* `bcsign(otmp) = !!blessed - !!cursed` (mkobj.c 1871-1875) is the knob
  every BUC-varying potion formula in potion.c reads.
* `healup`'s `nxtra` argument is the **permanent max-HP gain** on
  overflow; `peffect_extra_healing` passes 5 (blessed) / 2 (uncursed) /
  0 (cursed) and `peffect_full_healing` 4 + 4*bcsign, so the "extra"
  and "full" potions grow the maximum much faster.  A port that caps
  healing at `max_hp` silently deletes this whole mechanic.
* `useup` on a `quan == 1` object is `useupall` =
  `setnotworn` + `freeinv` + `obfree`: the bottle is *gone*, never
  placed on the floor.
* C's potion list (objects.h 1125-1177) has 26 rows and includes
  separate "sleeping" and "sickness"; there is **no** potion of
  cancellation and none of "increase AC", so the port's
  `PotionType.CANCELLATION` / `INCREASE_AC` are port-only members too.
* Sleep durations live in three unrelated places in C: potion
  `rn1(10, 25 - 12*bcsign)` (potion.c 909), sleeping-gas trap
  `rnd(25)` (trap.c 1578), wand/spell of sleep vs. the hero `rnd(50)`
  (zap.c 2878) and vs. a monster `d(1 + spe, 12)` (zap.c 485).  A port
  constant of 25 (the trap and the wand tests) is a simplification.
