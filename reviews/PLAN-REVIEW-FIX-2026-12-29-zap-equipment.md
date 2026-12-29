# PLAN-REVIEW-FIX -- review session 2026-12-29 (H1a/H1b-1 + EQUIPMENT A/B waves)

Executed by the "review-fix" step.  Commits reviewed: `12f16ac` (H1b-1),
`a157c82` (H1a), `86330d1` (B2), `32e9515` (B1), `63bcaa6` (A2), `3f43091` (A1),
`7b36add` (phase 0).  The E-wave commits (`2a681f1`, `7dae5bb`, `eb19393`,
`563411b`, `514b5fb`) and the three HANDOFF-only commits (`5972df3`, `83c9eb5`,
`2ce2cea`) surfaced no code findings.  Ground truth read this session:
`NetHack/src/zap.c` (121-151, 3039-3070, 3100-3155, 3607-3637, 4161-4247,
6113-6172, 2589-2604, 2618-2628), `do_wear.c` (1494-1534), `o_init.c`
(440-494), `include/hack.h` (1252-1253, 1547), `include/you.h` (314-316),
`include/vision.h` (28-29), `src/do_name.c` (1041-1046), `src/explode.c`
(524-539), `src/attrib.c` (486-514).

Every "C says" below was re-verified against the C source THIS session --
the open questions the review left (makeknown's flags, couldsee vs cansee,
the backfire line, the mon_nam shape) are all answered; the answers are
folded into the findings.

---

## F1 -- `lightdamage`: halving rounds DOWN, pronoun reads the species row

`core/zap.py` `lightdamage` (3039-3070).

1. **Rounding.**  The port halves with `max(1, dmg // 2)` (line ~2598);
   C's `Maybe_Half_Phys(dmg)` is `((dmg) + 1) / 2` -- rounds UP on odd
   damage.  dmg 5 -> C 3, port 2.  Inside the gremlin gate `dmg` is
   always >= 1 (the `dmg and ...` guard plus the `_rnd` floor), so the
   `max(1, ...)` is dead weight too.  Fix: `(dmg + 1) // 2` under the
   `has_property(world, hero, Prop.HALF_PHDAM)` gate, no `max`.
   Update `test_lightdamage_half_phys_halves` (SeqRng(3) -> dmg 4 ->
   hp 25 - 2 stays; ADD an odd-damage pin, e.g. SeqRng(4) -> dmg 5 ->
   hp 25 - 3).
2. **Pronoun.**  The port reads `is_female(hero.mdata)` -- the GREMLIN
   species row (always male).  C's `uhim()` is `genders[flags.female]`
   -- the hero's personal gender.  Fix: `"herself" if hero.female else
   "himself"`.  Add a female-hero pin (a male gremlin mdata + `female=True`
   hero must still say "herself").
3. **Dead branch.**  The `elif item.oartifact:` / `else:` arms are
   identical (`Item.oartifact` is documented-always-0, types.py:1399).
   Collapse to one branch, keeping the existing bare_artifactname
   comment.

## F2 -- `boomhit` self-hit drops `Maybe_Half_Phys`

zap.c 4221: `thitu(10 + spe, Maybe_Half_Phys(dam), ...)`.  The port passes
the raw `dmgval(...)` (zap.py ~3035).  Fix: halve through
`Prop.HALF_PHDAM` the same way F1 does, computed once before the call.
Pin: grant HALF_PHDAM, drive a failed catch, assert the damage the
choke point applies is the halved value.

## F3 -- `zap_steed` uses `can_see`, C uses `couldsee`

zap.c 3123: `!couldsee(u.ux0, u.uy0)` -- line-of-sight IGNORING light
(vision.h 28-29).  The port reads `can_see` (zap.py ~2950).  Fix:
`from .vision import could_see` and use it (the teleport arm only; the
2291 `can_see` is a different, C-correct call).  Pin: an invisible-
position probe -- monkeypatch `core.zap.could_see` to False with
Teleport_control absent and a short teleport, assert `learnwand` fired.

## F4 -- `maybe_explode_trap` ignores visibility

zap.c 3618-3634: BOTH the reveal (`tseen = 1` + `*learn_it`) and the
magical-trap `*learn_it` are gated on `cansee(x, y)`; the explosion
itself and `deltrap` are NOT.  The port sets `trap.seen = True` and
returns `learn_it=True` unconditionally.  Fix: gate the reveal AND the
learn flag on `vision.can_see(world, trap.pos)`; explosion + deltrap
stay unconditional.  Also key `is_cancel` off the fine otyp name
(`WAN_CANCELLATION` / `SPE_CANCELLATION`) like `zapnodir` does, instead
of `WandType`/`SpellType` (documented divergence kept would need a note;
the otyp key is the consistent choice).  Pins: an invisible trap square
(monkeypatch `core.zap.can_see` False) -> portal NOT revealed, learn
False; magical trap invisible -> explodes + deletes but learn False.
The two existing visible-square pins must keep passing.

## F5 -- `Blindf_off` lost `was_blind` (do_wear.c 1494-1534)

C's `was_blind = Blind` is read BEFORE the slot is cleared; the port's
apply.py caller clears the slot FIRST (worn.py `_type_off` contract), so
the post-clear `_blind` conflates C's `Blind` / `was_blind`.  Concrete
bug: hero blind from a potion removes LENSES -> C prints NOTHING (Blind
true, was_blind true, otyp == LENSES -> silent); the port prints "You
can't see anything now!" -- its LENSES branch fires exactly in C's
silent case.  Fix:

- `Blindf_off(world, mon, item, rng=None, was_blind=None)`: when
  `was_blind is None`, derive C's pre-clear `was_blind` =
  `mon.blind > 0 or _other_worn_prop(world, mon, item, Prop.BLINDED)`
  (the Blindf-local pre-clear Blind: the timed counter or a DIFFERENT
  worn piece's BLINDED oprop).  Then C's four cases:
  - `was_blind` and still blind after the clear: only if
    `_otyp(item) != LENSES` -> "You still cannot see.";
  - not `was_blind`, blind after the clear -> "You can't see anything
    now!" (+ the ball-chain named skip);
  - not blind after, `was_blind` -> "You can see again."
    (the `gulp_blnd_check` arm stays a named skip);
  - neither -> nothing.
- `apply.py`: capture `_blind(world, hero)` BEFORE the
  `setworn(hero, None, W_TOOL)` clear and pass it as `was_blind`.
- The `_type_off` path (dotakeoff) keeps the default (its caller has
  already cleared; the BLINDED-other-piece derivation still works).
Pins: lenses-doff-while-potion-blind -> SILENT; blindfold-doff after
potion blindness -> "You can see again."; the existing
`test_blindfold_on_off_via_apply` pins must keep passing.

## F6 -- `zapnodir` WAN_WISHING prints the failure line unconditionally

zap.c 2589-2598: the "Unfortunately, nothing happens." line ONLY when
`Luck + rn2(5) < 0`; otherwise `known = !!obj->dknown` and `makewish()`
(the named skip).  Fix: `luck = luck(world.hero)` (core.attrib.luck);
`if luck + _rn2(rng, 5) < 0:` -> line + `known = False`; else ->
`known = bool(item.dknown)`, no message, `makewish` stays the named skip
(the SKIP marker's text gets reworded -- the Luck roll is now live, only
makewish is skipped).  Draw budget: ONE `_rn2` per call.  Update
`test_zapnodir_wishing_named_skip`: seed luck >= 1 so the lucky arm is
deterministic (assert NO message + learnwand side effects), plus an
unlucky pin (luck -5, draw >= 5 -> the failure line, no learn).

## F7 -- `resist` double-applies magic resistance

C's `resist()` subtracts `mhp` directly (zap.c 6162-6163) -- no second
resistance test.  The port emits `DamageEvent(MAGIC_MISSILE)`, so a
magic-resistant monster (gray dragon: lottery-resisted here, then
`resists()` in `apply_damage` resists AGAIN) resists twice.  `resist()`
has no live callers yet (H1b-2 wires it) -- fix now so the bug cannot
land with `bhitm`.  Fix: emit the damage as `DamageType.MELEE` (the
types.py "resisted by nobody" type) with the source carrying the magic
flavour, e.g. `source="resist (magic)"`.  Document the choice in the
docstring (C applies the lottery result directly; the port's choke
point must not re-test).  Update the resist pins that read the emitted
event's `damage_type` if any; pin the no-double-resist behaviour with a
baby-gray-dragon fixture (mr > 0): lottery-resisted -> the applied hp
loss is the halved damage, NOT zero.

## F8 -- `learnwand`'s `makeknown` flags

C: `#define makeknown(x) discover_object((x), TRUE, TRUE, TRUE)`
(hack.h 1547) -- mark_as_known, mark_as_encountered, credit_hero.  The
port calls `discover_object(state, otyp, True, False)`.  Fix: pass
`True, True` (encountered); `credit_hero` stays False BY DESIGN -- the
port's learnwand routes WIS exercise through `weffects`' disclosure arm
(the docstring says so; C's exercise inside makeknown would double-tick
here).  Record that in the docstring.  Re-pin
`tests/test_zap_h1a.py`'s learnwand pins (the discovered item must now
also be in `encountered` -- it already asserts that for the observe
path; make the dknown path assert it explicitly).

---

## P1 -- dead `_FEEL_IT` tuple (`core/rings.py:116`)

B2 replaced every use with explicit branches; nothing reads
`_FEEL_IT`.  Delete the constant and its comment block.

## P2 -- duplicated otyp-name dispatch

`zapnodir` and `zap_steed` each inline the try/except
`ObjType(item.otyp).name`.  Extract one module-level helper
`_otyp_name(item) -> str | None` in `core/zap.py`; reuse in both (and in
F4's `is_cancel` key).  H1b-2 will reuse it too.

## P3 -- `resist`'s `oclass` is a lowercase-string dict

Switch the alev table to `ObjClass` enum keys (WAND/TOOL/WEAPON/SCROLL/
POTION/RING; anything else -> hero level).  Keep the public signature
string-tolerant OR change the parameter type -- decide in the fix, but
the table must be typed; C keys off `char oclass` (the class number), so
the enum is the faithful key.  No live callers -> free to change.

## P4 -- two hit/miss renderers (record only, no rewrite)

`hit_line`/`miss_line` (C vtense shape, "." on miss) vs `_hit_line`/
`_miss_line` (beam shape, "!" on miss).  C's `miss()` ends with "." --
`_miss_line`'s "!" is the recorded divergence.  Do NOT rewrite the beam
renderers (pinned history).  Add a line to `hit_line`'s docstring: H1b-2's
`bhito` must use the C-shaped `hit_line`/`miss_line`; the fold of the
beam renderers is a later named row.

## P5 -- docstrings for the direct-apply choices (record only)

`lightdamage` applies damage through `rules.apply_damage` directly
instead of emitting a `DamageEvent` intent, unlike the module's stated
producer convention.  It matches C's inline `losehp` and `zapnodir` is
not a generator -- keep, but say so in the docstring so H1b-2's
`zapyourself` does not "fix" it inconsistently.

---

## Cross-cutting (record only -- do NOT change behaviour)

- **Blind macro divergence**: `hacklib.is_blind` reads only `m.blind`;
  the B2 `_blind` local adds the BLINDED property; rings' new arms gate
  on raw `mon.blind`.  Full `is_blind` migration is later scope -- add a
  comment row, change nothing.
- **`release_hold`'s `_mon_nam`**: the local "the <name>" diverges from
  C's `mon_nam` -> `x_monnam(ARTICLE_THE)` shape (a wild monster answers
  "it", and the mouth line is `Monnam` -- capitalised).  `release_hold`
  has no callers yet; add a note in the docstring, reconcile when the
  first caller (H1b-2 `zapyourself`) lands.
- **`ubreatheu`'s `world.actors.get("player")`**: the house hero key is
  `world.hero` (or `"player"`); `.get` can hand `zhitu` a None.  Record
  as a nit; no behaviour change (the tests pass a real hero).

## REVIEW.md / standing entries

REVIEW.md's open findings are all the swallow-wave (mhitu/uhitm) files --
none touch this session's files (`core/zap.py`, `core/worn.py`,
`core/rings.py`, `core/apply.py`).  Nothing to honour there; leave
REVIEW.md alone.

---

## Execution order + verification protocol

1. F1, F2, F3, F4, F8 (zap.py), F6 (zap.py), F7 + P3 (resist), P2
   helper, F5 (worn.py + apply.py), P1 (rings.py), P4/P5 docstrings,
   cross-cutting notes.
2. Update the affected pins:
   `test_lightdamage_half_phys_halves` (+ odd-damage, female-hero pins),
   `test_zapnodir_wishing_named_skip` (two arms), the resist pins (F7
   type/source), `test_maybe_explode_trap_*` (visibility pins), the
   learnwand pins (F8), `test_blindfold_on_off_via_apply` + new F5 pins,
   a new boomhit HALF_PHDAM pin.
3. `run_mypy` (whole repo) -> `run_pytest` (whole suite; the suite is
   ~5750 tests -- expect the wish/learnwand/resist/explore pins to move).
4. Mutation gates (one per fidelity fix, each must die a pin):
   - F1: `(dmg + 1) // 2` -> `dmg // 2` kills the odd-damage pin.
   - F5: drop the `was_blind` capture -> kills the lenses-silence pin.
   - F6: invert the luck test -> kills the wishing pin.
   - F4: drop the can_see gate -> kills the invisible-portal pin.
5. The SKIP ledger (tools/list_skips.py rows) is UNCHANGED by this
   session: F6 rewords a marker but opens/closes no row, F4/F5 add none,
   P1 removes none.  `test_skip_markers.py`'s pinned counts (1952 rows /
   458 tokens) must stay green -- re-run it deliberately.
6. Commit per the gated-commit protocol (mypy + pytest green first),
   then archive this file to `reviews/PLAN-REVIEW-FIX-2026-12-29-zap-equipment.md`
   and leave an empty `PLAN-REVIEW-FIX.md` for the next session.
