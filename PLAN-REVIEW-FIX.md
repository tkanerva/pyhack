# PLAN-REVIEW-FIX -- the F1/F2 engrave review wave

## 0. Scope & ground truth

Review of the three commits `645b935` (phase F1: the engrave gates +
the small half), `14ae7b7` (phase F2: the engrave command),
`ed4b5bd` (the docs-only status update; nothing to fix).

Ground truth: `NetHack/src/engrave.c` (spans cited per finding below),
read line-by-line against the port.  The wave's structure is sound --
the ctx collapse, the prompt-helper split, the occupation-as-generator
shape and the ledger mechanics all check out.  Four real fidelity
bugs and a batch of nits / non-pythonic marks are listed below.

**Execution order**: finding 1 first (it is the behavioural bug), then
2-4, then the nits.  Every fix carries a test pin (house rule: a fix
without a pin is not landed).  Run the gates in §5 before committing.

No ledger rows close or open from this wave (every fix is inside an
already-closed span); the ledger pin in
`tests/test_skip_markers.py::test_the_ledger_size_is_pinned` stays at
1808 rows / 448 tokens.  Do NOT touch the ledger.

## 1. FIDELITY: the towel arm mis-nests C's `de->dengr = TRUE`

**Where**: `core/engrave.py`, `_sfx_item`, the `otyp == TOWEL` arm
(currently lines ~977-1007).

**C (engrave.c 859-878)**: inside the `oep->engr_type in (DUST,
ENGR_BLOOD, MARK)` branch, the `!Blind` test only selects the MESSAGE;
`de->dengr = TRUE` is UNCONDITIONAL (C 870, outside the if/else):

    if (is_wet_towel(de->otmp))
        dry_a_towel(de->otmp, -1, TRUE);
    if (!Blind)
        You("wipe out the message here.");
    else
        pline("%s %s.", Yobjnam2(de->otmp, "get"),
              de->frosted ? "frosty" : "dusty");
    de->dengr = TRUE;

**Port today**: `de.dengr = True` sits inside the `if not blind:` arm,
so a BLIND hero with a towel never wipes the DUST / ENGR_BLOOD / MARK
engraving underfoot -- the engraving survives and the command then
falls into the add/overwrite ladder instead of deleting it.

**Fix**: move `de.dengr = True` out of the `not blind` branch so it
fires for every member of the `(E_DUST, E_ENGR_BLOOD, E_MARK)` set
(the `else` arm's "can't wipe out this engraving." line stays as-is --
C's `else` at 871-874 sets no flag).

**Pin** (`tests/test_engrave_command.py`): a blind hero + a wet towel
+ an existing DUST engraving: the "gets dusty." line prints AND the
engraving is deleted after the command (the dengr arm at C 1080 fires);
also pin the sighted arm keeps "You wipe out the message here." +
deletion (the regression side).  Mutation check: reverting the fix
must kill the blind pin.

## 2. FIDELITY: `_zappable` drops the wrest line and mis-documents itself

**Where**: `core/engrave.py`, `_zappable` (~line 640).

**C (zap.c 2527-2536)**: on the last-charge wrest
(`spe == 0 && !rn2(WAND_WREST_CHANCE)`) the hero gets
`You("wrest one last charge from the worn-out wand.")` (C 2532-2533)
BEFORE the charge is spent.  The port's docstring claims "the last
charge's wrest line prints here" but no line is emitted, and no caller
emits it either.

**Fix**: give `_zappable` the message channel the module already uses:
either return `(ok, events)` or take an `events: List[Event]` out-param
-- the house shape is `_sfx_item`'s `(events, ok)` tuple; follow it.
Append `MessageEvent("You wrest one last charge from the worn-out
wand.")` when `wand.spe == 0` and the wrest roll passes.  Wire it into
`_sfx_item`'s WAND arm so the line rides the command's event stream
(C prints it before any post-engraving text -- the call site at C 798
is before `doengrave_sfx_item_WAN`).

**Pin**: a wand with `spe == 0` and a wrest-passing seed
(`SeqRng(0, ...)` -- `_rn2(rng, 121) == 0`): the command's messages
contain the wrest line, `spe` becomes -1, and the cancelled-wand
"turns to dust" arm (C 1109) then fires (the port's `_sfx_item` else
arm at C 809-822 sets `zapwand` when `spe < 0`).  Also pin the
failure side: `SeqRng(1, ...)` -> no wrest line, "The wand is too worn
out to engrave." (the C 820 arm), spe unchanged.

## 3. FIDELITY: `BUFSZ` is 256, not 1024 -- and the room arms are wrong

**Where**: `core/engrave.py`, `_engrave_occupation` (~line 1296:
`space_left = 1024 - len(buf) - 1  # C: BUFSZ - 1`) and the C 1184-1189
"no room" comment (~line 1597).

**C**: `global.h:397` -- `#define BUFSZ 256`.  So:
- the occupation's `buf[BUFSZ]` (engrave.c 1292) gives
  `space_left = 256 - len(buf) - 1` (C 1463);
- the doengrave append-room guard (C 1184-1189) refuses with
  "There is no room to add anything else here." (ECMD_TIME) when the
  existing engraving is `>= BUFSZ - 1` (255) characters.

**Fix (two parts)**:
1. Define `BUFSZ = 256` as a module constant in `core/engrave.py`
   (comment: `global.h:397`) and use it for `space_left`.
2. Port the C 1184-1189 arm for real -- it is one `elif` on the
   add/overwrite ladder, no new machinery:

       else:  # the ladder's c == 'y' and not Blind arm
           if len(de.oep.text) >= BUFSZ - 1:
               events.append(MessageEvent(
                   "There is no room to add anything else here."))
               de.time = True
               return events, True

   placed exactly where C places it (the `else` of the
   `if (c == 'n' || Blind)` block, engrave.c 1184).  Replace the
   "named skip" comment with the ported arm.

**Pin**: an existing ENGRAVE of 255+ characters + a confirm=True
append -> the "no room" line, ECMD_TIME (spent True), no occupation
started; a 254-character engraving appends normally.  The occupation
side: an existing 250-char engraving + a long line -> "You run out of
room to write." at the 255 boundary (the `end > space_left` arm).

## 4. FIDELITY: the getlin-cancel tail is written out three times

**Where**: `core/engrave.py`, `doengrave` -- the three near-identical
blocks after "C 1209-1232" (`text is None or not text.strip()`,
`if not ebuf`, `if de.len == 0`).

**C** has ONE block (engrave.c 1221-1232): `len == 0 || ESC` -> the
zapwand "glow, then fade" line when `de->zapwand` else `Never_mind`,
then ECMD_TIME.

**Fix**: collapse the three blocks into one helper (the house
shape for repeated tails), e.g. a local closure or a small private
function `_getlin_cancel(events, de, hero) -> None` that appends the
line and sets `de.time = True`, called from all three guards -- or
better, compute the three conditions first and branch once:

    if text is None or not (ebuf := mungspaces(text)) or <len==0>:
        ...one block...

Keep the three entry guards (they mirror C's order: the raw cancel,
the mungspaces-empty, the non-space-count-zero) but share the tail.
No behaviour change; the pins already cover the tail (the
`test_the_getlin_cancel_spends_a_turn` pin).

## 5. NITS / NON-PYTHONIC MARKS (mark, do not restructure)

1. **`_sfx_item_wan`'s `hero = world.hero` vs `de`** -- fine (the ctx
   never carries a hero), leave; but the unused `hero` local in
   `_wan_vanish`'s caller chain: verify no dead locals (pyflakes is
   the gate).
2. **`_preview_ctx` / `_prompt_type` duplication** -- the preview
   helpers (`_engrave_type_for` / `_prompt_type`) re-derive the type
   ladder from `_sfx_item`'s arms.  This is a deliberate documented
   divergence (the prompt must be draw-free); ADD one comment line at
   `_engrave_type_for` citing that it must stay in sync with
   `_sfx_item`'s type-setting arms (the sync hazard is real: a future
   arm change can desync the prompt).  No code change.
3. **`you(hero).uconduct.literate` double-read** (doengrave, the C
   1235-1238 arm): the port reads `== 0`, logs, then `+= 1` -- C's
   `!u.uconduct.literate++` is one expression.  Equivalent; leave the
   two-line form (the scanner wants `you(hero).field` spelled out) but
   add a one-line comment that it is C's `!...literate++` split.
4. **`_DoengraveCtx.type: int`** -- the engraving-type ints are the
   house convention (`E_*` constants); fine.  No change.
5. **`_mon_nam` imports `steed._mon_nam`** (a private cross-module
   import).  Mark with a `# house note:` comment that the private
   import is the cycle-breaker precedent (steed -> mondata, not the
   other way); no change this wave.
6. **The `from .objects_defs import W_WEP` inside `doengrave`** (~the
   tied-up-hands arm): `W_WEP` is already importable at module level
   via `objects` (the module imports `ObjClass` etc. from `.objects`);
   move it to the top-level import block IF `.objects` re-exports it
   (check `core/objects.py`); otherwise leave the local import with
   its existing comment.  Minor.

## 6. What NOT to do

- Do NOT port `random_engraving` / `blengr` (the WAN_POLYMORPH arm's
  named skip stays; it needs the rumors text files).
- Do NOT add the `splitobj` stack-split arm (the documented minimal
  model).
- Do NOT touch the `engrave` ledger token (it retired correctly in
  `14ae7b7`; both halves -- KNOWN_NEED_TOKENS out, LANDED_SYSTEMS in
  -- landed in the same commit; the drift test is the oracle).
- Do NOT restructure the occupation generator or the ctx dataclass --
  the shapes are the house pattern and the pins depend on them.
- Do NOT touch `ed4b5bd` (docs-only).

## 7. Gates & commit

1. `run_mypy` (project_root `pyhack`) -- exit 0.
2. `run_pyflakes` on the changed files -- clean.
3. `run_black` on the changed files.
4. `run_pytest` full suite -- expect the F2 count (5573) + the new
   pins from findings 1-3 (roughly +5..7); every new pin must pass,
   and the mutation check on finding 1's blind towel pin must kill a
   reverted fix (do the mutation locally, then restore).
5. Commit as ONE wave: `PLAN-REVIEW-FIX: the engrave review wave (the
   towel dengr gate, the wrest line, the BUFSZ 256 room arms, the
   getlin-tail collapse)` listing `core/engrave.py`,
   `tests/test_engrave_command.py`, `CHANGES.md`, `HANDOFF.md`,
   `PLAN-REVIEW-FIX.md`.
6. Update `CHANGES.md` (the wave entry) and `HANDOFF.md` (§2 status:
   the review wave landed; the next work order stays phase D per
   `ed4b5bd`).  HANDOFF is 485 lines -- under the 800-line compaction
   threshold; no compaction needed, but the §2c F2 session note may be
   compacted into §2 if the wave grows the file past ~550 lines.
