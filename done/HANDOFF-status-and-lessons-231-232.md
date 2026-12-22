# HANDOFF archive: the Waves 231-232 status + lesson blocks

(Wave 233's compaction.  These waves are DONE -- read CHANGES.md for the
per-wave detail; the blocks below are the verbatim HANDOFF text.)

## Status blocks

## 2. Status

**Wave 232 (the hero-invisibility state): LANDED AND VERIFIED.**
`core.props.hero_invis(world)` is C's `Invis` (youprop.h 198) -- the
QUERY is the state (`has_property(hero, Prop.INVIS)`: the intrinsic
half in `you(hero).intrinsics`, the polymorph.py 264 write, and the
worn half `worn_properties` derives; the BInvis block bit is the
unported UP_BLOCKED half).  Its readers: `core.shk`'s u_entered_shop
Invis head (shk.c 799-809: "senses your presence." + the verbalize
line; the 804-807 Deaf alternate is a `deafness` row) and block_door's
C 5838-5839 insert (" senses your motion and"); `core.vision`'s
`m_can_see_u` is C's `m_canseeu` (vision.h 50-53) now --
`(!Invis || perceives(m->data)) && !Underwater && couldsee(...)`.
Ledger: **1753 -> 1752 rows, 417 tokens** (block_door's row closed, the
two 799-809 rows re-tokenised to `deafness`; `invisibility` keeps four
rows -- monmove 1868-1870 and the two mcastu message arms).
Suite **4790 passed, 64 skipped** (3 new pins); mypy / flake8 / black
clean; the hero_invis -> False mutation caught all three.

**Wave 231 (the crystal-ball parity wave): LANDED AND VERIFIED.**
`core/detect.py`'s `use_crystal_ball` is C's detect.c 1205-1368 shape
now: the blind refusal via `the(xname(...))`; the impairment ladder;
the Hallucination arm (`nomul(-rnd(charged ? 4 : 2))` + `multi_reason`
"gazing into a Magic 8-Ball (tm)" + the silent `nomovemsg = ""`, the
funky haze, the rnd(6) psychedelic ladder); the flags.verbose line and
the quitchar gate (decl.c 96's `quitchars` = `" \r\n\033"`, with the
space exempt -- `def_monsyms[S_GHOST].sym`); "You peer into <the>...";
the gazing delay `nomul(-rnd(charged ? 10 : 2))` + "gazing into a
crystal ball" + the silent `nomovemsg`; the uncharged "The vision is
unclear." arm; the charged ladder; and the shared
`_crystal_ball_implode` (C's `implode:` label, 1320-1326).  TWO
C-fidelity fixes rode with it: the impairment gate is C's `rnd(oops) >
ACURR(A_INT)` -- the port drew `_rnl(rng, oops) > INT`, one die short
(now `>=`) -- and `crystal_ball_vision`'s tail fires on C's NON-ZERO
`ret` (the port had it inverted).  Ledger: **1753 rows stand, 418 ->
417 tokens** (the `multi-turn` row closed; one `hero-gender` row added
-- the poly_gender() word of the psychedelic ladder; `multi-turn`
entered LANDED_SYSTEMS in the same commit).  Suite **4787 passed, 64
skipped** (8 new pins, the rest re-grounded); mypy / flake8 / black
clean; five mutation checks, all caught.

## Lesson blocks

**Wave 232 (the hero-invisibility state) lessons**

- **The invisibility state is the QUERY, not a counter**: the port
  already carried both halves (`you(hero).intrinsics` with
  `Prop.INVIS` from the polymorph, and the worn oprop through
  `worn_properties`), so `hero_invis(world)` is just
  `has_property(world, world.hero, Prop.INVIS)` -- no new field.  C's
  `BInvis` (blocked) is the props.py UP_BLOCKED half the port has not
  got; say so in the docstring instead of inventing a field.
- **`m_can_see_u` had a STUB docstring saying the hero is always
  visible** -- grepping the stub prose ("invisibility ... not ported")
  is how the second reader was found.  The C macro is vision.h 50-53:
  `(!Invis || perceives(m->data)) && !Underwater && couldsee(...)`.
- **A `make_monster` fixture's `mdata` is None** (the flat-stat demo
  kinds); a `perceives()` gate needs the real row -- `MONS[_pm("master
  mind flayer")]` (core.mondata._pm) or `MONS[PM_*]`.  The master mind
  flayer has M1_SEE_INVIS; a goblin does not.
- **black and flake8 fight over slice spacing** (black writes
  `CIRCLE_DATA[start + 1 : end]`, flake8 E203 flags it, and the
  workspace-root flake8 has no E203 ignore): write the bounds as named
  locals (`lo = start + 1; CIRCLE_DATA[lo:end]`) -- both tools accept
  it.  This bit `core/vision.py` (lines 252 / 646).
- **The `invisibility` token does NOT retire**: four rows remain
  (monmove.c 1868-1870 needs `should_see` + `hero-disguise`;
  mcastu cursetxt 70-77 / castmu 220-225 need `hero-position-memory`).
  Two 799-809 rows became `deafness` rows (the Deaf alternate of the
  ported head) -- re-tokenising is the honest way when only part of an
  arm closes.

**Wave 231 (the crystal-ball parity wave) lessons**

- **C's detect functions return NON-ZERO for "nothing was detected"**:
  `monster_detect` returns 1 at 821 (no monsters found), `object_detect`
  at 690, `trap_detect` at 1083; `furniture_detect` returns 0 on every
  path (1133).  So the crystal-ball tail `if (ret)` fires when the
  vision FAILED.  The port's `crystal_ball_vision` had it INVERTED and
  a pinned test asserted the wrong direction -- re-ground both.
- **`rnd(n) > INT` is `rn2(n) >= INT`, not `>`**: `_rnl(rng, n)` is
  rn2(n) (0-based), so a `>` comparison is one die short and misses
  the boundary `rn2(n) == INT` (rnd == INT + 1).  Pin the boundary
  value, not just a comfortable miss.
- **C's `quitchars[]` is decl.c 96's `" \r\n\033"`** -- there is no
  'q' in this NetHack.  The crystal-ball prompt exempts one char:
  `def_monsyms[S_GHOST].sym` is a SPACE, so a space is the one
  quit-char that means "ghosts" (`S_GHOST_SYM = " "`).  A test that
  uses "q" as a cancel is C-false.
- **The Hallucination arm's `goto implode` (1267) shares the uncharged
  arm's label (1320)** -- one `_crystal_ball_implode` helper covers
  both call sites, and its message is the capitalised `doname`.
- **`use_crystal_ball` still has NO production caller** (tests only);
  its defchars ladder is the caller's, and the random `level_detects`
  arm is the port's default path.
- **The port's `MessageEvent` lines for the impairment ladder are
  capitalised literals** ("The crystal ball ...") while the object's
  name is the description "glass orb": the docstring records the
  Tobjnam divergence; the blind refusal and the peer line DO use C's
  `the(xname(...))`.
- **The use_crystal_ball pre-conditions on `world.multi`**: `nomul`
  runs C's guard, so a hero already immobile keeps his counter; the
  gazing tests assert `world.multi == -(draw + 1)` (C's `nomul` stores
  the negative value, and the countdown drops n-1 turns).
