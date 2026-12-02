# Session log: `tests/test_wield.py` (verified, whole file)

Ground truth read: `src/wield.c` 62-78 (`erodeable_wep`, `will_weld`,
`TWOWEAPOK`, the two twoweap message strings), 99-135 (`setuwep`,
early return 104-105), 136-155 (`cant_wield_corpse`), 157-166
(`empty_handed`), 168-278 (`ready_weapon`), 280-296
(`setuqwep`/`setuswapwep`), 296-332 (`ready_ok`), 334-347 (`wield_ok`),
350-356 (`finish_splitting`), 358-462 (`dowield`), 464-506
(`doswapweapon`), 515-684 (`doquiver_core`), 686-763 (`wield_tool`),
765-809 (`can_twoweapon`), 811-836 (`drop_uswapwep`), 839-846
(`set_twoweap`), 848-869 (`dotwoweapon`), 877-891 (`uwepgone`),
911-921 (`untwoweapon`), 1054-1080 (`welded` / `weldmsg`);
`src/worn.c` 72-145 (`setworn`, the silent twoweap clear at 90-91) and
147-184 (`setnotworn`, clear at 158-159); `src/invent.c` 1311-1317
(`useupall` -> `setnotworn`), 1429-1462 (`delobj_core`, which does NOT
touch `owornmask`), 1725-1830 / 1955-2074 (`getobj`: `HANDS_SYM`,
"You don't have that object.", the gold guard "You cannot %s gold.",
`silly_thing`), 2916-2931 (`prinv`); `src/objnam.c` 2271-2287
(`aobjnam`), 2307-2315 (`Yobjnam2`), 2560-2575 (`otense`), 1571-1631
(the `(weapon in right hand)` / `(wielded in left hand)` /
`(alternate weapon; not wielded)` annotations); `src/do.c` 786-814
(`dropx` -> `dropz` clears `uwep`/`uquiver`/`uswapwep`);
`src/decl.c` 39-52 (`silly_thing_to` = "That is a silly thing to %s.");
`include/hack.h` 510-539 (`GETOBJ_DOWNPLAY = 1`, `GETOBJ_SUGGEST = 2`,
`GETOBJ_EXCLUDE = -3`; `HANDS_SYM` is `'-'`); `include/mondata.h`
123-132 (`cantwield`, `could_twoweap`); `include/obj.h` 235-259
(`is_launcher` / `is_ammo` / `ammo_and_launcher` / `is_missile` /
`is_weptool` / `bimanual`); `include/prop.h` 101-127 (`W_ARM` 0x1,
`W_ARMC` 0x2, `W_ARMH` 0x4, `W_ARMS` 0x8, `W_ARMG` 0x10,
`W_ARMOR` = 0x7f, `W_WEP` 0x100, `W_QUIVER` 0x200, `W_SWAPWEP` 0x400,
`W_ACCESSORY`, `W_SADDLE` 0x100000); `include/you.h` 564-565
(`URIGHTY` is a handedness field, not a fixed right hand);
`include/monsters.h` 3345-3460 (the thirteen role-monster rows);
`src/weapon.c` 1531-1582 (`uwep_skill_type` / `weapon_hit_bonus`'s
`P_TWO_WEAPON_COMBAT` branch); `src/u_init.c` 257-572 (`Skill_*`).

`core/` in this review snapshot is `types.py` only, so no port behaviour
could be inspected.  Every change below is a comment/docstring change
plus one added assertion and two fixture clean-ups, all settled from C.

## What was actually wrong

1. **"the gate of can_twoweapon is the P_TWO_WEAPON_COMBAT skill"**
   (`_hero_with_skills`, and the inline comment "C's could_twoweap race
   test").  C's gate is `could_twoweap(gy.youmonst.data)` (wield.c 770)
   = **more than one of the form's first three attacks is `AT_WEAP`**
   (mondata.h 129-132) -- a property of the hero's role row, never a
   skill.  Two-weapon-capable role rows: archeologist, barbarian,
   knight, rogue, samurai, tourist, valkyrie (two `ATTK(AT_WEAP,...)`
   each); one only: cave dweller, healer, monk, cleric, ranger, wizard
   (monsters.h 3345-3460) -- so in C a **Monk or Ranger cannot
   dual-wield and a Knight can**.  `P_TWO_WEAPON_COMBAT` is the skill
   that prices the attack (`weapon_hit_bonus` / `weapon_dam_bonus`,
   weapon.c 1553-1582) and appears in `u_init.c`'s `Skill_*` tables.
   Both the helper docstring and the comment now say "PORT MODEL" and
   quote the C rule.
2. **`ready_ok`'s "C: ... (1 = suggest, 0 = downplay)"** -- C's enum is
   `GETOBJ_DOWNPLAY = 1`, `GETOBJ_SUGGEST = 2`, `GETOBJ_EXCLUDE = -3`
   (hack.h 511-539; 5.0 moved the exclusions to the negative side).
   The port's 1/0 pair is its own; what has to match is the *order* of
   C's branches.  Docstring rewritten.
3. **"the launcher itself: downplayed" was pinned for the wrong
   reason**: at that point the bow *is* `uwep`, so the `obj == uwep`
   branch (wield.c 305-306) answered, not the `is_launcher` branch
   (313-314).  Added `assert ready_ok(w, hero, bow) == 0` with `uwep`
   empty, where only `is_launcher` can produce the downplay (a
   WEAPON_CLASS object is otherwise SUGGESTed by 316-317).
4. **"useup ... delobj's setnotworn clears the mask"** -- C's `delobj`
   only `obj_extract_self` + `obfree`s (invent.c 1429-1462) and never
   touches `owornmask`; the clear is `useup -> useupall -> setnotworn`
   (invent.c 1311-1317), which is why every destroy path calls
   `setnotworn()` by hand (e.g. trap.c 4507).  Comment corrected.
5. **"C's wield_tool allowance is dropped"** (the potion refusal) --
   wrong function.  C's `wield_ok` lets *any* non-coin object through
   (`GETOBJ_DOWNPLAY`, wield.c 344-347); `ready_weapon` wields it and
   `setuwep` then sets `gu.unweapon` so melee says "you begin bashing"
   (wield.c 128-134).  `wield_tool` is the #rub/#apply path.  The flat
   refusal is the port's own model (PLAN-DROP §5.5) and is now labelled
   as such.
6. **The coin message is not C's.**  `wield_ok` returns
   `GETOBJ_EXCLUDE` for gold (wield.c 341-342) and getobj itself
   answers **"You cannot wield gold."** (invent.c 2007-2014); a generic
   excluded object gets `silly_thing()`'s **"That is a silly thing to
   wield."** (invent.c 2071-2073 + decl.c 43).  "You can't wield that."
   is one port rendering of both; documented, not changed.
7. **The weld line is missing C's "dominant" phrase.**  C builds
   `"The " + aobjnam(wep,"weld") + " itself" + " to your " + (URIGHTY ?
   "dominant right " : "dominant left ") + hand + "!"` (wield.c 203-208),
   i.e. "The short sword welds itself to your **dominant right** hand!"
   The port drops that word; the *bimanual* arm (hands / no
   dominant-word) is C-exact.  Documented.
8. **`weldmsg`'s stack case is a port rendering.**  C's
   `Yobjnam2(obj,"are")` -> `aobjnam` prepends the count and
   `cxname`/`otense` pluralise (objnam.c 2273-2287 + 2560-2575), so C
   says "Your 3 daggers are welded to your hand!"; the port keeps the
   singular row name ("Your dagger are welded to your hand!").  The
   singular case IS C's verbatim (the hand is not pluralised unless
   `bimanual`).  Comment added; the local `darts` was renamed
   `daggers` (it was a dagger stack).
9. **`"(wielded)"` in the two `doswapweapon` tests is a port
   annotation.**  C's doname prints "(alternate weapon; not wielded)"
   for `W_SWAPWEP` while `u.twoweap` is off and "(wielded in left
   hand)" only while it is on (objnam.c 1623-1631); the "(wielded)"
   short form is what C uses for a wielded *stack* / ammo / missile
   (1581-1586).  Assertions kept, comment added.
10. **Turn costs.**  C's quiver command costs no time unless it
    unwielded the primary or ended two-weapon combat (wield.c 670-683),
    and `dotwoweapon` charges a turn only when `rnd(20) > ACURR(A_DEX)`
    on the way ON (866) and never on the way OFF (853-858).  The port
    charges a turn for every one of them; both are now labelled PORT
    MODEL (this also explains why the empty `SeqRng()` in
    `test_dotwoweapon_toggles` is fine -- the port draws no DEX roll).
11. **Magic numbers replaced with port constants.**
    `LEATHER_CLOAK` with `owornmask=0x2` (0x2 *is* C's `W_ARMC`,
    prop.h 102, but the port's bit layout cannot be inspected here)
    became `LEATHER_GLOVES` + the already-imported `W_ARMG` -- the same
    `W_ARMOR` refusal (wield.c 448-450) on a constant the file already
    trusts; and `LEATHER_CLOAK` with the *shield* bit became
    `SMALL_SHIELD` + `W_ARMS` so item and mask agree.
12. **Citations re-derived, not remembered.**  Corrected to: worn-slot
    refusal 448-450 (was 445-448), `dowield`'s `untwoweapon` 459 (was
    458), `doswapweapon`'s `uwep == oldwep` 491-493 and its prinv/else
    494-500 (were 486-500 / 494-497 / 498-503), `wield_ok`'s coin
    exclude 341-342 (was 336-344) and its final downplay 344-347,
    `ready_ok`'s `is_launcher` 313-314 (was 316-318), the hands
    wordings 777-784 (were 777-786), the failed `dotwoweapon` 868 (was
    873-875), `ready_weapon`'s turn codes 180 / 181-182 / 193-195 (were
    179 / 182-183 / 194), and the file-level spans for `dowield`
    (358-462), `doswapweapon` (464-506), `doquiver_core` (515-684),
    `can_twoweapon` (765-809), `dotwoweapon` (848-869), `uwepgone`
    (877-891), `drop_uswapwep` (811-836).  `ready_ok`'s "298-332" was
    close but the `staticfn` is 298 and the body 299-332.

## Added

* `assert ready_ok(w, hero, bow) == 0` **with `uwep` empty** (see 3) --
  the only case in the file that actually pins C's `is_launcher`
  downplay.  If it fails, the port is missing wield.c 313-314; it is not
  a test bug.

## Verified correct as written (nothing changed)

* `setuwep`'s displacement (`setworn` clears the outgoing item's bit,
  worn.c 84-112) and the `obj == uwep` early return (wield.c 104-105);
  the silent twoweap clear is `setworn`'s, for the *displaced* object
  (worn.c 90-91), which is exactly what
  `test_setuwep_is_a_no_op_for_the_current_weapon` and
  `test_setworn_clears_twoweap_silently` (90-91 / 158-159) say.
* `welded` = `obj == uwep && will_weld` and `will_weld` = `cursed &&
  (erodeable_wep || TIN_OPENER)`; the test only exercises the curse
  half (documented as a gap).
* `empty_handed`'s first two arms (gloves -> "empty handed", humanoid ->
  "bare handed"); the third ("not wielding anything") is unreachable
  from a hero fixture.
* `ready_weapon`'s `!wep` pair ("You are bare handed." /
  "You are already bare handed.") and the shield refusal including the
  `is_sword ? "sword" : BATTLE_AXE ? "axe"` word choice -- both C's
  verbatim.
* `dowield`'s "You are already wielding that!" and "You cannot wield
  that!", and the fact that the welded refusal names `uwep` (not the
  requested weapon).
* `doswapweapon`'s three shapes: a real swap (both slots move, the new
  alternate is prinv'd), the no-secondary case (the primary is unwielded
  and becomes the alternate because `uwep != oldwep`), and the
  nothing-at-all case (NULL == NULL, so no secondary line and only
  "You are already bare handed.").
* `can_twoweapon`'s whole non-cursed table: the five message wordings
  and the branch ORDER (form gate, missing weapon, TWOWEAPOK, bimanual,
  shield), plus the "your left/right hand" orientation (the primary is
  the right hand).
* `drop_uswapwep`'s two asserted lines (the "evades ... from your left
  hand!" and the "Your left hand spasms and drops your dagger!" ones) --
  both C's verbatim -- and that the object ends up on the hero's square
  because `dropx` -> `dropz` clears the slot itself (do.c 809-814).
* `dotwoweapon`'s two messages, and that a failed `can_twoweapon` leaves
  `u.twoweap` FALSE and costs nothing.
* `doquiver_core`'s "now have no ammunition readied." /
  "already have no ammunition readied!", "That ammunition is already
  readied!", "You cannot ready that!", and the ORDER of the unwield
  case (item line from `quivering:` first, "You are now bare handed."
  from the `was_uwep` wrap-up at the very end).
* `TWOWEAPOK`: a two-handed sword is two-weaponable (it is `bimanual`,
  which `can_twoweapon` rejects later), while a bow (`is_launcher`),
  an arrow (`is_ammo`) and a dart (`is_missile`) are not; a dagger is
  none of the three.

## Deliberately NOT changed

* Every item-NAMING line ("You are now wielding the short sword.",
  "You now have 15 arrows in your quiver.", "short sword (wielded)").
  These are the port's rendering of C's `prinv()` lines and are pinned
  port-wide (see the file docstring); C's own phrasings are quoted next
  to them instead of being substituted.
* `ready_ok`'s 1/0 return values and `can_twoweapon`'s "list of events"
  return -- port signatures, now labelled.
* The port's skill-based `could_twoweap` stand-in.  It is a design
  decision (PLAN-DROP decision 10) that cannot be checked from C without
  inventing a rule C does not have; the test now says which half is
  whose.
* "You aren't able to use two weapons at once." -- C substitutes the
  plural role name ("Valkyries aren't able ...", wield.c 774-776); the
  port says "You".  Rendering, documented.
* The turn assertions in `test_step_runs_swap_and_quiver` and
  `test_step_toggles_twoweap` (see 10).
* `test_wielded_of_reads_the_mask`'s use of `setworn(hero, None, W_WEP)`
  -- that is C's own `setworn((struct obj *) 0, W_WEP)` spelling from
  `uwepgone` (wield.c 886), so it does not contradict "setuwep is the
  only writer".
* C branches this file never reaches (left uncovered rather than added):
  `cantwield` "Don't be ridiculous!", `cant_wield_corpse` (cockatrice),
  the AKLYS "secure the tether." line, the artifact `arti_speak`
  refusal, the Glib "slips from your left hand!" line, the three
  split-stack prompts, `wield_tool`, and `erodeable_wep`'s
  non-weapon entries (heavy iron ball / iron chain / tin opener).
