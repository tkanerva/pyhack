# HANDOFF archives -- the Wave 236 / 237 status blocks

Archived by Wave 239's compaction (both waves are DONE -- read
CHANGES.md for the per-wave detail).

**Wave 238 (the elemental mhitm arms: fire / cold / elec)
LANDED -- SUITE RUN PENDING.**  `core/adarms.py`'s `_ad_fire` /
`_ad_cold` / `_ad_elec` (uhitm.c 2520-2739's *mhitm* halves) + the two
helpers: `mondata.on_fire` (mondata.c 1411-1445, the fire-phrase
switch, with the ten `PM_` anchors in `core/mondata_data.py`) and
`monmove.golemeffects` (mon.c 5753-5780, the flesh / iron golem
reaction).  Each arm: the `mhitm_mgc_atk_negated` gate -> the phrase
line -> the `completelyburns` kill (`M_ATTK_DEF_DIED` + `done`) -> the
`resists_*` arm (`golemeffects`, damage zeroed) -> `destroy_items`
(added to the damage) -> `ignite_items` (fire only).  THREE `mhitm-ad`
rows CLOSED (fire / cold / elec in `core/uhitm.py`) and TWO rows OPENED
in `core/adarms.py`'s docstring for the deferred disjuncts (`resistances`
= the `defended()` test, `display` = the `shieldeff` flash; both
standing tokens): ledger **1730 -> 1729 rows / 415 tokens stand** (I
recounted it statically the strict way -- it matches the pin).  14 new
pins in `tests/test_adarms.py`; mypy / flake8 / black clean.  **The
whole-suite run was NOT done: `mypy_check__run_pytest` died with the
XPC connection error all session.**  Run it FIRST next session.

**Wave 237 (the monster-vs-monster attack-type family: core/adarms.py)
LANDED AND VERIFIED.**  The `mhitm-ad` family (uhitm.c 2280-4832) is
ported: `HitmonData` + `mhitm_adtyping` (the adtyp switch) +
`mgc_atk_negated` + 25 arms (phys / stck / wrap / plys / slee / conf /
halu / stun / rust / corr / dcay / acid / dise / pest / famn / samu /
heal / were / legs / ston / blnd / drst / drli / deth / ench).  New
`DrainLifeEvent` + `rules.apply_drain_life` (C 2501-2512); `_mdamagem`
drives the dispatch and honours `mhm.done` / `damage <= 0`.  The 15
arms needing missing machinery keep `mhitm-ad` SKIP rows (dren / fire /
cold / elec / sgld / tlpt / curs / drin / slim / slow / poly /
do_stone_u / dgst / sedu / ssex); the `adtyp-arms` token retired.
Suite **4827 passed, 64 skipped**; ledger **1730 rows / 415 tokens**;
four mutation checks, all caught.  Per-wave detail: CHANGES.md.
