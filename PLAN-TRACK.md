# PLAN-TRACK.md — the tracking wave (the hero tracks + the monster `mtrack` memory)

**Status: LANDED (this wave).**  C's whole tracking system landed in
one wave: `src/track.c` (the hero's footprint track: `initrack` /
`settrack` / `gettrack` / `hastrack` -> `core/track.py`), the
per-monster `mtrack` memory (`mon_track_add` / `mon_track_clear`,
monmove.c 76-92 -> `core/monmove.py` + `Monster.mtrack`), and every
reader C has: the `m_move` goal-rewrite + backtracking lottery
(monmove.c 1882-1890 / 1961-1967), the `dog_move` follow-goal
gettrack + backtracking lottery (dogmove.c 613-643 / 1248-1254) and
the `monflee` tail clear (monmove.c 528-529).

## 1. C ground truth (the spans this wave ported)

- **track.c 14-72** — the hero's track: `UTSZ 100`; `settrack()` is
  gated on the hero NOT wearing a ring of stealth, grows `utcnt` to
  UTSZ and wraps `utpnt` (C stores the ring position; the port's list
  never wraps — the head slice carries it), stamps the hero's
  position, and C's `utpnt++` PAST UTSZ leaves one entry at index
  UTSZ outside the array (never written, never read — the port's
  slice-of-100 is equivalent).  `gettrack(x, y)` walks the stored
  entries from NEWEST to oldest (C: `tc = &utrack[utpnt]; cnt--;`
  pre-decrement — with utpnt == 0 C reads index UTSZ, the unwritten
  slot; the port's newest-first walk over the stored slice is the
  C-faithful reading) and answers (C 54-55: `if (ndist <= 1) return
  (ndist ? tc : 0)`): an ADJACENT track square (distance exactly 1,
  the king-move metric — the hero is right there) is THE answer; a
  track square ON x,y (distance 0 — the caller's own square) answers
  NULL and the walk STOPS; a FAR one keeps the walk going; no track
  at all answers None.  `hastrack(x, y)` is the plain membership test.
- **monmove.c 76-92** — `mon_track_add` shifts the 4-deep
  (`MTSZ`, monst.h 116) memory and stamps index 0; `mon_track_clear`
  zeroes it.
- **monmove.c 528-529** — `monflee`'s tail: "ignore recently-stepped
  spaces when made to flee" — the clear runs on EVERY monflee, even
  an already-fleeing one (outside the `!first || !mflee` block).
- **monmove.c 1882-1890** — the `m_move` goal rewrite: when the
  monster did NOT see the hero (`should_see`, dead in the port: no
  light-source state -> always false) and `can_track(ptr)`
  (mondata.c 621-628 — the Excalibur arm dead, no artifacts; the
  live test is `haseyes`), a found hero track becomes the goal
  (`ggx/ggy`), and the selection loop then walks toward the HERO's
  last footprint instead of the hero.
- **monmove.c 1961-1967** — the backtracking lottery: for `appr != 0`
  every candidate equal to `mtrack[0..MTSZ-1]` skips with
  `rn2(4 * (cnt - j))` (j is the memory index — C's walk stops at
  MTSZ through the array bounds).
- **dogmove.c 613-643** — the `dog_goal` follow arm: hero on the
  goal square + `!in_masters_sight` (dead: the `u.ulegion` flag, no
  legions) -> `gettrack(omx, omy)`; a hit replaces the goal AND
  clears `edog.ogoal`; a MISS falls through to the remembered-goal
  reuse arm (`ogoal.x/y`, the Wave-80 port) — C's reachability note:
  with an empty track `gettrack` never hits, so the reuse arm needs
  a track entry near the goal that is not itself near the dog (the
  port's newest-first walk reaches the same entries C does).
- **dogmove.c 1243-1254** — the pet backtracking lottery: the gate is
  `!mleashed && distmin(mon, hero) > 5` (the leash arm dead), `k` is
  the edog pet's `uncursedcnt` else `cnt` (the port's `len(poss)`),
  and the walk is `j < MTSZ && j < k - 1` (C's own guard — the
  edog-pet variant can stop at ONE memory slot when `uncursedcnt` is
  1), with the `rn2(MTSZ * (k - j))` lottery.

## 2. Port shape (the divergences, each justified)

- **`World.utrack: List[Pos]`** (newest LAST) + `World.utpnt` (the
  C `utpnt++`-past-UTSZ counter, for the `gettrack` walk).  The
  World owns it the way it owns `ident` / `mon_state` (C's NEARDATA
  globals; the architecture: all state in the World).
- **`Monster.mtrack: List[Pos]`** (newest FIRST, max 4 — C's shift
  order).  The shape ledger's SHARED group carries it (the tripwire:
  C's struct monst).
- **The `settrack` gate** reads the hero's worn rings (the
  `owornmask` RIN_STEALTH bit — C's `uleft/uright->otyp` walk is the
  same state through the inventory).  The stealth ring is unported,
  so the gate is stock-true today and stays live.
- **The `settrack` writer site**: C's moveloop round block
  (allmain.c 243, between `maybe_generate_rnd_mon` and `svm.moves++`
  — i.e. after the hero's action and the monster phase).  The port's
  step() is one round per call, so it sits after the monster phase,
  beside `refill_movement`, and stamps the hero's POST-action square
  (C's `u.ux/u.uy` at that point are the post-move ones).
- **`monflee`'s clear**: the port's flee writers today are
  `scrolls._seffect_scare_monster` (the only one); the clear rides
  it.  A full `monflee` port (the message ladder, the VROCK gas
  cloud) stays its own wave's item.
- **`dog_goal`'s goal-clear writer** is a documented channel
  exception: `dog_goal` writes `edog.ogoal` itself today (the
  Wave-80 precedent — the producer-purity rule applies to the
  event-yielding family, and dogmove's wave landed before the
  purity waves; the field write stays local).
- **`in_masters_sight`** is dead (the port has no `u.ulegion`); the
  arm's gate reduces to the follow-arm shape C has.
- C's `save_track` / `rest_track` (track.c 74-105) are the save-file
  serialisers — the port has no save format; named skips.
- C's `vault.c 230` / `makemon.c 896` (clone) / `teleport.c 1683`
  (`rloc_to`'s tail) `mon_track_clear` callers: no vaults; `clone_mon`
  is the genesis residue (PLAN-MAKEMON phase F); `rloc_to`'s clear is
  wired (one line, inside the move).

## 3. Named skips (each with its C span)

- track.c 74-105 — `save_track` / `rest_track` (no save format).
- mondata.c 625 — `can_track`'s Excalibur arm (no artifacts).
- dog.c 453-459 / 915-927 — the `mtrack`-slot OVERLOADS of the
  migration system (the `mon_arrive` half stays unported — the
  catchup wave's note; the port's 4-slot memory is the plain
  backtracking memory C's readers use).
- wizcmds.c 1596-1599 / dog.c 366-391 — the wizard-mode and
  migration readers (dead).

## 4. The bug the mutation checks caught (the `goto nxti` shape)

The first port of both backtracking lotteries used a `break` inside
the memory loop to signal the skip -- but the `break` only exited the
MEMORY loop, never the candidate loop: the remembered square was
never actually skipped (the mutation check on the mmove arm turned
NOTHING and the pin exposed it).  C's `goto nxti` (monmove.c 1966 /
dogmove.c 1253) skips the WHOLE candidate.  The port now rides a
`skip_sq` flag and `continue`s the candidate loop -- the C shape.

## 5. Draw discipline

The wave adds TWO new lottery sites, both C's own and both gated:
the `m_move` backtracking `rn2(4 * (cnt - j))` (only for `appr != 0`
candidates on a remembered square) and the `dog_move` one
(`rn2(MTSZ * (k - j))`, only >5 tiles from the hero).  `gettrack` /
`hastrack` / the writers are draw-free.  Pinned streams that never
walk a monster back onto its own memory do not move; the new pins
carry their dice explicitly.  No pinned `SeqRng` budget moved (the
whole suite stayed green across the wave).

## 6. Fixture facts the wave forced (for the next round)

- a `m_move` walk fixture with a tracked hero (table row + `mdata`)
  now walks toward the hero's FOOTPRINTS — an empty or stale track
  keeps the hero goal; a fresh one re-aims the walk.  The goal
  rewrite rides INTO the search (C's arm rewrites the same `ggx/ggy`
  the search reads, monmove.c 1882-1890 before 1908): the port
  threads it through `monster_search_hook`'s new `goal` parameter
  (C's `*ggx` at the gate) and `m_search_items`'s `goal` parameter is
  C's incoming `*ggx` — the hero's square stays the `mux/muy`
  stand-in for the radius test (1347) and the finish rewrite (1444).
- the `dog_goal` reuse-arm reachability note above: the ogoal-reuse
  pins need a track entry near the goal and not near the dog (or no
  track at all for the FARAWAY arm).
- the shape ledger (`tests/test_monster_shape.py`) carries
  `mtrack` in its SHARED group — the tripwire fired on the add.
- the dog-walk fixture's rng shape: a `_WalkRng`-style rng (every die
  answers its range's MAXIMUM except the first preset) keeps the
  wander arms silent and the walk deterministic — the backtracking
  die is the FIRST die a >5-tile walk spends (the hunger head, the
  IS_ROOM arm and the food scan are all draw-free or
  short-circuited on the all-floor fixture).
- `MoveCommand(0, 0)` is NOT a wait: the step resolves it to the
  hero's own square and the melee arm fires (a draw).  A no-op turn
  is `WaitCommand()`.
- the port's `ScrollType` member is `SCARE_MONSTER` (no `SCR_`
  prefix; the `O.SCR_SCARE_MONSTER` otyp constant keeps the C name).

## 7. Mutation checks (each restored, re-verified)

- the m_move goal-rewrite gate neutered (`if False and can_track`):
  exactly the goal-rewrite pin red (the walk aimed at the hero
  instead of the footprint).
- the m_move backtracking lottery neutered (`and False`): exactly the
  mmove backtracking pin red (the remembered square was kept).
- the dog_move backtracking lottery neutered: exactly the dog
  backtracking pin red.
- the dog_goal gettrack head neutered (`cp = None`): exactly the
  gettrack-head pin red (the goal fell through to the ogoal reuse).
- the step's settrack writer neutered (`if False:`): exactly the
  step-stamp pin red.
- the monflee tail clear neutered: exactly the scare pin red.
- the rloc_to clear neutered: exactly the rloc pin red.

The mmove backtracking mutation FIRST turned NOTHING — the fixture's
remembered square was not the one selected; the redesigned fixture
(the hero straight down, the memory the nearest candidate) made the
pin discriminate, and the SAME check exposed the real `goto nxti`
bug (§4).