# Session log: `tests/test_erosion.py` (verified)

Ground truth: `src/trap.c` (`erode_obj` 170-354, `grease_protect`
359-386, `burnarmor` 87-160, `dofiretrap` 4236-4317,
`trapeffect_fire_trap` 1732-1740), `src/do_wear.c` (`disintegrate_arm`
3201-3256, `maybe_destroy_armor` 3188-3197, `obj_erode_type`
3260-3273, `destroy_arm` 3278-3316), `src/uhitm.c` (`erode_armor`
126-185), `src/mkobj.c` (`may_generate_eroded` 177-192,
`mkobj_erosions` 196-222, `is_flammable` 2285, `is_rottable` 2304),
`src/objnam.c` (`erosion_matters` 1195-1215,
`cloak_simple_name`/`suit_simple_name` 5505-5543), `include/objclass.h`
200-212, `include/obj.h` (ERODE_* 454-459, EF_* 462-466, ER_* 469-472,
`MAX_ERODE` 129, `greatest_erosion` 126, `rknown` 114),
`include/hack.h` (`ARM_BONUS` 1543), `src/zap.c` (`obj_resists` 1472).

Every assertion was re-derived; all the message strings, the counters,
the ER_* codes and the slot orders hold.  **Ten SeqRng presets were
wrong** (they had been written for a 1-based preset convention, i.e.
`rn2(x) == (v - 1) % x`; `conftest.SeqRng.rn2` is `v % x`, so the
current file drew "case 2" where the comment said "case 1"):

- `test_erode_obj_grease_protection`: keep = `SeqRng(1)` (was 2),
  dissolve = `SeqRng(0)` (was 1).
- `test_erode_obj_blessed_resistance`: resist = `SeqRng(0)` (was 1),
  erode = `SeqRng(1)` (was 2).
- `test_erode_armor_picks_a_worn_piece`: `SeqRng(1)` (was 2 -- 2 is
  the SHIELD tier and nothing is worn there, so the `continue` would
  drain the rng and IndexError).
- `test_burnarmor_picks_a_worn_piece`: `SeqRng(1)` (was 2, same trap).
- `test_fire_trap_erodes_the_worn_armour`: `SeqRng(3, 1, 1, 1)` (was
  3, 2, 2) and `SeqRng(30, 4, 1, 1, 1, 1)` (was 30, 4, 2, 2, 2) -- the
  same off-by-one on the `burnarmor` pick, and the lists are padded
  with spare 1s so they cannot run out before the torso tier comes up
  (how many draws the damage / trigger lead-in take is a port detail).
- `test_destroy_arm_erodes_and_stops_at_destruction`: `SeqRng(3, 0)`
  (was 4, 1) for hits = rn2(4)+1 = 4, and `SeqRng(0, 0)` (was 1, 1 --
  rn2(4)=1 means TWO hits, i.e. two messages and oeroded 2).
- `test_mkobj_erosions_generates_the_proof_flag`: one spare draw added
  to both SeqRngs (`SeqRng(0, 7)` and `SeqRng(50, 80, 9, 1, 500, 7)`)
  because C's greasing roll `if (!rn2(1000))` sits OUTSIDE the
  proof/erosion if-else -- an erodeproof item can still generate
  greased, so the docstring's "skips the erosion / grease rolls" was
  wrong; only the two erosion rolls are skipped.

One assertion was added: corrosion tests the SECOND counter, and
`arm_bonus(mail) == 4` now pins C's `greatest_erosion` (the max of the
two counters).  Docstrings were added for every test (branch order of
`erode_obj`, `burnarmor`'s towel + 5-way switch + fixed ostr names,
`erode_armor`'s `hurt`-is-the-ERODE_*-type, `destroy_arm`'s pool
order/hits/early break, `disintegrate_arm`'s candidate chain), plus a
note where pyhack legitimately differs from C:

- no `rknown` field, so a `oerodeproof` item reports the *known* form
  ("Your chain mail is not affected by oxidation.") from the first hit
  instead of C's one-time "Somehow, ... by the oxidation.";
- C's `impossible()` in `erode_obj`'s `default:` arm is a `ValueError`;
- no artifacts, so `disintegrate_arm` takes none of the
  `obj_resists(armor, 0, 90)` draws;
- the two `disintegrate_arm` lines use the item's name where C prints
  `cloak_simple_name` / `suit_simple_name` ("cloak" / "mail") -- a
  naming helper, not a rule (same class as `just_an`);
- the fire-trap test's "1d6" comment was d(2,4) in C (`dofiretrap`
  4241) and is now cited correctly.

`black` and `flake8` are clean on the file.
