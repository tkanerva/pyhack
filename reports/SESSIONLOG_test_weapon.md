# Session log: `tests/test_weapon.py` (verified, whole file)

Ground truth read: `src/weapon.c` 70-73 (`kebabable[]`), 75-84
(`give_may_advance_msg`), 148-187 (`hitval`), 215-356 (`dmgval`),
475-496 (`oselect`), 498-503 (`rwep[]`), 512-529 (`AKLYS_LIM`,
`arwep[]`, `autoreturn_weapon`), 679-688 (`monmightthrowwep`), 691-701
(`hwep[]`), 949-989 (`abon`), 992-1016 (`dbon`), 1131-1152
(`slots_required`), 1155-1182 (`can_advance` / `could_advance`),
1186-1195 (`peaked_skill`), 1197-1213 (`skill_advance`), 1413-1434
(`unrestrict_weapon_skill`, `use_skill`), 1436-1450 (`add_weapon_skill`),
1452-1473 (`lose_weapon_skill`), 1475-1514 (`drain_weapon_skill`),
1516-1529 (`weapon_type`), 1544-1636 (`weapon_hit_bonus`), 1643-1729
(`weapon_dam_bonus`), 1737-1811 (`skill_init`);
`include/skills.h` 13-66 (`enum p_skills`: `P_NONE = 0`, `P_DAGGER = 1`,
`P_UNICORN_HORN = 27` = `P_LAST_WEAPON`), 90-104 (`P_ISRESTRICTED = 0`,
`P_UNSKILLED = 1` .. `P_GRAND_MASTER = 6`), 106
(`practice_needed_to_advance(l) = l*l*20`), 115-120 (`P_SKILL` /
`P_RESTRICTED` / `P_SKILL_LIMIT 60`);
`include/obj.h` 213-263 (`is_blade`, `is_axe`, `is_pick`, `is_sword`,
`is_pole`, `is_spear`, `is_launcher`, `is_ammo`, `matching_launcher`,
`ammo_and_launcher`, `is_missile`, `is_weptool`, `is_blunt_weapon`,
`is_wet_towel`, `bimanual`, `is_multigen`), 413-415 (`is_graystone`);
`include/objclass.h` 73-104 (`oc_dir` = strike mask, PIERCE 1 / SLASH 2 /
WHACK 4, `oc_hitbon` = `oc_oc1`);
`include/objects.h` 114-130 (`WEAPON` / `PROJECTILE` / `BOW`), 141-372
(every weapon row quoted below), 880-897 (`TOOL` / `WEPTOOL` macros),
1007-1016 (the three weptools), 1100 (`cream pie`), 1433-1436 (`novel`
has `oc_skill == P_NONE`), 1516-1525 (`GEM` / `ROCK` put `-P_SLING` in
`oc_skill`), 1602-1607 (`touchstone` / `flint` / `rock`), 1624-1631
(`heavy iron ball` / `iron chain`);
`include/weight.h` 18-19 (`WT_IRON_BALL_INCR = 160`,
`WT_IRON_BALL_BASE = 480`); `include/hack.h` 880-884
(`struct throw_and_return_weapon { otyp; range; tethered:1 }`);
`include/mondata.h` 68 (`is_wooden` is a POINTER compare against
`&mons[PM_WOOD_GOLEM]`), 69 (`thick_skinned`), 95/110 (`is_undead`,
`is_demon`), 215 (`hates_light`); `src/mondata.c` 515-543
(`mon_hates_silver` / `hates_silver` / `mon_hates_blessings` /
`hates_blessings`); `include/monsters.h` 2357-2366 (xorn:
`M1_WALLWALK|M1_THICK_HIDE`, `MZ_MEDIUM`), 2545-2551 (wood golem),
2570-2576 (stone golem: `MZ_LARGE`, `M1_THICK_HIDE`);
`src/dothrow.c` 1428-1438 (`throwing_weapon`); `src/u_init.c` 257-572
(`Skill_A` .. `Skill_W`, the `def_skill` tables), 884 (only *paupers*
get `u.weapon_slots = 2`), 1040-1085 (`skills_for_role`), 1398-1406
(`skill_init(skills_for_role())`); `src/attrib.c` 1068-1073
(`add_weapon_skill(newlevel - oldlevel)` on a level change);
`src/spell.c` 855-859 (`spell_skilltype()` = `objects[booktype].oc_skill`).

`core/` in this review snapshot is `types.py` only, so no port behaviour
could be inspected.  Every change below is a comment/docstring change
plus one added assertion, all settled from C.

## What was actually wrong

1. **"a non-piercing blade: the scalpel is a dagger skill but SLASH"** --
   the scalpel's `oc_skill` is `P_KNIFE`, not `P_DAGGER` (objects.h
   215-217), the same skill as the knife, which *does* pass; what
   rejects the scalpel is `oc_dir == SLASH` (`S`) against
   `throwing_weapon`'s `oc_dir & PIERCE` test (dothrow.c 1434-1435).
   Comment rewritten; the assertion was already right.
2. **"axe vs a wooden creature: rnd(6) base"** -- the wood golem is
   `MZ_LARGE`, so `dmgval` uses `oc_wldam` (4 for the axe), not
   `oc_wsdam` (6).  The old preset `ScriptedRng(3, 9)` gave 4 either
   way, so the assertion could not tell the two tables apart.  The
   presets are now `(5, 9)` -> `2 + 2`, which fails for `rnd(6)`
   (that would be 6) and therefore actually pins the large-target die.
3. **"C: the WIZARD_SKILLS rows"** -- no such table exists.  The
   `P_BASIC` for both wizard spell skills comes from `skill_init`'s
   `Role_if(PM_WIZARD)` branch (weapon.c 1768-1771); the role table is
   `Skill_W` (u_init.c 548-572) and it can only raise the *maximums*.
4. **"C calls unrestrict_weapon_skill with P_NONE via the
   special-spell default"** -- every role's `spelspec` is a real spell
   (role.c), so `spell_skilltype()` never answers `P_NONE` in play.
   The *assertion* is still a C fact, for a better reason: `P_NONE` is
   **0**, i.e. a real always-restricted slot (skills.h 15), so
   `unrestrict_weapon_skill(P_NONE)` (weapon.c 1416-1421, reached at
   1807) turns it into an ordinary `P_UNSKILLED` skill with
   `max = P_BASIC`, `advance = 0`.  Comment rewritten.
5. **`test_dmgval_thick_skinned_nullifies_flimsy_weapons` was vacuous
   about the rule it is named for.**  A towel's damage row is 0/0 and
   it is not a weptool (so `spe` is not added either): the weapon.c
   304-306 `oc_material <= LEATHER && thick_skinned(ptr)` clause is
   *not* what produces the 0.  Nor does any wielded weapon reach it --
   every real weapon is IRON/WOOD/BONE/METAL/SILVER, all `> LEATHER`
   (LEATHER is 7, WOOD 8; objclass.h 12-35), and the `<= LEATHER`
   carried objects (towel, cloth/paper/eyewear, food) have a 0/0 damage
   row or (cream pie) return early.  The clause's live case is the
   spitted missile: **ACID_VENOM is LIQUID with a 6/6 row**
   (objects.h 1640-1643) and does nothing to a thick-skinned monster.
   The assertions were kept (they do pin "no dice drawn, ever" and "a
   metal weapon is not nullified") and the docstring now says that,
   names ACID_VENOM as the real case, and stops claiming the rule was
   exercised.
6. Notes added where a port signature had to stand in for C:
   `hitval(..., in_pool=True)` replaces `is_pool(mon->mx, mon->my)`
   (weapon.c 172); the ghost + `M1_THICK_HIDE` fixture is synthetic
   (C's live cases are xorn/earth elemental, both carrying
   `M1_WALLWALK|M1_THICK_HIDE`); the `pmidx` of the wood golem stands
   in for `is_wooden`'s pointer compare.

## Added

* `drain_weapon_skill` now also asserts the **slot refund**
  (`assert s.weapon_slots == 2`): weapon.c 1500 does
  `u.weapon_slots += slots_required(skill)` *after* `P_SKILL--`, so the
  refund is at the NEW level (`basic` -> 2).  The two advances in the
  test had spent exactly the 4 credits it starts with, so a port that
  skipped the refund now shows up.  (If this assertion fails, the port
  is missing line 1500 -- it is not a test bug.)

## Verified correct as written (nothing changed)

* `weapon_type` (weapon.c 1516-1529): NULL -> `P_BARE_HANDED_COMBAT`,
  non WEAPON/TOOL/GEM class -> `P_NONE`, else `|oc_skill|` -- which is
  why an arrow answers `P_BOW` and a **gem** answers `P_SLING`
  (`GEM`/`ROCK` macros store `-P_SLING`), and why a towel answers
  `P_NONE` (`oc_skill == P_NONE == 0`, not a negative to be flipped).
* every `is_*` predicate against the obj.h macros and the object rows
  (`DWARVISH_MATTOCK` is `P_PICK_AXE` with `oc_dir == B`, so it is a
  pick and neither a spear nor an axe; `KNIFE`/`STILETTO` are `P|S`;
  `SCALPEL`/`ATHAME` are `S`; `matching_launcher(ARROW, None)` is FALSE
  because the macro tests `(l)` first).
* `throwing_weapon` (dothrow.c 1429-1438) including the fact that ammo
  is *not* a missile: `is_missile`'s window is
  `-P_BOOMERANG..-P_DART` and the ammo window `-P_CROSSBOW..-P_BOW`
  does not overlap it.
* `hitval`: `spe` only for weapons/weptools, `oc_hitbon` for
  everything, blessed +2 vs `mon_hates_blessings`, spear +2 vs
  `kebabable[] = {S_XORN, S_DRAGON, S_JABBERWOCK, S_NAGA, S_GIANT}`
  (so a **gray dragon** is kebabable), trident +4 in water / +2 for
  eel & snake mlets, pick +2 for `passes_walls && thick_skinned`.
  The 5.0 `WEPTOOL` macro really does put the strike mode in
  `oc_hitbon` as well as `oc_dir` (objects.h 892-897), which is why
  `hitval(PICK_AXE) == 4 + 2` and `hitval(UNICORN_HORN) == 1`.
* `dmgval`'s dice order (base die -> `spe` + clamp at 0 -> thick skin ->
  shade -> iron-ball weight step -> blessed/axe/silver/light bonuses ->
  erosion with a floor of 1), the small/large extra-damage switches, and
  the 480/160/`rnd(4*wt)`/cap-25 iron-ball rule.
* `abon`/`dbon` including the `18/50 == 68` and `18/100 == 118` break
  points, the `ulevel < 3` +1 kludge, the dex ladder (and its
  `dex - 14` tail), and `dbon`'s non-linear 18/75 (3), 18/90 (4),
  18/99 (5) bands.
* the skill economy: `slots_required` = the CURRENT level for a weapon
  skill (so basic->skilled costs 2 and skilled->expert 3), the halved
  ladder for unarmed/martial, `can_advance`'s three gates (restricted /
  at max / `skills_advanced >= 60`) plus practice and slots,
  `could_advance` dropping only the slot gate, `peaked_skill` at
  max-with-practice, `skill_init`'s order (all restricted -> carried
  non-ammo weapons basic -> role spell branch -> `def_skill` maximums
  with restricted->unskilled -> `max > P_EXPERT` bare hands basic ->
  `P_ADVANCE = practice_needed_to_advance(P_SKILL - 1)` ->
  `unrestrict_weapon_skill(spell_skilltype(spelspec))`),
  `use_skill`'s single transition message, `lose_weapon_skill`'s
  "spend unused slots first, then take back the last recorded skill and
  refund `slots_required - 1`", and `drain_weapon_skill`'s
  `rn2(skills_advanced)` pick + practice roll-back
  (`prevadv + rn2(curradv - prevadv)`).
* `weapon_hit_bonus` (-4/0/+2/+3; two-weapon uses the min of the
  pair-skill and the weapon skill: -9/-7/-5/-3; bare hands
  `((max(P_SKILL,1) - 1 + 2) * (martial ? 2 : 1)) / 2` = 1/2/2/3 for
  basic..master; mounted unskilled/basic -2/-1) and `weapon_dam_bonus`
  (-2/0/+1/+2; two-weapon -3/-1/0/+1; bare hands
  `((max(P_SKILL,1) - 1 + 1) * (martial ? 3 : 1)) / 2` = 1/4 for
  skilled / skilled+martial and 9 for grand master + martial; riding
  thrust +1/+2 but never on the two-weapon path).
* `autoreturn_weapon` (AKLYS `{AKLYS, 10*10, tethered 1}`; BOOMERANG's
  row is commented out in 5.0) and `monmightthrowwep` (membership in
  `rwep[]` only -- BULLWHIP lives in `hwep[]`, and note that EGG /
  BOULDER / CREAM_PIE-for-Kops can be *selected* by `select_rwep`
  without being `rwep[]` members).

## Deliberately NOT changed

* `assert s.weapon_slots == 1` right after `skill_init`: C's
  `skill_init` never touches `u.weapon_slots`; a fresh game has 0 and
  gains `newlevel - oldlevel` per level-up (attrib.c 1068-1070), while
  only a *pauper* is handed 2 (u_init.c 884).  The port evidently seeds
  one credit so that `#enhance`/`use_skill` are usable from turn 1;
  that is a port decision, so the assertion stays and is now labelled
  (same for `test_use_skill_threshold_message`, whose `can_advance`
  transition needs a free slot).
* the port-internal tests (`test_stubs_raise`, `test_rnglike_shape`,
  `test_object_predicates_delegate_to_otyp_tables`, `test_validate`) --
  there is no C counterpart to check them against, and no port source
  to read in this snapshot.
* `weapon_hit_bonus`'s mounted-two-weapon extra `-2` (weapon.c
  1631-1632) is not covered by any test in the file.  Left uncovered
  rather than added, so that the reviewed set stays a record of what
  was verified.
