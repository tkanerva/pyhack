# Session log: `tests/test_drop.py` (verified)

Verified against `src/do.c` (`dodrop` 28-43,
`flooreffects` 161-359, `canletgo` 664-711, `drop` 713-780, `dropx`
785-796, `dropy` 799-803, `dropz` 806-843, `doddrop` 923-944,
`better_not_try_to_drop_that` 946-962, `menudrop_split` 963-977),
`src/invent.c` (`getobj` 2057-2088, `askchain` 2405-2507, `freeinv`
1355-1409, `merged` 814-948, `stackobj` 4415-4427), `src/mkobj.c`
(`splitobj` 457-503, `place_object` 2320-2360), `src/pickup.c`
(`u_safe_from_fatal_corpse` 272-281, `fatal_corpse_mistake` 283+),
`src/cmd.c` (`paranoid_ynq` 5623-5685), `src/pline.c` (`Norep` /
PLINE_NOREPEAT 246-263, 327-336), `include/prop.h` 108-127,
`include/mondata.h` 200, `src/worn.c` (`which_armor` 1006-1027),
`src/do_wear.c` (`find_ac` 2496-2497), `include/monsters.h` 86-102.
Every assertion holds.  Changes made were documentation plus one
de-risking edit: `test_drop_refuses_the_worn` used to expect the same
"You cannot drop something you are wearing." line twice inside one
world, which C's `Norep()` would suppress; the amulet case now gets
its own world.  Docstrings added/tightened: the count-prefix rules
(0 = "no count", and C *refuses* a count above the stack instead of
clamping), the reduced naming, the `invlet` divergence on a split
child, the `Norep` note, the canletgo chain order, the corpse
prompt's full C gate, the flooreffects chain and its `OBJ_FREE`
panic, and the askchain snapshot / `merged()` survivor question.
