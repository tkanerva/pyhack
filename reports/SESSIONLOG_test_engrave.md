# Session log: `tests/test_engrave.py` (verified)

Verified against `src/engrave.c`
(`engr_at` 231-242, `make_engr_at` 408-458, `del_engr_at` 461-468,
`del_engr` 1666-1685, `wipe_engr_at` 271-291) and
`include/engrave.h` (the `engr_type` defines 26-32).  Every assertion
holds.  Changes: the false "3.6 E_PLAIN / E_PEN / E_SABER set" claim
in `test_the_engraving_types_are_this_nethacks` was dropped (no such
names exist anywhere in the tree) and replaced by the engrave.h
citation; docstrings added/corrected for `engr_at`'s head_engr walk,
`make_engr_at`'s delete-then-prepend one-node-per-square rule, the
`if (ep)` guard of `del_engr_at`, the port-level (non-C) out-of-bounds
guard, and the un-pinned default type.  One test was ADDED --
`test_each_square_keeps_its_own_engraving` (the C list holds many
nodes keyed by engr_x/engr_y; deleting one leaves the others).
