# Session log: `tests/test_worldgen.py` (verified, whole file)

Ground truth read: `include/monsters.h` 7-16 (the `MON`/`NAM` macros),
727-733 (`mons[PM_GOBLIN]`), 752-758 (`mons[PM_HILL_ORC]`), 1269-1275
(`mons[PM_BAT]`), 2596-2608 (`mons[PM_HUMAN]`, `G_NOGEN`,
`A(ATTK(AT_WEAP, AD_PHYS, 1, 6), NO_ATTK x5)`), 3345-3460 (the thirteen
role-monster rows, all `LVL(10, 12, 10, ...)`); `include/monattk.h` 12
(`AT_NONE` = 0); `include/permonst.h` 56-57 (`pmnames[NUM_MGENDERS]`)
with `src/monst.c` 17 (`NO_ATTK` = `{0,0,0,0}`), 32 (`NAM(name)` =
`{0,0,name}`), 36 (`ATTK`), and `include/monflag.h` 214
(`enum mgender { MALE, FEMALE, NEUTRAL }`); `src/mkobj.c` 1903-1991
(`weight()`), 1257 (`mksobj`'s final `otmp->owt = weight(otmp)`), 472
(`splitobj`'s "new object isn't worn"); `src/u_init.c` 54-145 (the
`ini_inv` `trobj` tables), 257-572 (`Skill_*`), 991
(`u.umonnum = u.umonster = gu.urole.mnum`), 995-1000 (`u.ulevel`),
1223/1233-1244/1248 (`ini_inv_adjust_obj`), 1390-1391
(`init_attr(75)` + `vary_init_attr`), 1397-1413
(`u_init_skills_discoveries` -> `skill_init` -> `find_ac`);
`src/weapon.c` 1738-1781 (`skill_init`); `include/skills.h` 13-50
(`enum p_skills`, `P_SHORT_SWORD` = 5), 90-104 (`enum skill_levels`);
`src/do_wear.c` 2471-2525 (`find_ac`); `include/prop.h` 101 / 110
(`W_ARM`, `W_WEP`); `include/objects.h` 114-119 (the `WEAPON` macro),
200-202 (`DAGGER`, oc_weight 10), 244 (`SHORT_SWORD`), 422-427 (the
`ARMOR` macro), 577-579 (`CHAIN_MAIL`, a_c 5); `src/exper.c` 45-81
(`newpw`); `src/role.c` 581-602 (the human `Race`, energy enadv
`{1,0,2,0,2,0}`); `src/eat.c` 123-134 (`init_uhunger`); `include/hack.h`
563-572 (`enum hunger_state_types`); `src/mhitu.c` 2434-2461
(`passiveum`'s first-`AT_NONE`-slot scan); `src/polyself.c` 36-43
(`set_uasmon`); `src/stairs.c` 123-133 (`u_on_upstairs`);
`src/mklev.c` 2160-2201 (`mkstairs`).

`core/` in this review snapshot is `types.py` only, so no port behaviour
could be inspected.  Every change below is a docstring/comment change
plus one added assertion; no existing assertion was found wrong.

## The file's status: almost entirely PORT-ONLY

`new_world(rng)` is the port's pinned demo level, not a C generator.
The 40x20 cave, fifteen walls, ten traps, the `(20, 10)` hero spot, the
nine Goblin/Orc/Bat actors, the monster hp (8 / 15 / 4), the hero's
`ustr`/`udex` 12 and the `FLOOR_*` item tables are port constants; C's
counterparts are `makelevel()` (pinned in `test_mklev.py`),
`makemon()` (`test_makemon.py`) and `mkobj()` (`test_mkobj.py`), each
rolling its own dice.  The module docstring now says so up front so no
later reader mistakes the scene numbers for C rules.

## What was actually wrong

1. **"the demo hero starts skilled with its starting weapon"** --
   `skill_init()` (weapon.c 1738-1781) starts every skill at
   `P_ISRESTRICTED`, then gives **`P_BASIC`** to every non-ammo weapon
   the hero is *holding* (1750-1761), and only afterwards reads the role
   table to set `P_MAX_SKILL` (1773-1781; a still-restricted entry
   becomes `P_UNSKILLED`).  So in C a level-1 hero's current skill with
   the weapon in hand is BASIC and the table's `P_SKILLED` is a
   *ceiling*.  `P_SHORT_SWORD`'s ceiling is `P_SKILLED` for
   Skill_H/Skill_K/Skill_V (u_init.c 330 / 351 / 529) and `P_EXPERT` for
   the Rogue's Skill_R (417).  The port pins **both** arrays to
   `P_SKILLED`; that is now labelled a PORT MODEL and C's two-phase
   mechanism is quoted instead of implied.
2. **"the human row is not in the monst subset, so HERO_BASE_AC"**
   (`test_hero_defence_is_computed`) contradicted its sibling test, which
   asserts `hero.mdata is MONS[PM_HUMAN]` and `hero.mdata.ac == 10`.  C
   *does* have the row -- `mons[PM_HUMAN]` is `LVL(0, 12, 10, 0, 0)`
   (monsters.h 2600-2601) -- so `HERO_BASE_AC == 10` is C's number.
   Docstring rewritten around `find_ac()`'s real rule
   (`uac = mons[u.umonnum].ac - ARM_BONUS(worn)`, do_wear.c 2475-2491).
3. **"The hero's type is `MONS[PM_HUMAN]` (C: gy.youmonst.data)"** -- C's
   `gy.youmonst.data` is `&mons[u.umonnum]` (polyself.c 40-43) and
   `u.umonnum` starts as the ROLE monster (u_init.c 991), never
   `PM_HUMAN`, which is `G_NOGEN` and exists "for corpses"
   (monsters.h 2598).  The port's choice is a fine model (all thirteen
   human role rows are ac 10 too), but it is a model: labelled.
4. **"The human row's only non-weapon attack slot is NO_ATK"** -- the row
   is ONE `AT_WEAP (1d6)` plus **five** `NO_ATTK` slots
   (monsters.h 2602-2603), and `passiveum` does not "skip to a holed
   slot": it walks to the FIRST slot whose `aatyp` is `AT_NONE` or
   `AT_BOOM` (mhitu.c 2448-2454) and only then reads `damn`/`damd`
   (2455-2460: 0 dice -> `tmp = 0`).  Reworded, and the scan order is now
   pinned by an assertion (see "Added").
5. **`owt` was attributed to one C stamping point only.**  `mksobj()`
   ends with `otmp->owt = weight(otmp)` (mkobj.c 1257) **and** the
   starting inventory is re-stamped by `ini_inv_adjust_obj()` after
   quan/spe/blessedness are fixed (u_init.c 1248) -- which is exactly the
   "hand-built item" case this test covers.  Also noted that C's
   `weight()` cannot return 0 for `quan >= 1` (the
   `((int) quan + 1) >> 1` floor, mkobj.c 1990), so `owt > 0` is C's own
   guarantee rather than a port preference.
6. **Citations that were missing rather than wrong** are now in:
   the dagger's oc_weight 10 (objects.h 200-202, the `wt` argument of the
   `WEAPON` macro at 114-119), the Rogue's `{ SHORT_SWORD, 0,
   WEAPON_CLASS, 1, 1, UNDEF_BLESS }` start (u_init.c 134) with
   `obj->cursed = 0` forced and blessedness only set when the table says
   so (1223, 1233-1244), `W_ARM`/`W_WEP` (prop.h 101/110), the unworn
   ring (find_ac reads `uleft`/`uright`, 2492-2495 -- so the +1 ring in
   the pack leaves the AC at 5 and not 4), `init_uhunger()`
   (eat.c 129-130 / hack.h 564-572), and `mons[PM_GOBLIN]` /
   `PM_HILL_ORC` / `PM_BAT`'s `LVL(level, speed, AC, MR, align)` =
   10 / 10 / 8 AC (monsters.h 727-733, 752-758, 1269-1275).
7. **The `newpw` draw was asserted but never explained.**  C:
   `u.uen = u.uenmax = u.uenpeak = newpw()` (u_init.c 997) and at
   `u.ulevel == 0` `newpw()` adds `rnd(role.enadv.inrnd)` only if it is
   non-zero and `rnd(race.enadv.inrnd)` only if it is non-zero
   (exper.c 49-54) -- so the draw count is 0, 1 or 2 by role/race.  The
   human race's energy `inrnd` is 0 (role.c 601), which is why "the ONE
   draw" holds for the demo.  Comment added; the expected call list is
   unchanged (15 walls x 2 + 1 = 31 `randint`, `shuffle`, ten `choice`,
   `shuffle`).

## Added

* `test_hero_carries_the_human_permonst_type`: the row's C shape is now
  pinned -- `mattk[0].aatyp != AT_NONE` and exactly one slot is not
  `AT_NONE`, with the first `AT_NONE` slot having 0 dice.  That is
  literally `mons[PM_HUMAN]`'s `A(ATTK(AT_WEAP, AD_PHYS, 1, 6), NO_ATTK,
  NO_ATTK, NO_ATTK, NO_ATTK, NO_ATTK)` (monsters.h 2602-2603) and it is
  the precondition `passiveum`'s first-`AT_NONE` scan (mhitu.c
  2448-2460) depends on.  If it fails, the port's `PM_HUMAN` row has
  drifted from C; it is not a test bug.

## Verified correct as written (nothing changed)

* `mons[PM_HUMAN].pmnames[2] == "human"` -- `pmnames[NEUTRAL]` is index
  2 (`enum mgender { MALE, FEMALE, NEUTRAL }`, monflag.h 214) and
  `NAM("human")` fills only the neutral slot (`{0, 0, name}`,
  monst.c 32).
* the `AT_NONE` hole is `{aatyp 0, adtyp 0, damn 0, damd 0}`
  (`NO_ATTK`, monst.c 17) -- so `(slot.damn, slot.damd) == (0, 0)`.
* chain mail `a_c` 5 -> `uac() == 5` from a base of 10
  (objects.h 577-579 + do_wear.c 2475-2491); `find_ac()` is called once
  at birth (u_init.c 1413).
* `ulevel == 1` (`u.ulevel = u.ulevelmax = 1`, u_init.c 1000);
  `P_SHORT_SWORD == 5` (skills.h 28); `P_SKILLED == 3` (skills.h 96).
* `HERO_BASE_AC == 10` = `mons[PM_HUMAN].ac` (monsters.h 2601).
* `test_hero_spot_is_never_a_wall` -- the invariant is the port's, and
  C's analogue is consistent with it: the hero is put on the up stairway
  after generation (`u_on_upstairs`, stairs.c 125-133) and `mkstairs()`
  only writes STAIRS onto ROOM / CORR / ICE (mklev.c 2177-2200).
* `test_floor_foods_lie_on_floor_tiles`'s `uhunger == 900` /
  `NOT_HUNGRY` is C's init value verbatim (eat.c 129-130).

## Deliberately NOT changed

* Every port constant: the trap and wall counts, the hero spot, the
  actor ids/names, the monster hp, the fixed 12/12 attributes, the kit
  and its a..e letter order, the `FLOOR_*` positions, the cursed piece,
  the draw sequence.  They are the demo's contract, now labelled as the
  port's rather than C's.
* `hero.skills.skill[...] == P_SKILLED` (see 1).  It is a port model,
  not a C value; the test keeps it and says which half is whose.
* The bare-handed demo monsters.  C's goblin is `AT_WEAP` + `M2_COLLECT`
  (monsters.h 729-732), so a *generated* goblin may well carry a weapon;
  the demo's monsters get no species kit.
* C branches this file never reaches (left as gaps, not added):
  `armor_or_accessory_on`'s armour slot rules, the full `find_ac` table
  (cloak / helm / shield / boots / shirt / gauntlets, `HProtection`,
  `uspellprot`, the `AC_MAX` cap), and the role-specific `ini_inv`
  tables.
