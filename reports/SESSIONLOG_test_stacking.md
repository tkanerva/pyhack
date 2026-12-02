# Session log: `tests/test_stacking.py` (verified, whole file)

Ground truth read: `src/invent.c` 771-810 (`merge_choice`), 812-948
(`merged`), 694-732 (`assigninvlet`), 1060-1148 (`addinv_core0` /
`addinv`), 1662-1668 (`splittable`), 4415-4427 (`stackobj`),
4429-4551 (`mergable`); `src/mkobj.c` 450-503 (`splitobj`), 508-551
(`next_ident` / `nextoid`), 553-622 (`unsplitobj`), 625-629
(`clear_splitobjs`), 1902-1948 (`weight`), 2690-2710
(`add_to_container`); `src/objnam.c` 1193-1211 (`erosion_matters`);
`src/do_name.c` 371-426 (`oname`); `src/wield.c` 61-69
(`erodeable_wep`, `will_weld`), 1055-1063 (`welded`);
`src/timeout.c` 1712-1797 (`begin_burn`); `include/mondata.h` 170
(`is_reviver`); `include/obj.h` 382-383 (`Is_candle`);
`include/objects.h` 77-107 (row 0 + the `GENERIC` fillers), 114-124
(`WEAPON`, `PROJECTILE`), 141-143 (arrow), 200-202 (dagger), 884-913
(`CONTAINER`), 924-926 (candles), 1033-1037 (`FOOD`), 1121-1126
(`POTION`), 1508-1513 (`COIN`), 1521-1525 (`ROCK`), 1600-1601
(loadstone).

`tests/test_stacking.py` is export-only in this snapshot (`core/` holds
nothing but `types.py`), so every claim about *port* behaviour below was
left alone unless the C rule behind it was wrong; port models are now
labelled as port models instead of being attributed to C.

## The one C-false test (fixed)

`test_mergable_refuses_a_different_name` claimed "a named object does not
join an otherwise identical unnamed one".  C's name test (invent.c
4519-4527) is:

```c
if ((objnamelth != otmpnamelth
     && ((objnamelth && otmpnamelth) || obj->otyp == CORPSE))
    || (objnamelth && otmpnamelth && has_oname(obj) && has_oname(otmp)
        && strncmp(ONAME(obj), ONAME(otmp), objnamelth)))
    return FALSE;
```

so **one named + one unnamed of a non-CORPSE type MERGES** -- and
`merged()` then hands the name to the survivor (`if (!has_oname(otmp) &&
has_oname(obj)) otmp = *potmp = oname(otmp, ONAME(obj),
ONAME_SKIP_INVUPD)`, 843-844).  Only a CORPSE refuses on the length
mismatch alone.  The old assertion was therefore the *opposite* of C for
the very pair it built.

Renamed to `test_mergable_refuses_two_differently_named_objects`, with a
docstring that spells out the three cases, and the assertions now pin the
one C rule the port can express: two identical names merge, two different
names do not.  (`Item.name` doubles as the type name, so C's asymmetric
case has no second field to run on here.)

## Other corrections / additions (all docstring-level)

* **the candle "magic 25" has no burn-rate justification.**  invent.c
  4500-4503 is `Is_candle(obj) && obj->age / 25 != otmp->age / 25`, and
  the C comment points at `begin_burn()`, but this tree's candle arm
  buckets at **75 and 15** (timeout.c 1749-1760) -- the 25 is a stacking
  heuristic.  The old docstring ("two candles burn at the same rate, so
  their ages must round to the same window") invented the mechanism.
* **`splitobj` copies the parent's invlet onto the child** (`*otmp = *obj`,
  mkobj.c 467).  The `""` the port asserts is the value after
  `assigninvlet()`, which zeroes a colliding letter and allocates a fresh
  one (invent.c 708-717) -- documented instead of "splitobj clears it".
* **`splitobj` also zeroes `timed` and `lamplit`** (470-471) and then
  re-attaches the split timers with `obj_split_timers` (498-499); the old
  docstring listed only id / quantity / weight / worn slot.
* **`welded()` is narrower than "cursed and wielded"**: `obj == uwep &&
  cursed && (erodeable weapon, weptool, heavy iron ball, iron chain or
  tin opener)` (wield.c 63-69, 1055-1063) and it sets `bknown`.  The
  port's "cursed + W_WEP" is now labelled a stand-in, with the class half
  named as the missing piece.
* **`add_to_container` PREPENDS** (`obj->nobj = container->cobj;
  container->cobj = obj`, mkobj.c 2705-2708) and panics unless the object
  is `OBJ_FREE` (2695-2696); the port appends, which is now said out loud.
  "The container's weight follows" is port bookkeeping -- C recomputes
  `weight(container)` from the contents on every call (mkobj.c 1926-1948)
  and only a merged stack is re-stamped (invent.c 842).
* **`merge_choice` has two shop guards above its loop** (invent.c
  788-801) that reject a billable floor item in a tended shop; C also
  *temporarily clears* `obj->no_charge` there, which is why the "rule
  table is a pure read" test now names merge_choice as the exception.
* **C's checks that `Item` has no field for** are now listed once in the
  module docstring: `nomerge`, `how_lost`, `lamplit`, `bknown`/`rknown`
  (Blind-or-Hallucinating arms), `orotten`, the oextra extras (`oname`
  proper, `omailcmd`, `omonst`, `omid`), the `o_id % 2` parity of a
  stamped mail scroll (4534-4541) and `same_price` (4510) -- plus the two
  C-only shapes `globby` (4462-4463 short circuits TRUE before every rule
  below it) and the pudding exception in `merged` (841-842).
* minor, all verified true against the tables: the CONTAINER macro's
  `mrg` is 0 (objects.h 884-887) and row 0's is 0 (77-80); the FOOD
  macro's is 1, so corpse / egg / tin are all stackable and it really is
  the corpsenm test that keeps them apart (1033-1037); `is_reviver` is
  `is_rider || mlet == S_TROLL` (mondata.h 170), riders included; a
  dagger is `WEAPON(1,1,...,10,...)` and an arrow `PROJECTILE(1,55,1,...)`
  so the weight assertions (40 for 4 daggers, 7/3 for 10 arrows) are the
  tables', not the port's invention; `nextoid()` may *skip* ids to keep
  the shop price adjustment (`oid_price_adjustment`), so "splitobj must
  allocate" is true but "+1" would not be.

## Reusable facts

See the new `## test_stacking.py` section in `KEY_DISCOVERIES.md`.
