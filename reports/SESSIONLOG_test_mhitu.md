# Session log: `tests/test_mhitu.py` (verified)

Ground truth read: `src/mhitu.c` -- `hitmsg` 28-81, `missmu` 85-100,
`mswings_verb`/`mswings` 104-141, `mpoisons_subj` 144-159,
`getmattk` 310-440, `mattacku` 491-930 (the to-hit block 708-724 and
the attack switch 768-930), `u_slip_free` 1045-1085, `magic_negation`
1087-1137, `hitmu` 1143-1267, `explmu` 1589-1664, `could_seduce`
1929-1981, `passiveum` 2435-2613; `src/uhitm.c`
`mhitm_mgc_atk_negated` 78-95, `mdamageu` 1900-1927,
`mhitm_ad_drli` 2445-2518, `mhitm_ad_drst` 3122-3165,
`mhitm_ad_drin` 3168+, `mhitm_ad_phys` 3981-4127, `mhitm_adtyping`
4782-4832, `mhitm_knockback` 5247-5307; `src/attrib.c` `poisoned`
315-400; `src/calendar.c` `midnight` 222-226; `src/do_wear.c`
`find_ac` 2473-2525; `include/hack.h` 1555 (`AC_VALUE`);
`include/monattk.h` 103-112 (`M_ATTK_MISS` = 0, `M_ATTK_HIT` = 1);
`include/monsters.h` goblin 727-733, wood nymph 702-708, centipede
948-955, yellow light 1169-1179, zruty 1195-1202, wraith 2336-2344;
`include/objects.h` 422-442 (the ARMOR/HELM/CLOAK field order) with the
`a_can` column of plate 556-558, chain 577-579, leather armor 595-597,
leather jacket 598-600, elven cloak 615-616, oilskin cloak 623-625,
helmet 476-478, small shield 653-655, leather gloves 686-688, low boots
699-701.

**Every remaining assertion now holds against the C source.**  Seven
`SeqRng` presets were wrong (all of them the stale *1-based* convention
this file's comments used); everything else was docstrings/citations.

## Corrections made (assertions that were wrong)

All of these are the `SeqRng` 0-based trap (`rn2(n) == value % n`):

* `test_u_slip_free_greased_cloak_sheds_a_hug` -- "grease roll preset 2
  -> rn2 1 -> keeps" was 1-based thinking: `SeqRng(2).rn2(2)` is **0**,
  and C's `!rn2(2)` (1077) then wears the grease off, which clears
  `cloak.greased` and appends a second message -- both assertions would
  have failed.  Preset is now `SeqRng(1)`.
* `test_u_slip_free_cloak_suit_shirt_fallback` -- all three cases used
  `SeqRng(2)`; the last one asserts exactly ONE message, so the
  spurious "The grease wears off." would have failed it.  All three are
  now `SeqRng(1)`.
* `test_u_slip_free_brain_drain_is_parried_by_the_helmet` -- `SeqRng(2)`
  -> the same extra message broke the one-message assertion; now
  `SeqRng(1)`.
* `test_u_slip_free_cursed_gear_fails_one_third` -- the docstring said
  "the protection fails when `rn2(3) == 0` (preset 1 -> 0)", but
  `SeqRng(1).rn2(3)` is **1** (the protection *holds*), so the
  `slipped is False` assertion was inverted.  Now `SeqRng(0)`.
  The second half (`SeqRng(2, 2)`) hit the same grease trap
  (`rn2(2) == 0` -> grease gone, `cloak.greased is True` fails); it is
  now `SeqRng(2, 1)` (rn2(3)=2 holds, rn2(2)=1 keeps the grease).
* `test_u_slip_free_grease_wears_off` -- `SeqRng(1)` gives `rn2(2) == 1`,
  i.e. the grease *stays*; the test wants the wear-off.  Now `SeqRng(0)`.

## Strengthened / corrected comments

* `test_getmattk_substitutes_repeated_disease_with_stun` -- added
  `assert d2.adtyp == AD_DISE`: C writes the substitute into the
  caller's `alt_attk_buf` (344-346), never into `mons[]`, and without
  the new line the following `is d2` check would still pass if the port
  mutated the species row in place (which would poison every later
  turn).  Docstring now states the full C condition (also AD_PEST /
  AD_FAMN, and the requirement that the previous slot carry the same
  adtyp).
* `test_adtyp_to_damage_mapping` -- the comment "the 'weird' contact
  effects fall back to plain melee damage" sat directly above
  `assert adtyp_to_damage(AD_ACID) == DamageType.ACID`, which says the
  opposite.  Replaced with the real mapping notes (AD_DRST/DRDX/DRCO
  share `mhitm_ad_drst`; AD_DISE has no port type and lands on POISON).
* `test_mattacku_stops_when_hero_falls` -- the comment claimed
  "tmp = 5 + 10 + 9 = 24" (the zruty's *species* level), but `_typed`
  leaves `Monster.m_lev` at its default 0, so the port's threshold is
  15.  The assertion is unaffected (a roll of 5 hits either way); the
  comment now says so and `_typed`'s docstring explains the m_lev
  default.
* `test_mattacku_geared_hero_uses_effective_ac` -- "the same number the
  old raw-AC formula gave" was misleading: the raw `hero.ac` (10) would
  have given 20; 15 only matches the *demo* hero's flat AC 5.

## Documentation only (assertions untouched)

* module docstring: the producers are pure, but `u_slip_free` does write
  `obj->greased = 0` back (as C does); plus the to-hit formula, the
  ground-truth line numbers and the explicit 0-based preset rule.
* `test_hitmu_produces_damage_event_and_message`: damage rolled inside
  hitmu (1187), `mdamageu` at 1258, AT_BITE verb "bites" (44-46).
* `test_hitmu_disease_bite_adds_a_poison_status`: C is `!rn2(8)` then
  `poisoned(buf, A_STR, <species>, 30, FALSE)` (uhitm.c 3154-3157) --
  `poisoned()` has **no duration**, it rolls `rn2(30)` into
  deadly/hp/attribute damage.  The port's `poison` StatusEvent with a
  `rnd(20)` duration is a pyhack model (test_rules.tick_actor bills
  1 hp/turn), so the two presets (damage, duration) are the port's.
* `test_hitmu_negative_ac_reduces_damage`: 1205-1212, `rnd(-u.uac)`
  after the damage roll, floored at 1.
* `test_missmu_plain_and_near_miss`: C's text is `"%s %smisses!"` with
  "just " only when `nearmiss && flags.verbose`; pyhack adds the
  "🛡️ " prefix and a "you", and drops C's could_seduce branch
  ("pretends to be friendly", 93-94).
* `test_explmu_blinds_and_self_damages`: `tmp` doubles as the blindness
  duration, the `rnd(tmp /= 2)` draw is behind the `mon_visible`
  short-circuit, and an AD_BLND exploder dies through `mondead`
  (1660-1661) -- C has no self-damage there, so the self-DamageEvent is
  the port's way of expressing the death.
* `test_could_seduce`: returns 0/1/2; `genagr == 1 - gendef` decides
  between 1 and (nymph only) 2, so the answers here rely on the port's
  male default; the untyped-defender case is a port guard.
* `test_mattacku_*`: goblin `LVL(0, 6, 10, 0, -3)` AT_WEAP 1d4, hit
  needs `tmp > rnd(20 + i)`; ties are near misses.
* `test_mattacku_undead_at_midnight_deals_double_damage`: wraith
  `LVL(6, 12, 4, 15, -6)` AT_TUCH/AD_DRLI 1d6, M2_UNDEAD; the second
  `d(1,6)` is added into the SAME damage figure (1188-1189);
  `midnight()` is `tm_hour == 0` (calendar.c 222-226); AD_DRLI's 1-in-3
  `losexp` (uhitm.c 2482-2484) does not change the damage and is not
  modelled.
* `test_mattacku_negative_ac_rolls_ac_value_first`: `AC_VALUE` macro
  (hack.h 1555) and the per-piece a_ac of the gear (10 - 10 - 2 = -2),
  plus find_ac's ring-of-protection `spe` subtraction.
* `test_magic_negation_table`: MAX of `a_can` over `W_ARMOR`, +2 for an
  amulet of guarding (else +1), capped at 3, 0 without extrinsic
  Protection; lists the a_can values.
* `test_u_slip_free_*`: the `uarmc -> uarm -> uarmu` chain, the
  AT_ENGL early return, the AD_DRIN -> `uarmh` override, the cursed
  `rn2(3)` short-circuit and the oilskin/oc_name_known naming nuance.
* the PLAN-ARMOR.md section header now lists C's real call sites
  (`mhitm_ad_drin` 3232, `mhitm_ad_stck` 3380, `mhitm_ad_phys`'s
  AT_HUGS 4025; `mhitm_mgc_atk_negated` 86, `insight.c` 1800).
* `test_step_flat_monster_keeps_simple_path`: the flat-stat fallback is
  pyhack-only (C always attacks through mattacku).

## Not verifiable here

`core/` contains only `types.py`, so nothing imports and nothing runs:
whether the port reads `Monster.m_lev` or `mdata.mlevel` for the
to-hit differential, whether its poison duration really is `rnd(20)`,
whether it rolls the 1-in-8 poison gate, and the exact wording of the
"misses you" message are port decisions.  No assertion was changed on
those grounds.
