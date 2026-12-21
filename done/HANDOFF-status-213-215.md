# HANDOFF status blocks, Waves 213-215 (archived by Wave 217)

**Wave 215 (the Wave-214 VERIFICATION FIX-FORWARD -- the pytest tool is
BACK): LANDED AND VERIFIED.**  The first whole-suite run since Wave 211
found 4 failures in the unverified Waves 213-214; all four were fixed
(CHANGES.md Wave 215): the des test's `_race_index` walked ROLES not
RACES; `Innate.ulevel` was renamed `level` (the bare-hero-access
scanner guards that FIELD NAME); `thitmonst`'s orc-vs-elf +1 now reads
the TARGET's row (C 2131-2133) not the hero's; the volley-line pins
carry C's `xname(obj)` name.  **THE SUITE IS GREEN: 4562 passed, 64
skipped; mypy 391 files clean; flake8 clean; black unchanged.  Waves
212, 213 AND 214 are VERIFIED.**

**Wave 214 (THE `roles` SWEEP, PART 1 -- the volley bonus): LANDED,
VERIFIED by the Wave-215 run.**
`core/throw.py` gained C's `multishot_class_bonus` (dothrow.c 38-83),
the whole weakmultishot term (Wizard / Cleric / Healer-off-the-knife /
Tourist-off-the-dart + DEX), the race-bow switch (193-214), the gnome
crossbow-strength threshold (230), the thitmonst orc-vs-elf +1
(2131-2133) and the elf / samurai bow training (2230-2237);
`core/mthrowu.py`'s `monmulti` the class + racial bonus (241-250);
`core/role.py` the `your_race` macro + `PM_NINJA`; `core/lock.py` the
Rogue chance bonus (634 / 637); `core/des.py` the create_monster
In_mines re-roll (sp_lev.c 1959-1961).  Ledger: 12 + 2 rows CLOSED ->
1831 -> **1817 rows**, 430 tokens (`roles` now has 13 rows).
**THE TEST RE-GROUNDING MATTERS:** the demo hero is a Wizard, and C's
Wizard weakmultishot term now suppresses the skill ladder -- the
`_skilled` helper in tests/test_throw.py sets the hero's role to a
non-weak role (Valkyrie); every other `roles` user is rogu/cleric-gated
so the Wizard demo is unchanged.  **RUN THE SUITE FIRST next session**
(`mypy_check__run_pytest`, no paths): Waves 212, 213 AND 214 are all
unverified.

**Wave 213 (THE INNATE ABILITIES -- attrib.c's role/race tables +
`adjabil`): LANDED, VERIFIED (Wave 215).**  `core/attrib.py` gained the `Innate` row type, the 18 C
tables (attrib.c 23-105: `ARC_ABIL` .. `WIZ_ABIL` + `DWA_ABIL` ..
`HUM_ABIL`), `ROLE_ABILS` / `RACE_ABILS`, `role_abil` (788-815),
`check_innate_abil` (817-851) and `adjabil` (1005-1074: the level-up /
level-loss intrinsic grants, the "You feel <word>!" lines, the
"another row still grants it" test, the weapon-skill delta).
`core.experience.pluslvl` / `losexp` now CALL it (exper.c 356 / 230).
Ledger: 3 rows CLOSED (attrib.c 788-815, 817-851, 1005-1074) + 4
re-tokenised (`prop-system` x3 for innately / is_innate / from_what,
`map-display` for postadjabil) -> 1834 -> **1831 rows**, 430 tokens.
`tests/test_attrib.py` gained 12 pins (Wave 215 fixed one: the `Innate`
field is `level`, not `ulevel`).
