# Wave 256 -- archived status + lesson blocks

(Wave 257's compaction: Wave 256 is DONE -- read CHANGES.md for the
per-wave detail.)

## Status (Wave 256)

**Wave 256 (the swallowed-hero interactions, part 6 -- the mbodypart
ladder, the litroom swallowed arms, monflee's ustuck release, dobuzz's
uswallow head) LANDED AND VERIFIED.**  Step (a): the stale
`read.c 1934-1935 -- needs swallow` rows retired (the arm has been
LIVE since Wave 251).  Step (b): `mbodypart` (polyself.c 1971-2140)
ported into `core/mondata.py` -- the `BodyPart` IntEnum, the 13
part-name tables, `_NOT_CLAWS`, the full special-case ladder; seven
PM anchors added to `mondata_data.py` (PM_AMOROUS_DEMON / JELLYFISH /
KRAKEN / MASTODON / MUMAK / SHARK / VROCK) + the import fix.  The
litroom swallowed arms went LIVE (read.c 2504-2567): the darkening
"even darker in here" line, the lighting `digests` / `is_whirly` /
glistens ladder over `mbodypart(ustuck, STOMACH)`, and C's `no_op`
head (the swallowed clear-area walk is SKIPPED).  Step (c):
`monflee`'s ustuck release (monmove.c 472-473 + release_hero
360-372) -- `world` / `rng` keyword params, the release head runs
BEFORE the flee gate and RETURNS a generator; `_release_hero`
(expels when swallowed / unstuck + "You get released!" when stuck);
callers threaded (monmove._flee_bystander, were.new_were,
steal.stealgold x2, uhitm._known_hitum + C 626's `!engulfing_u`
gate + C 630-632's second release, scrolls._monflee_untimed).  Step
(d): dobuzz's uswallow head (zap.c 4816-4834) -- the swallowed
hero's zap hits `u.ustuck` through ZAP_EFFECTS + the "rips into"
line; the `type < 0` breath no-op pinned.  Ledger **1693 rows /
416 tokens** (`gas-cloud` NEW; `swallow` keeps 2 rows -- the mhitm
`_gulpmm` swap, the throw.py surface maw arm).  22 new pins
(`tests/test_swallow256_pins.py`); SIX mutation gates run, ALL
caught.  Suite **5044 passed, 64 skipped**; mypy / flake8 / black
clean.

## Lessons (Wave 256)

- **A generator-returning primitive keeps its callers compatible with
  a keyword default**: `monflee(mon, fleetime, first, fleemsg,
  world=None, rng=None)` returns `None` (the old behaviour) when no
  world is passed -- the pre-Wave-256 pins (test_anger x4) keep
  working untouched, and a caller with a world drives the returned
  release generator (`yield from` in a producer, `events.extend`
  in a list-returning function, a drain loop when the events are
  incidental).  C's release runs BEFORE the flee gate (472-473) --
  the port's `release = _release_hero(...)` assignment sits above
  the gate and the generator is RETURNED (not yielded) after the
  bookkeeping, so the caller's drive order is C's.
- **`expels`'s mnexto half needs the rng check**: `mnexto` ->
  `enexto` -> `good[rng.rn2(len(good))]` crashes on a None rng --
  the no-rng reduction (the engulfer stays put) is gated
  `if rng is not None` inside `expels`, and the scare-scroll walk
  (draw-free in C) passes None through.
- **The shape gate (`test_monster_shape.py`) rejects a `you(...)
  alias local**: `hero_u = you(world.hero)` then `hero_u.uswallow`
  fails -- the tokenizer only accepts the alias when the `you(` call
  is followed by `=` on the SAME line as the assignment target
  (the Wave-121 inverse rule).  Write `you(world.hero).field`
  inline at every read (three reads in the dobuzz head).
- **A stale module-ledger row is a row like any other**: the
  litroom docstring's `read.c 2504-2542` row was closed by the arm
  landing, but the MODULE-level ledger twin (scrolls.py 430) kept
  the count one high -- the strict recount caught it (the hand
  arithmetic said 1694, the tree said 1693; the TREE's truth won).
- **The dobuzz head's `type < 0` gate is the breath no-op**: the
  port's breamm passes a negative btype; the mutation (widening the
  gate to `< -100`) made the engulfer take a breath hit -- the pin
  asserts the empty batch AND the untouched hp.