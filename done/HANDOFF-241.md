# Archived: the Wave 241 status block + lessons (Wave 242's compaction)

The Wave 241 (poly arm / mon_poly) wave is DONE and verified -- read
CHANGES.md for the per-wave detail.  Archived from HANDOFF.md §2/§4.

## Status block (archived)

**Wave 241 (the `poly` arm / `mon_poly`) LANDED AND VERIFIED.**
`core/adarms.py`: `_ad_poly` (uhitm.c 3728-3774, the *mhitm* half) +
`_mon_poly` (mhitm.c 1121-1207, the monster-vs-monster half of
`mon_poly`) + the `AD_POLY` dispatch entry.  C's order: `negated =
mhitm_mgc_atk_negated(magr, mdef, FALSE) || magr->mspec_used`
(3733-3734 -- the negation `rn2(10)` is ALWAYS spent, BEFORE the
gate); else when `damage < mhp` (3766) the attack IS the polymorph:
`mon_poly` -- `resists_magm` returns the dice untouched; the `!rn2(25)`
system shock on a shapeshifter (the port's `pm_to_cham` row flag stands
in for C's `cham` field) speaks "<X> shudders!", adds `(mhpmax+1)/2`
to the dice and lands the WHOLE on defender NOW (`mhp -= dmg`, a
DamageEvent -- NOT a forced kill); else `newcham(mdef, NULL,
NO_NC_FLAGS)` -- on success the "turns into a <form>" line (the port's
`flags.verbose` is always on, so the freakish wording always runs) and,
when the ATTACKER can teleport, its `rloc(magr, RLOC_MSG)`; else the
nothing-happens tail (verbose-gated -- FALSE in the port, silent).
`mon_poly`'s return value becomes the damage and the arm sets `done` +
hitflags.  ONE `mhitm-ad` row CLOSED (the poly row in `core/uhitm.py`);
FOUR rows OPENED in `core/adarms.py`'s docstring (`display` /
`resistances` / the NEW `cham` / `hero-weapon`): ledger **1729 -> 1732
rows / 415 -> 416 tokens** (8 `mhitm-ad` rows remain: dren / sgld /
drin / slim / do_stone_u / dgst / sedu / ssex).  10 new pins; the
cham-gate mutation SURVIVED once (a chameleon is a shapeshifter) ->
`test_ad_poly_shock_needs_a_shapeshifter_defender` strengthened it.
Suite **4870 passed, 64 skipped**; mypy / flake8 / black clean.

## Lessons block (archived)

- **C's `mhitm_ad_poly` negation roll is ALWAYS spent**: C 3733
  evaluates `mhitm_mgc_atk_negated(magr, mdef, FALSE)` BEFORE the 3766
  `damage < mhp` gate, so EVERY poly pin budgets the `rn2(10)` first
  (even the lethal short-circuit and the mspec_used pins -- their
  empty-tail tripwire starts AFTER it).
- **`newcham` -> `newmonhp` draws AFTER the form pick**: a successful
  transformation's budget is the negation, the shock `rn2(25)`, the
  `rn1(SPECIAL_PM - LOW_PM, LOW_PM)` pick, then `newmonhp`'s HP roll
  (`rnd(4)` for a level-0 form -- the kobold).  Budget the HP roll or
  the SeqRng runs dry mid-arm.
- **C's `mon_poly` system shock is NOT a forced kill**: C 1166 does
  `mhp -= dmg` (the dice PLUS the `(mhpmax+1)/2` half) and only kills
  via DEADMONSTER.  The port rides a `DamageEvent(amount=dmg)` -- NOT
  the full-hp lethal idiom of the rust / decay kill arms.  A 30-hp
  chameleon shocked with d(1,6)=3 survives at 12.
- **The port's `flags.verbose` is ALWAYS on** (the standing no-options
  rule), so C's `verbosely = flags.verbose || !was_seen` (mon_poly
  1177) is TRUE and the freakish-metamorphosis wording always runs;
  the `was_seen` test only picks WHICH line (the 1180 "turns into" vs
  the 1185 "freakish metamorphosis" tail).
- **A mutation on a gate whose fixture SATISFIES the gate survives**:
  the cham-gate mutation (`return True`) passed because the chameleon
  IS a shapeshifter.  The strengthening pin uses a NON-shapeshifter
  (the goblin) with `rn2(25)=0` and asserts the shock did NOT fire (no
  "shudders!" line, the form pick still drawn).  Never pin a gate with
  a fixture that passes it either way.
- **`an()` already carries the article** -- `_indef` returns `an(name)`,
  NOT `f"{an(name)} {name}"` (that doubled the name: "a kobold
  kobold").
- **The port's `resists_magm` is the attack-type test** (a row that
  BREATHES / hits with AD_MAGM / AD_RBRE, the baby gray dragon) -- the
  Oracle's row (an AD_MAGM attack) is the magic-resistance fixture; a
  plain MR bit row does NOT resist magic.
- **The quantum mechanic's fixture id is `quantum_mechanic_0`** (the
  underscored kind) -- `make_monster` derives the id from the kind with
  `replace(' ', '_')`.