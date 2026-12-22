# HANDOFF archive -- Waves 233-235 (status + lessons)

Archived by Wave 236's compaction.  Those waves are DONE -- read
CHANGES.md for the per-wave detail.

## Status blocks

**Wave 235 (`You.ux0`/`uy0` + the mthrowu URETREATING roll):
LANDED AND VERIFIED.**  `You.ux0` / `uy0` (C's `u.ux0` / `u.uy0`) are
written by `core.step._do_move` at C's hack.c 2780 site;
`core.mthrowu._uretreating` is C's macro (mthrowu.c 18-19) and
`thrwmu`'s 1255-1259 gate is live (a non-zero
`rn2(BOLT_LIM - distmin(mon, mux/muy))` roll returns; the autoreturn
arm's `always_toss` short-circuits it).  Ledger: **1750 -> 1749 rows,
417 -> 416 tokens**; the `hero-position-memory` token RETIRED to
LANDED_SYSTEMS.  Suite **4802 passed, 64 skipped** (2 new pins, 2
mutation checks caught).

**Wave 234 (the mcastu invisibility message arms): LANDED AND VERIFIED.**
`core.mcastu._invis_misdirected` is C's Invis disjunct of `cursetxt`
(mcastu.c 70-71) and `castmu` (220-221): `Invis && !perceives(m->data)
&& (mux != ux || muy != uy)` over the Wave-233 memory.  `cursetxt`
points "and curses in your general direction" and `castmu` suffixes
" at a spot near you" for an invisible hero the caster cannot perceive
standing off its memory.  Ledger: **1750 rows / 417 tokens stand** (the
two `invisibility` rows re-tokenised to `hero-disguise`; `invisibility`
keeps ONE row -- worn.c 994-1001).  Suite **4800 passed, 64 skipped**
(2 new pins, 2 mutation checks caught).

**Wave 233 (the hero-position memory: `Monster.mux`/`muy` + `set_apparxy`
+ the `should_see` test): LANDED AND VERIFIED.**
C's `mtmp->mux` / `mtmp->muy` (monst.h 96-97) are `Monster.mux` /
`Monster.muy` now, written by `core.monmove.set_apparxy` (monmove.c
2199-2268, at C's own `m_move` call site 1763) and read at every C
reader that used to read the hero's actual square (`m_search_items`
1347 / 1395-1397, `_finish_search` 1444, `mfndpos` 2288,
`monster_search_hook` 1877).  `_should_see` (monmove.c 1863-1865) is
live and gates C's track rewrite (1882-1890); `_appr_computation`
returns `(appr, should_see)` and now follows C 1859-1874: the
INVISIBLE-HERO arm is live (`should_see && Invis && !perceives(ptr) &&
rn2(11)` -- ten in eleven), and a fleeing blind / peaceful / bat
monster is reset to 0 (the port used to `return -1` early and skip the
block).  The m_move ALLOW_U rewrite reads the memory (2008-2011), the
`u_at` gate refreshes it (2013-2014) and the ALLOW_M arm gained C's
mux-muy disjunct (2024).  Ledger: **1752 -> 1750 rows, 417 tokens**
(six rows closed, the `invisibility` row 1868-1870 re-tokenised to
`hero-disguise`, four rows added: set_apparxy's `swallow` /
`displacement` pair and can_ooze / can_fog's `monster-items` / `poly`
pair; `hero-position-memory` keeps ONE row -- mthrowu.c 1255-1259,
which waits on `u.ux0`).  Suite **4798 passed, 64 skipped** (9 new
pins); mypy / flake8 / black clean; six mutation checks, all caught.

## Lesson blocks

**Wave 233 (the hero-position memory) lessons**

- **C's `mux`/`muy` is a MEMORY, not a copy of the hero**: a pet / a
  grabber / a monster whose memory already IS the hero's square
  re-reads the hero (no draw); a monster that cannot see (blind, or an
  invisible hero it cannot perceive) has `displ = 1` and only a
  1-in-3 `gotu` chance of the true square -- otherwise the memory
  wanders over `rn2(2 * displ + 1)` x2 per attempt until
  `_apparxy_ok` accepts a square (in bounds, not the monster's own
  unless displ == 2, reachable / wall-passing / an ooze-or-fog closed
  door, and `couldsee`).  C's do-while condition is the NEGATION of
  the accept predicate -- write it as an `_ok()` helper and read C.
- **`rn2(11)` is TRUTHY in ten of eleven**: `should_see && Invis &&
  !perceives(ptr) && rn2(11)` sets appr 0 when the roll is NON-ZERO.
  Contrast the stalker / bat arm, which is `!rn2(3)` (ZERO ->
  appr 0).  Reading the two neighbours carelessly inverts the gate (a
  mutation check caught exactly that).
- **C's `appr` block is an `if/else` on the CONFUSED arm only**: `appr
  = mflee ? -1 : 1` is set FIRST and the else-block (blind / invis /
  peaceful / bat) STILL runs, so a fleeing blind monster becomes a
  random walker.  The port's early `return -1` on `mflee` was a
  divergence that also skipped the draws.
- **A test that calls `m_search_items` / `monster_search_hook` /
  `mfndpos` directly must set `mon.mux, mon.muy` first** -- those
  functions read the memory (C's zeromonst default is `(0, 0)`, not
  the hero's square).  The mmove path sets it via `set_apparxy`
  (C 1763), so only the direct-call fixtures need the poke.
- **`_should_see` reads three things that all exist**: `could_see`
  (the hero's COULD_SEE matrix -- `vision_recalc` fills it; a bare
  `make_map` fixture needs `_fill_sight`), `Tile.lit` (default False)
  and `dist2 <= 36` (6 squares, SQUARED).  With every tile unlit the
  lit term is vacuously true, which is why the default fixtures work.
- **C's other `set_apparxy` call sites are NOT wired** (dochug 778,
  makemon 1394, mhitu 593, uhitm 5396, teleport 1702, dokick 109,
  dothrow 1017, mon.c 5535, dogmove 1356) -- m_move's own call is the
  one the m_move readers need.  mthrowu's `mux`/`muy` reads (1242,
  1255-1259) are the standing divergence; 1255-1259 also needs
  `u.ux0`.
- **A ledger row is only COUNTED when `SKIP:` starts the line** (after
  the indent and an optional `# `): `iter_markers`'s MAYBE_RE is
  `^\s*(?:#\s*)?SKIP:`.  A marker quoted mid-line is invisible to the
  ledger (a scan with a looser regex over-counts by ~4).
- **`tests/test_monster_shape.py`'s MONSTER_FIELDS** must gain the new
  `Monster` fields (`mux` / `muy` are MONSTER-group, not SHARED).

**Wave 234 (the mcastu invisibility message arms) lessons**

- **Check the token's WHOLE row set before retiring it**: the
  `invisibility` token looked like it closed with the mcastu pair, but
  a fourth row (worn.c 994-1001, core/worn.py) also carries it -- the
  oracle test fails with `added=['invisibility']` when the token is
  dropped from KNOWN_NEED_TOKENS while a row still uses it.  Grep the
  token across `core/` + `ui/` + `main.py` FIRST.
- **`_invis_misdirected` is ONE predicate with two readers**: the same
  `Invis && !perceives && (mux != ux || muy != uy)` clause is the
  cursetxt message ladder (mcastu.c 70-71) and the castmu suffix
  (220-221) -- a shared helper keeps the two from drifting.
