# feedback from review

(empty -- the two bugs the Wave-246/247 review named are FIXED IN THE
TREE and pinned, verified Wave 264:

1. the minion gate reads the EATER's isminion
   (`core/adarms.py` `_ad_dgst`: `magr.mtame and not magr.isminion`,
   the C 4550 comment at the site; pin:
   `tests/test_swallow257_pins.py::test_ad_dgst_minion_eater_gets_no_nutrition`);
2. `_mdamagem` reads `grow_up`'s return (`core/mhitm.py`:
   `_ptr, grow_events = grow_up(...)` then `if _ptr is None:
   agr_died |= M_ATTK_AGR_DIED` -- the `_ad_sedu_mhitm` idiom).

The review's POLISH items (the sgld message's `mdef.name` vs C's
`mon_nam`, the `_digestion_tail` wraith-ternary docstring, the
`corpse_chance` docstring's "DRAW-FREE" claim, the hitflag magic
numbers, the `PM_NAMES.index("green slime")` constant, the import
source consistency) are still open as polish -- take them when those
files are next touched, and pin the message wording if it moves.)