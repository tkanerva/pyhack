# Wave 259 status + lessons (archived by Wave 260)

## Status (archived)

**Wave 259 (the mimic-reveal queue -- the seemimic arms across
mthrowu / mhitm / kick / uhitm) LANDED AND VERIFIED.**

- **mthrowu.py `ohitmon`**: the `ismimic` head (C 335: `m_ap_type &&
  != M_AP_MONSTER`), the miss-line gate (C 351), the damage arm's
  `seemimic` before the wake (C 380-381).  The potion arm's
  C 362-363 head stays under the deferred potionhit row.
- **mhitm.py**: the new `_pre_mm_attack` (C 40-72 -- per-actor
  m_ap_type -> seemimic, elif mundetected -> the `reveal` StatusEvent;
  the display tail is the standing no-op), wired into `_hitmm` (C 657)
  and `_missmm` (C 81); `_gazemm`'s own C 746-748 head (the S_MIMIC +
  != M_AP_MONSTER gate); `mdisplacem`'s seemimic arm (C 210-211) +
  `finish_meating` (C 215 -- the STALE `meateating` row closed).  The
  mattackm head's C 327-351 mundetected clear STAYS (C keeps it;
  pre_mm_attack re-clears at the hitmm/missmm sites -- idempotent).
- **kick.py**: `kickdmg`'s C 65-66 seemimic; `kick_monster`'s C
  162-175 reveal head after setmangry (seemimic + mundetected clear +
  "There is an <name> here." / "There is something hidden here." --
  C's a_monnam reduces to `an(mon.name)`, the canspotmon gate to the
  port's `can_see`).  The reveal's map_invisible / newsym pair stays
  deferred (re-tokenised rows at 170-172), so `hidden-monster` does
  NOT retire (its glyph-bookkeeping rows stay open).
- **uhitm.py**: `that_is_a_mimic` (C 6200-6276 -- the documented
  name-arm reductions: Blind / minvis -> generic "a monster";
  M_AP_MONSTER -> `an(mon.name)`; a sleeping / stuck OBJECT- or
  FURNITURE-shaped S_MIMIC -> `an("sleeping <name>")`; else
  `an(mon.name)`; the `omit_wait` prefix drop; seemimic on reveal) +
  `stumble_onto_mimic` (C 6281-6297 -- the stuck arm
  `ustuck is None and not mflee and dmgtype(mdata, AD_STCK) and
  distmin <= 1` as the m_next2u stand-in -> steed.set_ustuck; the wake
  rides the `wake` StatusEvent); the `_hitum` pre-roll stumble head
  (C 254-266's shape; the sensemon / glyph / Protection terms are
  named skips; the gate reduces to `not can_see`).

Ledger **1665 rows / 414 tokens** (FIVE `mimic` + EIGHT
`hidden-monster` rows closed, ONE re-tokenised, ONE `meateating` row
closed -- `meateating` RETIRES into LANDED_SYSTEMS).  16 new pins
(`tests/test_mimic259_pins.py`); EIGHT mutation gates -- SEVEN caught,
ONE masked (the mdisplacem seemimic over a NON-mimic defender:
`finish_meating`'s reset clears the same field -- STRENGTHENED with a
mimic-defender pin, which catches it).  Suite **5095 passed, 64
skipped**; mypy / flake8 / black clean.

## Lessons (archived)

- **A mutation can be MASKED by a LATER call that clears the same
  field**: the mdisplacem seemimic pin SURVIVED its neuter because
  `finish_meating` (C 215, called right after) clears `m_ap_type` for a
  NON-mimic defender too.  The fix is a STRENGTHENED pin over a MIMIC
  defender (whose disguise `finish_meating`'s `mlet != S_MIMIC` gate
  leaves intact) -- not a fake fixture.  When two arms clear the same
  state, pin the arm through a fixture the OTHER arm cannot reach.
- **The mhitm purity gate (tests/test_mhitm_purity.py) forbids ANY
  Monster-field write in core/mhitm.py** -- the mundetected clear in
  `_pre_mm_attack` must ride the `reveal` StatusEvent (the rules choke
  point applies it), NOT the in-place write.  A direct write fails the
  gate's AST scan.
- **A kick producer's non-yielded tail rides its RETURN value** --
  `run_effects` collects only the YIELDED batches; the "You kick the
  X." / anger lines ride the StopIteration.value, so a kick pin must
  use the `_drive_kick` pump shape (the Wave-249 discipline: collect
  the applied batches AND the return value).
- **The sandbox's `read_text` can lag the workspace** (the Wave-238
  lesson, re-confirmed): a sandbox ledger recount read a STALE
  mhitm.py and disagreed with the tree's own gate by one row.  The
  TREE's gate (`test_skip_markers.py`'s `iter_markers`) is the
  authority -- when a sandbox recount and the gate disagree, trust the
  gate and re-count through it.
- **`an()` carries the article**: never wrap an already-articled string
  in `an()` ("There an an Orc here.").  C's `There("is %s here.",
  a_monnam(mon))` reduces to `f"There is {an(mon.name)} here."`.
- **The `meateating` token retired** (mdisplacem's C 215
  finish_meating call closed its last row); `hidden-monster` and
  `mimic` stay alive (their display / glyph rows remain).