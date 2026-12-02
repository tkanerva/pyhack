# Session log -- `tests/test_rings.py`

Static verification against the C ground truth (`../NetHack`).  Nothing was
executed (`core/` is off limits this session), so every claim below comes
from the C tree; the assertions were left as they are wherever they pin a
*port* rendering, and the docstrings were rewritten to say what C actually
does (including the places where the port parts company).

The file has no `pytest.importorskip`, so it imports `core.rings`,
`core.rules`, `core.props`, `core.worn`, `core.uhitm` and `core.weapon`
unconditionally -- i.e. it is a live suite.

## Ground truth read

| Subject | C site |
| --- | --- |
| the per-ring "on" switch | `src/do_wear.c` `Ring_on` 1241-1344 |
| the per-ring "off" switch (+ `Ring_off` / `Ring_gone`) | `Ring_off_or_gone` 1346-1446, `Ring_off` 1448-1452, `Ring_gone` 1454-1458 |
| the discovery rule | `learnring` 1192-1220 |
| the ability rings' ABON half | `adjust_attrib` 1222-1239 |
| stealth's own discovery hook | `toggle_stealth` 105-140 (learnring at 119) |
| the two ring messages | `off_msg` 67-72, `on_msg` 74-99 |
| wear / takeoff callers (the ORDER) | `accessory_or_armor_on` 2208-2428, `armor_or_accessory_off` 1770-1829 |
| "is this a ring?" | `obj->oclass == RING_CLASS || obj->otyp == MEAT_RING` (2219, 2408) |
| AC from a protection ring | `find_ac` 2472-2525 (rings at 2492-2495) |
| the ring rows + the `RING()` macro (oprop / oc_charged) | `include/objects.h` 736-740, 741-827; `MEAT_RING` row 1064 |
| `BITS()` argument order -> `oc_charged` / `oc_uses_known` | `include/objects.h` 42-43, `include/objclass.h` 47-63 |
| `makeknown` = `discover_object(x, TRUE, TRUE, TRUE)` | `include/hack.h` 1547 |
| `discover_object` gate, `observe_object` | `src/o_init.c` 440-451, 453-494 |
| a fresh RING_CLASS object is dknown 0 | `clear_dknown`, `src/mkobj.c` 828-848 |
| naming a ring, the "+N" prefix, the hand suffix | `src/objnam.c` 904-913, 1494-1505, (and `observe_object` from xname at 627-628) |
| ring spe generation (negatives are real) | `src/mkobj.c` 1128-1149 |
| regen / teleport / polymorph per turn | `src/allmain.c` 291-296, 309-321, 326-339, 628-686 |
| ring hunger | `gethungry`, `src/eat.c` 3166-3240 (Hunger 3205, Regeneration 3199-3201) |
| ability wording `plusattr[]` / `minusattr[]` + `You_feel` | `src/attrib.c` 10-15, 194-195 |
| to-hit target / roll, `abon`, `weapon_hit_bonus`, `hitval`, `find_mac` | `src/uhitm.c` 364-427, 771-781; `src/weapon.c` 949-989, 1544-1636, 148-187; `src/worn.c` 716-736 |

## The rules that mattered

1. **There is no `rings.c` in this tree, but there ARE ring functions.**
   `Ring_on`, `Ring_off`, `Ring_gone`, `Ring_off_or_gone`, `learnring`,
   `adjust_attrib` and `toggle_stealth` all live in `do_wear.c`.  The
   previous HANDOFF said "there is no `ring_on`/`ring_off` at all" --
   that was a lower-case grep; the switch is a real function with
   capitalised names, called by `accessory_or_armor_on` /
   `armor_or_accessory_off`.  The port's `ring_on`/`ring_off` are the
   *bodies* of `Ring_on`/`Ring_off`, which is the right mapping.
2. **The order of the wear path is load-bearing.**
   `setworn(obj, mask)` -> `Ring_on(obj)` -> `on_msg(obj)` (2408-2415):
   the effect (and any effect message) comes BEFORE the inventory line,
   which is `prinv()` and therefore carries the invlet.  The port emits
   the inventory line first; that reversal is now documented rather than
   implied.
3. **The takeoff order is the opposite on purpose.**  `off_msg(obj)`
   then `Ring_off(obj)` (1809-1817), with a C comment explaining why:
   "you were wearing a moonstone ring (on right hand)" is wanted, and
   the hand is only named while the worn mask is still set.  The port's
   message text matches that shape (C carries no article).
4. **`learnring` is two halves and the second re-reads the first.**  The
   `if (observed)` half discovers the type (`observe_object` when it is
   already known, `makeknown` when the ring is `dknown`); the
   unconditional second half reveals the enchantment of an
   `oc_charged` row once `dknown && oc_name_known`.  So a single call
   covers "discover AND reveal" -- exactly what
   `test_ring_on_is_a_pure_producer` and `test_dowear_applies_discovery`
   assert through one `DiscoveryEvent`.  The docstring now makes that
   the point of the test.
5. **`mark_known = True` on an `observed=False` ring is the port's
   event shape, not C's.**  C's `observe_object` calls
   `discover_object(..., FALSE, TRUE, FALSE)`; and with `observed` false
   C marks nothing at all (the `#if 0` arm).  Both cases are no-ops in
   practice (the type is already known in one, and the ring is "seen"
   in the port's model in the other), so the assertions stay -- but the
   docstrings now say which flags are C's and which are the port's.
6. **`oc_charged` is the row's `spec`**, via the `RING()` macro's `BITS`
   chrg slot, so exactly six rings have an enchantment: adornment, gain
   strength, gain constitution, increase accuracy, increase damage,
   protection.  Of those, only four ever reach `learnring` -- the two
   increase rings just add `spe` to `u.uhitinc` / `u.udaminc`
   (1325-1330) and are never identified.  The "charged only" test now
   says so.
7. **`adjust_attrib` prints nothing.**  The "You feel strong!" family is
   `adjattrib`'s (attrib.c 194-195 + plusattr/minusattr 10-15), a
   function the ring path never calls.  The port's ring messages use
   that wording, so `test_attribute_messages` was re-documented as a
   port rendering with the correct C citation (and "very " for
   |spe| > 1 matches `incr > 1 || incr < -1`).
8. **A ring of regeneration is +1 guaranteed, not +1 exactly.**  C's
   `regen_hp` computes `heal = (ulevel + ACURR(A_CON)) > rn2(100)` and
   then adds a flat 1 when `Regeneration`; so 1 or 2 hp per turn and
   always a draw while hurt -- and the same `rn2(100)` is drawn with no
   ring at all for an unencumbered hero.  `test_regen_tick` pins the
   port's deterministic +1/no-draw model, now labelled as such.
9. **The teleport ring draws `rn2(85)` and its message is not
   "teleport".**  `Teleportation && !rn2(85)` (allmain.c 309) with
   `teleds`' "You materialize in a different location!"
   (teleport.c 545-547).  Note the port's presets are 1-based
   (`randint`), so 1 hits and 85 misses -- with `rn2` it would be the
   other way round.
10. **A seen-but-unidentified ring is NOT the bare "ring".**  C has four
    arms (objnam.c 904-913) and the last one is `"%s ring"` with the
    stone description, so a ring in your pack reads "wooden ring" /
    "iron ring".  A fresh RING_CLASS object is `dknown = 0`
    (`clear_dknown`) and `xname` itself calls `observe_object` when the
    hero is not blind, so the bare "ring" arm is only reachable while
    blind.  The port answers "ring" for both unidentified cases; the old
    docstring claimed C does too, which was wrong -- fixed.
11. **The enchantment is a prefix in C.**  `Sprintf(eos(prefix), "%+d ",
    obj->spe)` for a `known && oc_charged` ring (objnam.c 1502-1504), so
    C prints "+1 ring of protection" (and "+0" for a known +0); the
    port's trailing " (+1)" is the convention `test_invent.py`
    documents at 596-600, so it is not this file's to change alone.
12. **C's ring test is class-based, plus the meat ring.**  There is no
    `FIRST_RING` / `LAST_RING` marker anywhere in objects.h, so the
    port's `RING_FIRST` / `RING_LAST` are derived constants; and
    `is_ring` on the port's coarse `Item` (no fine row) answers "no"
    where C would answer "yes" for anything in `RING_CLASS`.  The meat
    ring is the one C exception and it is a FOOD_CLASS row.
13. **Protection rings stack their spe but not their MC.**  `find_ac`
    subtracts `uleft->spe` and `uright->spe` separately, while the row's
    `PROTECTION` intrinsic is a flat +1 MC that objects.h 758-761 says
    must not stack.  A +0 ring is skipped entirely (1338-1341).
14. **The to-hit numbers the file leans on are C's, the framing is the
    port's.**  `find_roll_to_hit` = `1 + abon + find_mac + u.uhitinc +
    luck/3 + u.ulevel + hitval + weapon_hit_bonus`, hit when `rnd(20) <
    tmp`; `abon`'s STR breakpoint is 17 with a +1 kludge below ulevel 3,
    `weapon_hit_bonus` is +2 at P_SKILLED, `hitval` is 0 for a plain
    short sword.  For the suite's goblin (AC 10) that is tmp 15, i.e. a
    14 still hits in C, while both this file and `test_uhitm.py`
    describe a threshold of 13 -- see the open question below.

## Changes made to the file

* Module docstring: added a "C ground truth" block (the do_wear.c
  function list with line spans, `learnring`'s two halves, the silent
  `adjust_attrib`, the `RING()` macro / `MEAT_RING`) and a "port
  renderings this file pins" block (message order, ability feedback,
  prefix vs trailing enchantment, unidentified-ring name, the
  determinism house rule).  No assertions were touched.
* `test_ring_on_is_a_pure_producer` -- docstring: why `reveal_spe` and
  `mark_known` come out of ONE `learnring` call, plus C's unwield of a
  wielded ring.
* `test_wearing_marks_seen` -- docstring: Ring_on's bare-`break` case
  list, and that "seen" is `dknown` + `oc_encountered` (with
  `clear_dknown` / `observe_object` cited).
* `test_learnring_branches` -- docstring: the two halves, and exactly
  which emitted flags are C's (`observe_object` passes
  `mark_as_known = FALSE`) and which are the port's convention.
* `test_enchantment_revealed_only_for_charged_known` -- new docstring:
  `oc_charged` = the row's `spec`, the six charged rows, the two that
  never reach `learnring`, and "might be +0".
* `test_apply_discovery_is_idempotent` -- new docstring quoting
  `discover_object`'s three-way gate.
* `test_apply_discovery_looks_item_up_by_id` -- docstring: `makeknown`
  is the type-level macro; `observe_object` is the only object-level
  half (and skips generic objects / hallucination).
* `test_current_ability_is_computed` -- new docstring: ABON is
  per-attribute so two rings add; C's caps and `extremeattr` are not
  modelled.
* `test_attribute_messages` -- docstring rewritten (the wording is
  `adjattrib`'s, the ring path is silent); added that a negative-spe
  charged ring is a real generated object (mkobj.c 1128-1142).
* `test_str_ring_feeds_to_hit` -- docstring replaced the "threshold =
  20 - 10 + 3" story with C's `find_roll_to_hit` formula, the STR 17
  breakpoint and the ulevel-1 abon kludge.
* `test_protection_ring_moves_ac` / `test_two_protection_rings_stack` --
  gained docstrings (`find_ac` 2492-2495, the non-stacking MC).
* `test_regen_tick` -- docstring: C's guaranteed +1 plus the chance
  point and its draw; the port's +1/no-draw is the house rule.  Also
  fixed the "at full hp" line number.
* `test_teleport_tick` -- docstring: the 1-in-85 roll, the 1-based port
  preset, and C's actual message text.
* `test_tick_rings_draws_only_when_needed` -- new docstring naming the
  two C draws the port splits.
* `test_hunger_and_polymorph_are_stubs` -- docstring: where C really
  implements them (`gethungry`, `moveloop`'s Polymorph roll) and that a
  regeneration ring is billed for food too.
* `test_passive_ring_conveys_its_prop` -- docstring: `setworn`'s
  extrinsic OR + the RING macro's `power` slot.
* `test_feelit_rings_discover_on_wear` -- docstring: the four different
  C guards, including the surprising one -- a VISIBLE hero wearing a
  ring of see invisible discovers nothing (`if (Invis && ...)`).
* `test_ring_range` -- docstring: C's class-based test, the missing
  `MARKER`s, the meat-ring exception, and that the three negative cases
  are port-internal states.
* `test_ring_name_unknown` / `test_ring_name_type_known` -- gained
  docstrings quoting the `!dknown` and `oc_name_known` arms.
* `test_ring_name_reveals_enchantment` -- docstring: the `%+d` prefix
  (C says "+1 ring of protection"), the "+0" case, and the pointer to
  `test_invent.py`'s documented trailing-"(+1)" convention.
* `test_ring_name_reads_the_table` -- **docstring corrected**: the old
  text ("the description is never leaked as a name -- C's bare 'ring'")
  was the opposite of C, which uses the description ("wooden ring") for
  every seen-but-unidentified ring.
* `test_type_on_off_dispatch_rings` -- new docstring: C's per-class
  `afternmv` dispatch, and that rings have oc_delay 0.
* `test_dowear_applies_discovery` -- new docstring: the real C message
  order and that adjust_attrib is silent.
* `test_dowear_dotakeoff_round_trip` -- docstring: `off_msg` before
  `Ring_off`, with C's own example of the wanted wording.
* `test_an_unworn_ring_costs_no_draws` -- docstring: the C half
  (find_ac reads only the two ring slots) vs the port's draw rule.

## Not fixed here (outside this file, flagged for a later pass)

* **The to-hit threshold in `tests/test_uhitm.py` (not yet verified) and
  here.**  C's `find_roll_to_hit` for the suite's setup is 15 with a
  skilled short sword (`1 + abon 1 + find_mac 10 + ulevel 1 +
  weapon_hit_bonus 2`), so rolls up to 14 hit; both files describe a
  "20 - AC + bonuses" threshold of 13 (14 with the ring).  Either the
  port omits `1 + u.ulevel` or the two suites' arithmetic is off by one.
  Settle it in `test_uhitm.py`, whose own comments state the bare-handed
  case as `20 - 10 = 10`.
* `HANDOFF.md`'s old "there is no `ring_on`/`ring_off` function at all"
  line and its `learnring` line span were wrong; corrected there.
* `tests/test_worn.py:520-533` builds items whose `name` is
  `"ring of protection (+1)"` and asserts `"ring of protection (+1)
  (on left hand)"` -- same port rendering; it should get the same
  "C prints '+1 ring of protection'" note when its turn comes.
