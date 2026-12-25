# Wave 257 status + lessons (archived by Wave 260)

**Wave 257 (the REVIEW.md fixes + the swallow token's retirement --
the surface maw arm, the gulpmm mswallower window) LANDED AND
VERIFIED.**  Step (a): the three REVIEW.md entries landed -- (1) the
`_ad_dgst_mhitm` pet-nutrition gate reads the EATER's `magr.isminion`
(C 4550), not the victim's M2_MINION row flag; (2) `_mdamagem`'s
unconditional `grow_up` tail now grows the `M_ATTK_AGR_DIED` bit on a
NULL return (C 1115-1116, the `_ad_sedu_mhitm` idiom); (3) the minors
-- the C 4542 `DEADMONSTER(magr)` re-read, the sgld message re-grounded
to `_monnam(mdef)` ("the Orc" -- C's `mon_nam` under the `canseemon`
gate is ARTICLE_THE and `do_it` needs `!canspotmon`, do_name.c
863/876; the previous session's "from it." note was WRONG, the
pin re-grounded), the two docstring fixes.  Step (b):
`surface()` (throw.py) gained the `(world, pos)` signature + the
swallowed-hero maw arm (dungeon.c 1766-1770: "maw" / "husk" /
"nonesuch" over `is_animal` / `digests` / `enfolds`); the five callers
threaded; the `dungeon.c 1766-1770 -- needs swallow` row CLOSED.  Step
(c): `_gulpmm` (mhitm.py) sets `world.mswallower` +
`world.suppress_boom` around the `_mdamagem` call (C 909-911, the
`uhitm._engulf_mhitm` precedent -- the swallowed AT_BOOM defender's
blast is CONTAINED), reset in a `finally`; C's position swap (894-907)
is a NAMED DIVERGENCE (display bookkeeping only); the
`mhitm.c 900-912 -- needs swallow` row CLOSED.  Step (d): the
`swallow` token RETIRED (its last two rows closed -- LANDED_SYSTEMS +
out of KNOWN_NEED_TOKENS in the same commit; the oracle test's
unlanded control moved to `mimic`).  Ledger **1691 rows / 415
tokens**.  11 new pins (`tests/test_swallow257_pins.py`); FIVE
mutation gates run, ALL caught.  Suite **5055 passed, 64 skipped**;
mypy / flake8 / black clean.  REVIEW.md emptied.


**Wave 257 (the REVIEW.md fixes + the swallow token's retirement)
lessons**

- **A `mon_nam` / `Monnam` call site's rendering depends on the
  VISIBILITY gate around it**: C's `mon_nam(mdef)` under a
  `canseemon(mdef)` gate (uhitm.c 2842-2844) is ARTICLE_THE and
  `do_it` needs `!canspotmon` (do_name.c 863/876) -- so the line can
  NEVER answer "it"; the port's rendering is `_monnam(mdef)` ("the
  <name>").  A previous session's note claimed "from it." -- WRONG;
  the pin was re-grounded to "from the Orc."  Read the gate, not the
  macro name, before re-grounding a name pin.
- **The unconditional `grow_up` tail's NULL is the AGR_DIED arm**
  (mhitm.c 1115-1116): every monster kill through `_mdamagem` feeds
  the eater experience, and a NULL return (the G_GENOD growth death,
  the flat-stat no-row reduction, the dead-eater arm) grows the
  `M_ATTK_AGR_DIED` bit -- the `_ad_sedu_mhitm` idiom
  (`if _ptr is None: agr_died |= ...`).  The draw stream EXPOSES it:
  a spore killed inside an engulfer now spends the grow_up victim-arm
  die (the pin's SeqRng budget grew by one).
- **A signature change to a shared primitive re-grounds EVERY direct
  call site, tests included**: `surface(typ)` -> `surface(world, pos)`
  (the maw arm reads the hero's square) touched five core callers AND
  the test_throw terrain pin (which called `surface(TerrainType...)`
  directly -- re-grounded to the `(world, pos)` shape).  Grep the
  whole tree (core + tests) before renaming a helper's signature.
- **Retiring a token re-grounds the oracle test's synthetic fixtures**:
  the `swallow` token entered LANDED_SYSTEMS, so
  `test_retired_finds_the_rows_whose_machinery_landed`'s "not landed"
  control token had to move off it (to `mimic`) -- the same-commit
  rule's third touchpoint (the map, the tuple, the test fixtures).

## Wave 257 tooling notes (archived)

**Wave 257 tooling notes** (the field guide continues):

- **`filesystem__edit_file` is ALL-OR-NOTHING across the whole
  `edits` list**: when one edit's `oldText` does not match, NONE of
  the edits are written -- and the error's "closest text" shows the
  file's CURRENT line numbers (after the edits already applied in a
  PREVIOUS call).  Copy the `oldText` from the error's closest-text
  dump, not from memory; a line that wraps mid-token (``you(...`` /
  `you(...)`) must be copied character-exact.
- **Do NOT pair `filesystem__append_file` / `edit_file` / `write_file`
  with another tool call in the same block** -- the second call's
  markup leaks into the file as garbage (the ADDITIONAL_INFO rule).
  File writes go ALONE.
