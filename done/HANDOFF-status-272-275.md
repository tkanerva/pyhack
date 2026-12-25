# HANDOFF status + lessons -- Waves 272-275 (archived Wave 276)

**Wave 275 (the mhitm_ad_stun family) LANDED.**
The §5 pick (a) item 6's stagger() call-site fold-in: C's
`mhitm_ad_stun` (uhitm.c 4387-4422) -- the mhitu half (`hitmu`: the
1-in-4 stun for the PRE-halving damage + the halving, C's order
kept: dice -> adtyping -> AC adjustment) + the mhitm half's
stagger-verb ladder (`adarms._ad_stun`: `makeplural(stagger(pd,
"stagger"))`, draw-free) + the passivemm AD_STUN arm (mhitm.c
1410-1418: the aggressor's passive stun LIVES -- the StatusEvent
intent + the verb line; the purity gate caught the first draft's
direct field write).  1 row CLOSED (`mhitm.c 1396-1402 -- needs
mon-stun`); the token keeps its other rows: ledger **1665 -> 1664
rows / 413 tokens**.  ONE new rn2(4) draw, AD_STUN-path only --
ZERO pins re-grounded.  8 new pins in
`tests/test_adarms275_stun_pins.py`; THREE mutations CAUGHT,
restores read-back-verified.  Suite **5221 passed, 64 skipped**;
mypy / flake8 / black clean.  (CHANGES.md's Wave-275 entry carries
the detail, incl. the stunned-monster turn lesson: C's dochug does
NOT skip a stunned monster's turn -- do NOT add a stunned-skip to
`step._monster_turn`; and the types.py "mstun does not exist yet"
comment is STALE.)

**The Waves 268-273 status blocks are archived to
`done/HANDOFF-status-268-273.md`** (those waves are DONE -- Wave
273: the passive / passive_obj hero defences, ledger 1653 -> 1668;
Wave 272: the misc_obj per-object arms; Wave 269: the steed joust
family; Wave 268: the first_weapon_hit conduct; read CHANGES.md for
the per-wave detail).

**The Waves 203-250 are DONE** -- their status + lesson blocks were
archived to `done/HANDOFF-status-*.md` / `done/HANDOFF-lessons-*.md`
(read CHANGES.md for the per-wave detail).  The standing facts they
carried (one line each): the hero-position memory (`Monster.mux` /
`muy` + `set_apparxy` + `should_see`), the mcastu invisibility arms,
`You.ux0` / `uy0` + the mthrowu URETREATING roll, the ball & chain,
the steed / minion / worm / were-creature / mcastu systems,
`core/botl.py` / `core/attrib.py`, the item-destruction /
disintegration waves, the `mspeed` / `minvis` states, the
hero-weapon damage pipeline (Wave 236), the mhitm arms (Waves
238-248), the `martial()` kick family (Wave 249), the swallow system
(Wave 250) and the swallowed-hero interactions (Waves 251-256).

## Wave 273 (the passive / passive_obj hero defences) lessons

- **A new draw at a shared call site shifts EVERY downstream pin**
  (the Wave-212 lesson, re-confirmed at scale): the trailing rn2(3)
  live-half gate of `_passive_events` re-grounded 17 pins across
  SEVEN test files.  The fix shape: append ONE preset to each
  affected SeqRng / TracingRng (the gate's "out" value 3), and for a
  monster whose first AT_NONE slot carries dice (the floating eye's
  0/70), budget the passive dice draws BEFORE the gate (the
  `_stagger_draws(mon)` helper shape).
- **The Tracer probe is the only reliable draw-budget source**: the
  first pin draft guessed the budget and missed the passive damage
  roll's width.  One Tracer run showed the exact order.
- **A hand-built item needs its REAL otyp for erosion**: `otyp=0`
  made `erosion_matters` / `is_rustprone` answer False.
- **`mdamageu` APPLIES (it must not be yielded through the pump)**:
  the passive arms emit bare typed DamageEvent intents instead.

## Wave 272 (the misc_obj per-object arms) lessons

- **A resistance can MASK a gate mutation twice over**: the mutation
  fixture must differ on the ONE axis under test.
- **C's `break` vs `return` inside a hit arm is observable**.
- **A lone-item fixture MASKS useup-vs-useupall**.
- **The port's `ObjectType` (core.types) has NO VENOM member**.
- **The acid venom's dmgval spends TWO draws**.
- **A previous session's post-mortem fixture facts can be wrong**:
  verify every anchor with one grep before writing the fixture.

## Wave 269 (the steed joust family) lessons

- **A jousting hit logs the conduct ITSELF** (C 1550-1551).
- **The joust line REPLACES the ordinary hit line** (`hmd.hittxt =
  True`, C 1566) -- pin BOTH halves.
- **A dead-pick survey is a wave-defining fact**: verify a pick's
  CALLER is live before committing a wave to it.
- **The `unsolid` / `obj_resists` lance-break lottery stays a skip**.

## Wave 275 lessons (short)

(1) The mhitm PURITY gate (`tests/test_mhitm_purity.py`, an AST scan)
catches in-place Monster field writes in `core/mhitm.py` -- emit the
StatusEvent intent instead.  (2) `conftest.SeqRng` returns presets
VERBATIM and `_passivemm`'s gate is `if _rn2(rng, 3):` -- the arms
run on a NONZERO roll.  (3) The C fact worth keeping:
`Monster.stunned` IS live for monsters; C's dochug does NOT skip a
stunned monster's turn.

**The lesson blocks of Waves 200-271 are archived to
`done/HANDOFF-lessons-*.md` / `done/HANDOFF-status-*.md`** (read
CHANGES.md for the per-wave detail).