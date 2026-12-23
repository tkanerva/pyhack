# HANDOFF status -- Wave 236 (the hero-weapon damage pipeline)

**Wave 236 (the hero-weapon damage pipeline: hitum -> known_hitum ->
hmon -> hmon_hitmon): DONE** (see CHANGES.md).  `core/uhitm.py` is now C's
hero attack pipeline as an effect-yielding producer (the mhitm / mhitu
idiom): `core.rules.run_effects` pumps every intent batch through
`process_events` before the generator resumes.  `_hitum` (uhitm.c
757-815) rolls the PORT MODEL threshold (`known_hitum` + the new
`_weapon_hit_bonus`, applied bare-handed too), exercises A_DEX on a hit
and runs the two-weapon / `double_punch` second attack; `_known_hitum`
(586-646) resolves the miss (`_missum`, 5197-5214) or the hit
(`_hmon` -> `_hmon_hitmon`, 1753-1935) with C's `rn2(25)` below-half
flee roll, the unchanged-hp miss and the worm-tail cut; the family is
in: `hmon_hitmon_barehands` (837-882), `_weapon_melee` (933-1067, the
Rogue backstab `rnd(u.ulevel)` + the silver gate), `_weapon_ranged`
(884-917), `_weapon` (1069-1092), `_do_hit` (1386-1433),
`_dmg_recalc` (1435-1507: `dbon` + `weapon_dam_bonus` + `use_skill`),
`_stagger` (1569-1585), `_msg_hit` / `_msg_silver` / `_msg_lightobj`
(1636-1730, C's verb switch + `exclam`), `_misc_obj`'s weight arm
(1341-1382); `backstabbable` re-grounded to C's shape (920-931),
`shade_aware` (1991-2011) and `double_punch` (735-754) implemented.
`core/step.py` calls `uhitm` directly (it is already applied).
Wording: the port's emoji prefix with C's sentence ("You hit the
goblin." / "!", "You miss the goblin.").  Ledger **1749 -> 1758 rows,
416 tokens stand** (17 closed, 26 sub-arm rows opened).  Suite **4808
passed, 64 skipped** (5 new pins); mypy / flake8 / black clean; five
mutation checks, all caught.
