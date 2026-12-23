# HANDOFF status block, Wave 240 (archived at Wave 241)

**Wave 240 (the `curs` arm + the owed suite run + the Wave 239 mutation
checks) LANDED AND VERIFIED.**  `core/adarms.py`: `_ad_curs` (uhitm.c
3014-3096, the *mhitm* half) + the `AD_CURS` dispatch entry.  C's
order: the gremlin daylight gate (3061-3062) -> `!magr.mcan &&
!rn2(10)` (3063) -> `mdef.mcan = True` (3064) + the STRAT_WAITFORU
clear (3065) -> the `were_change` delegation for a non-human were
(3066-3067) -> the clay-golem kill (3070-3086: the two lines, the
lethal DamageEvent, `done` + hitflags 4) -> else the unseen "You hear
laughter." / `"<X> chuckles."` line (3089-3093).  TWO new ledger rows
in `core/adarms.py`'s docstring (`deafness` 3088, `pet-sadness`
3079-3080; both standing tokens), ONE `mhitm-ad` row CLOSED (the curs
row in `core/uhitm.py`): ledger **1728 -> 1729 rows / 415 tokens
stand** (9 `mhitm-ad` rows remain: dren / sgld / drin / slim / poly /
do_stone_u / dgst / sedu / ssex).

**The owed Wave 238/239 whole-suite run found 3 failures, all fixed by
re-grounding to C**: the two `test_mhitm.py` pyrolisk gaze pins did
not budget the `rn2(10)` negation + the `destroy_items` `rn2(5)` that
Waves 237/238 inserted (now `SeqRng(3, 3, 9, 4, 19)`), and the Wave
239 `_ad_tlpt` lethal "clamp" pin was pinning DEAD C CODE (the 2948
clamp sits behind the 2930 `damage >= mhp` disjunct) -- re-grounded as
`test_ad_tlpt_lethal_damage_short_circuits` and the unreachable clamp
dropped.  **The owed Wave 239 mutation checks ran** (5 gates, 2
survived -> 3 pins strengthened: `_ad_slow`'s STRAT_WAITFORU-wrapped
mspeed gate, `_ad_tlpt`'s `was_seen`, `mgc_atk_negated`'s
`verbosely`).  Wave 240's four mutations, all caught.  Suite **4860
passed, 64 skipped**; mypy / flake8 / black clean.