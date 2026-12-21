# HANDOFF status blocks, Waves 208-209 (archived by Wave 210)

**Wave 209 (THE STARTING KIT -- `core/u_init.py`, the u_init.c port;
the `roles` token still stands): LANDED.**  `core/u_init.py` (new):
the 13 role `TrObj` tables + the 12 optional rows, `INV_SUBS` and the
13 `DefSkill` tables (generated from the C source, row for row), and
the 16 inventory-side functions -- `knows_object` / `knows_class`,
`u_init_role` (all 13 arms, the optional-extra rn2 gates, the two
umoney0 writes), `u_init_race` (the elf instrument + the race
knowledge), `pauper_reinit`, `u_init_carry_attr_boost`,
`skills_for_role` / `restricted_spell_discipline` / `spell_skilltype`,
`trquan`, `ini_inv_mkobj_filter` (the nocreate re-roll loop + the
pancake), `ini_inv_obj_substitution`, `ini_inv_adjust_obj`,
`ini_inv_use_obj`, `ini_inv`, `u_init_inventory_attrs` (the role kit
+ `init_attr(75)` + `vary_init_attr` + the carry boost) and
`u_init_skills_discoveries` (`skill_init` with the role's table + the
"one spell means enough Pw" bump).  State: `You.umoney0`,
`You.uroleplay` (`RolePlay`: pauper / nudist / blind) and
`World.u_init` (`UInitState`: the four `gn.nocreate*` slots) -- both
filed in the two YOU_FIELDS tripwires.  `core/attrib.py` gained the
**`init_attr` trio** (`rnd_attr` / `init_attr_role_redist` /
`init_attr`, attrib.c 681-737) now that role.c's `attrbase` /
`attrdist` exist: THREE `roles` rows closed.  Ledger: 3 closed + 5
opened (4 standing tokens: `objname` / `opoisoned` / `spells` /
`options`; ONE NEW token `newgame` for `u_init_misc`) -> 1816 ->
**1818 rows**, 428 -> **429 tokens**.  `tests/test_u_init.py`: 33
pins; 2 mutations, both CAUGHT.  **Suite: 4473 green + 64 skipped.**
mypy / flake8 / black clean.  NOT wired: `core.worldgen._starting_kit`
is still the demo's pinned kit (short sword / chain mail / cloak /
gloves / ring -- every earlier wave's tests pin it); the caller is
C's `newgame` (allmain.c 812 / 834 / 867), which the port has not
ported yet.  See the queue below.

**Wave 208 (THE ROLE SYSTEM -- `core/role.py`, the role.c port; the
`roles` token still stands): LANDED.**  `core/role.py` (new): the
four tables (`ROLES` 13 / `RACES` 5 / `GENDERS` 4 / `ALIGNS` 4) +
`validrole` / `validrace` / `validgend` / `validalign`, the `str2*`
parsers, `ok_role` / `ok_race` / `ok_gend` / `ok_align`, `pick_role`
/ `pick_race` / `pick_gend` / `pick_align`, `randrole` /
`randrole_filtered` / `randrace` / `randgend` / `randalign`,
`rigid_role_checks`, `setrolefilter` / `gotrolefilter` /
`rolefilterstring` / `clearrolefilter`, `promptsep`,
`role_gendercount` / `race_alignmentcount`,
`root_plselection_prompt` / `build_plselection_prompt`,
`plnamesuffix`, `role_init`, `hero_gods`, `Hello` / `Goodbye`,
`character_race`, `role_if` / `race_if`.  State: `World.hero_role` /
`hero_race` / `World.role_state` (`RoleState`: initrole / initrace /
initgend / initalign / pantheon, pl_character, the rfilter, the
role_pa slots).  Wiring: `worldgen._role_init_demo` (the fixed
Wizard / human / male / neutral selection, draw-free),
`experience.losexp` -> `Goodbye(world)`, `steed._role_if_knight` ->
`role_if(world, PM_KNIGHT)` (the steed.c 308-316 `roles` SKIP row
CLOSED).  Fixed a C-fidelity miss: `strstri` is case-blind, so the
`priest/priestess'` possessive fix must be too.  Ledger: 1 closed +
18 opened -> **1816 rows**, ONE new token `role-menu` -> **428
tokens**.  `tests/test_role.py`: 52 pins.  Suite: **4440 green + 64
skipped**; mypy / flake8 / black clean.  (The wave was an interrupted
round: the previous session died after writing the module with 25
lowercase `_pm` spellings -- an import-time crash -- and no tests;
this session finished it.)

