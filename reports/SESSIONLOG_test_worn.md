# SESSIONLOG -- tests/test_worn.py

**Verdict:** verified.  Every AC number, every slot bit, every ordering
claim and every `TAKEOFF_ORDER` entry checks out against
`../NetHack`.  What did *not* check out were a handful of **comment
citations** (three of them asserting a C rule that C does not have) and
**one assertion** that C's `canwearobj` cannot produce.

Ground truth read in full or in the cited ranges:

* `src/do_wear.c` -- `off_msg` 67-72, `on_msg` 75-99, `takeoff_order[]`
  17-21, `Cloak_off` 383-..., `Armor_off` 909-930, `cursed` 1891-1917,
  `armoroff` 1919-2008, `already_wearing`/`already_wearing2` 2010-2020,
  `canwearobj` 2029-2206, `accessory_or_armor_on` 2208-2428, `dowear`
  2430-2450, `doputon` 2452-2469, `find_ac` 2471-2525, `select_off`
  2694-2821, `do_takeoff` 2823-2896, `take_off` 2899-2987,
  `better_not_take_that_off` 2989-3010, `doddoremarm` 3020-3057,
  `menu_remarm` 3089-3138, `inaccessible_equipment` 3338-3400,
  `equip_ok` 3402-3442.
* `src/worn.c` -- `setworn` 73-145, `setnotworn` 149-184, `allunworn`
  186-201, `find_mac` 716-736, `m_dowear` 756-1003, `which_armor`
  1005-1036, `break_armor` 1180-1310.
* `src/invent.c` -- `wearing_armor` 2148-2153, `is_worn` 2155-2161,
  `silly_thing` 2093-2131, `ggetobj` 2198-....
* `src/objnam.c` -- `the_unique_obj` 1104-1117, `doname_base` 1222-1380,
  `suit_simple_name` 5504-5523, `cloak_simple_name` 5525-5543,
  `helm_simple_name` 5545-5562, `gloves_simple_name` 5564-....
* `src/pline.c` -- `You_cant` 402-411 ("You can't ").
* `src/wield.c` -- `setuwep` 99-135, `empty_handed` 157-166,
  `untwoweapon` 910-919, `can_no_longer_twoweap` 80-82.
* `include/hack.h` `ARM_BONUS` 1543-1545 / `AC_VALUE` 1555;
  `include/you.h` `AC_MAX` 99 (472); `include/prop.h` the `W_*` bits
  101-122 and the `WORN_*` aliases 152-160; `include/obj.h`
  `is_suit`..`is_shield` 280-298; `include/objclass.h`
  `enum obj_armor_types` 37-45; `include/objects.h` `ARMOR` 422-427 +
  the rows 444-701; `include/monsters.h` the goblin row 727-733.

## What was wrong, and what changed

1. **`test_can_wear_table`: the suit-over-cloak answer (an ASSERTION,
   not just a comment).**  The world wears a leather cloak *and* a
   chain mail, and the test asserted a new suit gives "You are already
   wearing some armor."  C's `canwearobj` tests `uarmc` **before**
   `uarm` for a suit (do_wear.c 2178-2188), so with a cloak on, the
   answer is the cloak line and the `already_wearing("some armor")` arm
   is *unreachable*.  The assertion now says
   `"You cannot wear armor over a leather cloak."` and a second, small
   world (`suit only`) was added that pins the "some armor" arm
   (2183-2185).  **If the port answers "some armor" here, its two
   branches are in the wrong order -- that is now a failing test on
   purpose, not a mis-described one.**

2. **`test_doddoremarm_takes_off_four_in_one_turn`: "one turn for the
   whole loop" is not a C rule.**  `doddoremarm` itself returns
   ECMD_OK and says so in a comment ("the time ... is already
   completely accounted for in `take_off()`", 3052-3056); the time is
   the `take_off` *occupation*, which unwears one item per pass
   (2906-2921) and adds `objects[otyp].oc_delay` (2975-2976: chain
   mail 5, low boots 2, helmet 1, leather cloak 0) plus the
   cloak-swap kludge for a suit (2941-2942), ending with "You finish
   disrobing." (2927).  Four pieces are many turns.  Docstring and the
   inline comment now label the one-turn model PORT MODEL; the turn
   assertion itself was left alone (there is no occupation machinery to
   assert).  One *new* assertion was added that C does pin: the four
   `off_msg` lines must appear in `takeoff_order` (cloak, helmet,
   armor, boots).

3. **`test_count_worn_stuff...`: C's counter never counts weapons.**
   `count_worn_stuff(&which, accessorizing)` is a void function filling
   two statics -- `Narmorpieces` (helmet, shield, gloves, boots and ONE
   of cloak/suit/shirt) and `Naccessories` (2 rings, amulet, blindfold);
   `uwep`/`uswapwep`/`uquiver` are not in it (1732-1766).  The port's
   single "occupied slots" total *including* the wielded sword is a
   PORT MODEL (same name, different contract); assertion kept, labelled.

4. **`test_doddoremarm_the_weapon_slots...`: "C reports nothing there"
   was invented.**  A cursed primary is refused by `select_off`'s basic
   curse check, which calls `cursed(otmp)` -- and for a weapon that is
   `welded()` (1891-1900) -- printing "You can't.  It is cursed."
   (1912).  `do_takeoff`'s `if (!cursed(uwep))` (2832) is only a second
   guard.  Comment fixed; the assertions (no unwield, no "bare handed"
   line, boots still come off) were already right.

5. **`test_inaccessible_equipment_is_always_false`: the stated reason
   was wrong.**  C's `inaccessible_equipment` is the COVERING check
   (suit under a cloak, shirt under suit/cloak, ring under gloves) used
   by dip / grease / `takeoff_ok` (do_wear.c 3338-3400, `BLOCKSACCESS`
   at 3352, message "You need to take off X to Y Z."); swallowing has
   nothing to do with it.  Relabelled PORT STUB with the real C
   contract.

6. **`test_doddoremarm_a_cursed_item...`: the layering line is the
   wrong line for the 'A' path.**  `take_off`/`do_takeoff` never call
   `armor_or_accessory_off`, so the "without taking off your X first"
   wording (1777-1798) belongs to the **'T' command only**.  On 'A' the
   suit-under-a-cursed-cloak refusal comes from `select_off`'s
   suit/shirt block: `You("cannot %s to take off %s.", "remove your
   cloak", the(xname(otmp)))` -> "You cannot remove your cloak to take
   off the chain mail." (2758-2777).  The *outcome* the test pins
   (suit stays, boots come off, a refusal is reported) is right; the
   comment now names C's line and marks the asserted wording as the
   port's rendering.

7. **`test_doddoremarm_ends_twoweap_combat`: the second line is a
   single-call artifact.**  C's `was_twoweap` is a local of
   `do_takeoff` (2827) and one item is handled per occupation pass, so
   by the `W_SWAPWEP` pass `u.twoweap` is already FALSE and C says
   "You no longer have a second weapon readied." (2841-2843).  Both of
   C's lines do exist ("are no longer wielding either weapon." 2835,
   "are no longer wielding two weapons at once" 2842); the port just
   reaches both because it snapshots `was_twoweap` once for the whole
   loop.  Labelled PORT MODEL.

8. **`test_worn_scan_reuses_for_monsters` / `which_armor(W_RING)`**:
   labelled PORT MODEL -- C's `which_armor` answers only the 7 armor
   slots on the hero branch and `impossible()`s otherwise (worn.c
   1008-1027), and a monster's AC is `find_mac()`; `uac` is the hero's.

9. **`test_uac_full_set_and_clamp`**: noted that C's base is
   `mons[u.umonnum].ac` (2475), that `u.ublessed` is only subtracted
   under `HProtection & INTRINSIC` (2500-2501) and `u.uspellprot`
   always (2502).  The clamp cases only exist because the port reads the
   flat `ac`.

10. **`test_takeoff_order...`**: the old rationale ("so the layering
    refusals never fire in the loop") is not why C orders the array --
    the layering refusals are never in the 'A' path at all (see 6).
    The tuple itself is C's array minus `WORN_BLINDF` (= `W_TOOL`,
    prop.h 159), verified entry by entry, and that is now what the
    docstring says.

11. Smaller citation/naming notes added, assertions untouched:
    `ARM_BONUS`'s `greatest_erosion` is `max(oeroded, oeroded2)`;
    `arm_bonus(short sword) == 0` because a weapon row's `a_ac` union
    slot is its hit bonus (0); a worn HELMET is reported by C as "helm"
    (`helm_simple_name`), a cloak as "cloak" and a suit as "mail" /
    "armor"; `already_wearing(c_that_)` ends with '!' (2010-2014) where
    the port uses '.'; `cursed()` writes a DOUBLE space
    ("You can't.  It is cursed."); C's ring hand is a *prompt*
    ("Which ring-finger, Right or Left?", 2264-2288) so left-first is
    the port's answer to it; `wearing_armor` = the 7 armor slots
    (invent.c 2148-2153) while `is_worn` also counts
    `W_SADDLE|W_WEAPONS` (2155-2161).

## Deliberately NOT changed

* Every `"You cannot ..."` assertion: `You_cant` is "You can't " in C
  (pline.c 403-411).  Same rendering as `test_drop.py`, `test_throw.py`,
  `test_hunger.py`, `test_wield.py`; a port-wide rendering, not a bug in
  this suite.
* Every `"the <item name>"` noun (C: `an(xname())` / `doname()` /
  `*_simple_name`).  Same class as `test_erosion.py`'s
  "Your leather cloak crumbles ...".
* `test_dowear_suit` / `test_dotakeoff_suit`'s one-line messages (C's
  `oc_delay` occupation says "You finish your dressing maneuver." /
  "You finish taking off your mail.").  Labelled, not "fixed".
* The `(+1)` spelling in `test_dowear_rings_fill_left_then_right` --
  it comes from the fixture's own `name=` argument (C prefixes "+1 ").
* `is_worn`, `wearing_armor`, `setworn`/`setnotworn` semantics: all
  spot-on (`setworn` clears the *displaced* item's bit, 84-134;
  `setnotworn` clears every slot bit an obj holds, 160-176).

`black` and `flake8` (E501 ignored) are clean on the file.
