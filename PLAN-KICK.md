# PLAN-KICK.md — the kick (`#kick`, C: src/dokick.c) and the locked door

Status: **ALL PHASES LANDED** (Wave 14: phase A, `#kick` --
baseline 1757 tests, mypy clean over 126 files.  Wave 15: phase B,
`a` / pick_lock -- `core/lock.py`, the key ring's quiet way past a
locked door.  Wave 43: phase C -- the detect.c remainder
(`findit()` / `mfind0()` / the autosearch intrinsic), suite 2109
green, mypy clean over 146 files.  Wave 95: the encumbrance clumsy
computation of phase A's monster half -- SKIP_AUDIT §1 #5 closed,
suite 2705 green).

## 1. Why

The search wave (PLAN-SEARCH.md §5) left the one progression risk on a
generated level: `mklev.dosdoor` makes 1 secret door in 5 `D_LOCKED`
(and every shop's door locked), `cvt_sdoor_to_door` keeps the lock, and
`core.doors.open_door` answers "This door is locked." with no way past
it — a found-but-locked door still seals the room it guards
(ARCHITECTURE.md queue item 9).  C's answer is the kick: `#kick`
(src/dokick.c) breaks doors down, uncovers secret doors, kicks monsters
and floor objects — and hurts the hero's foot against everything else.
The door port's `b_trapped` STUB is its other half, and this wave gives
it its second caller (the first is `open_door`'s).

## 2. Phase A — the command (landed)

**`core/kick.py`** — `dokick(world, mon_id, dx, dy, rng)`, a producer:
the damage comes out as `DamageEvent` intents and `core.step` runs the
result through `rules.process_events` (the uhitm / mhitu / dothrow
pattern).  The branch order is C's (monsters, out-of-bounds, water,
objects, doors, terrain — "the next five tests should stay in their
present order", dokick.c 1050-1090):

- **the no-kick refusals** a hero can meet (`nolimbs` / `slithy` /
  `verysmall` — false for the human hero, kept so a polymorphed one
  would answer C's lines);
- **`kick_door` whole**: the `rnl(35) < (STR + DEX + CON) / 3` roll
  (the demo hero is 12/12/12, so avrg is 12), the trapped door
  (D_NODOOR + the door-trap line — the doors.py `b_trapped` PORT MODEL,
  this wave's second caller), the STR > 18 shatter (dead for the demo
  hero, implemented), the D_BROKEN crash-open, and the "Thwack!!" /
  "Whammm!!" miss on `!rn2(3)`;
- **`kick_nondoor`**: the SDOOR arm — the uncover, with C's wording
  (`(doormask & (D_LOCKED | D_TRAPPED)) == D_LOCKED` → "Your kick
  uncovers a secret door!", the lock kept; trapped → destroyed and
  sprung; else D_ISOPEN) and the SCORR arm; the altar / fountain arms
  keep their line and 1-in-3 follow-up (altar_wrath / wet boots named);
  iron bars, the staircase / stone-wall arms and the kick_dumb fallback
  are whole; the throne / grave / tree / sink arms are named skips
  resolving as kick_ouch (their C outcomes need unported systems: the
  luck-looted throne and `fall_through`, grave disturbance, tree fruit
  and killer bees, sink puddings);
- **`kick_monster` / `kickdmg` reduced**: "You kick the X.", the
  **unconditional** rn2(4) block draw (C's leftmost `&&` term — it
  happens even when the monster cannot block), the block line, and
  `rnd((STR + DEX + CON) / 15)` damage (+5 for worn kicking boots,
  zeroed for thick skin); the evasion half (`maybe_mnexto`) is a named
  skip — the port's monsters do not move on a kick, so C's "jumps
  aside" resolves as its own no-free-square case and the kick lands;
  `setmangry` / the hidden reveal / the
  passive counterattack / `exercise` are named (anger bookkeeping,
  stealth and attribute exercise are unported).  **The encumbrance
  clumsy computation LANDED in Wave 95** (SKIP_AUDIT §1 #5):
  `_encumbrance_clumsy` (dokick.c 225-248 -- C's band table: over
  70% of the capacity the "clumsy kick does no damage." lottery and
  the clumsy coin-flips) feeds `kick_monster`'s block terms
  (`rn2(clumsy ? 3 : 4)`, `(clumsy || !bigmonst)`, the `"clumsy "`
  line) and `kickdmg`'s `dmg //= 2` halving; the `martial()` rescue
  and `passive()` stay named;
- **`really_kick_object` reduced**: the pit refusal (with `find_trap` —
  C's `something` is the literal string), the boulder → kick_ouch
  before any message, the range (`STR / 2 - owt / 40`, the stack weight
  computed with quan pinned to 1 as C does), the closed-destination
  range-1 cap, "Thump!" and the 1-in-3 / 2-in-3 hurt-foot split, the
  one-off `splitobj`, the `bhit(KICKED_WEAPON)` flight, the `thitmonst`
  hand-off (the throw's own function), and the throw landing chain
  (`flooreffects` → `place_object` → `stackobj`, the sum(quan)
  conserved).  The statue-trap / Fumbling / petrification / gold
  scatter / box / breakage / ice-slide / shop-billing arms are named.

Every named skip is in the module docstring with its C span; none is
silent.  Two house rules worth repeating:

- **the draws are duck-typed** (`_rnl` / `_rnd` through `randint`, as
  `core.detect._rnl` does): the pinned demo cave runs on
  `random.Random`, which has no C rng family, and `#kick` can run on
  the demo map.  For `core.rnd.Rng` the draws ARE C's.
- **the draws stay at C's call sites even where the outcome is a named
  skip** — `kick_ouch`'s 1-in-3 wounded-legs roll is drawn in C's
  position although the wound has no port state — so a seeded kick
  consumes C's stream and the day `set_wounded_legs` lands, only the
  effect changes.

**Front-ends:** `KickCommand(dx, dy)` + one `step` branch (through
`process_events`).  The console binds `#kick` — C's own extended-
command spelling — with the direction typed ahead (`#kickl`) or asked
through `ui/prompts`' DIRECTION question (the `#kick` key), exactly as
`c` and the throw do; a non-direction answer is C's "What a strange
direction!".  The web port has no extended-command syntax and `k` is
its north key, so `#kick` is console-only for now — the #pray / #offer
/ #talk precedent.  `bhit` ports `KICKED_WEAPON` (the walk is the
thrown weapon's; C's per-square difference is the fhito / fhitm
callbacks, which the port does not have — the caller resolves a hit
with `thitmonst`, as `throwit` does).

**Tests:** `tests/test_kick.py` (28 — the door half, the secret
terrain, the two refusals-in-pain with their draw positions, the
monster half including the block-branch draw triple, the object half
including the split conservation and the thitmonst hand-off, the choke
point and the question ladder), the `#kick` rows in the keymap table
test, and the bhit walk test (the unported-list parametrize loses
KICKED_WEAPON).

## 3. Phase B — keys and lockpicking (landed, Wave 15)

C's other way past a locked door: `pick_lock` (src/lock.c), reached
through doapply()'s lock-tool branch (`a`, apply.c 4286-4290).  C 5.0
has no `use_key` function — the key path IS `pick_lock` — so the plan
header's name collapses onto the one C has.

**`core/lock.py`** — C's `pick_lock` in C's order, with the attempt as
C's occupation (`picklock()`, the `_meal` generator pattern): the door
branch whole (the monster-in-the-doorway refusal, the no-door / NODOOR /
ISOPEN / BROKEN refusals, the credit card's unlock-only refusal, the
ynq — "Unlock it?" / "Lock it?" — and the chance table: card 2*DEX,
pick 3*DEX, key 70+DEX), the container branch (the box under the
hero's feet — C's u_at arm, reached through getdir's self, C's
NHKF_GETDIR_SELF — the verb table, the broken / card refusals, the
chance table card DEX / pick 4*DEX / key 75+DEX with the cursed
halving), `lock_action()` whole (including C's "unlocking"+2 ==
"locking" pointer arithmetic, as the [2:] slice), and the picklock
occupation: the moved-away / moved-box aborts, the per-tick doormask
switch WITH its lines, the 50-tick give-up, the `rn2(100) >= chance`
"still busy" draw, and the success state change — a trapped door goes
off (the doors.py `b_trapped` PORT MODEL's third caller), a locked
door unlocks to D_CLOSED, an unlocked one LOCKS (D_LOCKED — C locks as
well as unlocks), a box toggles `olocked`.

The key ring the plan asked for first is already in the tree: C's
shopkeeper carries a SKELETON_KEY (makemon.c 703), and the port's
`makemon.m_initinv` gives it (makemon.py's PM_SHOPKEEPER arm; the
shop suite pins it).  The PickLock skill and the strength rolls the
plan named do not exist in this C either — the 5.0 chance tables read
`ACURR(A_DEX)` and `Role_if(PM_ROGUE)` only (the role bonus is a named
skip; the demo hero is human) — so there was nothing to port there.

**`ApplyCommand(item_id, dx, dy, confirm)`** + one `step` branch.  The
console binds C's own `a`: `a<letter>` (or a bare `a` -> C's getobj
"use or apply"), then the direction (get_adjacent_loc -> getdir),
where `.` is C's getdir-self (the container branch), and then C's ynq
(the console asks; the DropCommand.force precedent — `confirm` carries
the answer, and the core exposes `apply_question()` as C's qbuf text).
The web port picks `a` up through the shared ladder (the question is
C's) but has no yes/no prompt, so it auto-answers the ynq — a
documented front-end gap, the same class as its unbound extended
commands.  A non-lock tool is refused by the ladder with C's own
apply.c 4209 line ("Sorry, I don't know how to use that.").

**Named skips** (all in the module docstring with their C spans): the
resume branch (C's gx.xlock is a global that survives an interruption;
the port's context is the occupation frame and dies with it), the
magic-key arms (no artifacts), the autounlock machinery + `autokey()`
(no autounlock option), doapply()'s other branches (the rest of `a`
lands with its own plan), the swallow / pit / mimic / lava / blind /
feel_location arms, the `lknown` / `tknown` knowledge flags, the
`chest_trap` of the box success, the shop billing, the `exercise()`
calls, and the Role_if(PM_ROGUE) bonuses.

**Tests:** `tests/test_lock.py` (30 — the door refusals in C's order,
the chance tables at their die boundaries (key 81/82, pick 35/36, card
23/24, chest 86/87, the cursed 42/43), the occupation's give-up at
tick 51 and its aborts, the trapped-door spring, the box branch's
question texts and refusals, the step choke point, and the question
ladder), the `a` rows in the keymap table test (the kit gains a
skeleton key; the lone-`a`-is-a-wait row is C's apply now), and the
web key-table row (`a` joined the ladder).

**The run and the commit are owed** (the landing session had no shell
to run pytest / mypy / flake8 with): the expected baseline is
**1757 + 30 = 1787 tests green**, and the next session's first act is
the verification run, then the commit.

## 4. Phase C — the other half of the search story (landed, Wave 43)

PLAN-SEARCH.md §5's remainder, which this wave does NOT take:
`findit()` (the wand of secret door detection / `^E` / `#detect`),
`mfind0()` (the hidden-monster scan) and the autosearch intrinsic
(`dosearch0(1)` — the `aflag` parameter is already there, gated on
`mfind0` per PLAN-SEARCH.md D1).  They are detect.c machinery and
belong to the detect follow-on wave, not to dokick.

**Landed (Wave 43, `core/detect.py` + `core/step.py`):** `findit`
(the radius-8 `do_clear_area` sweep -- C's `BOLT_LIM` is hack.h 48's
8, NOT the weapon's 34 -- and the "You reveal ...!" message ladder
verbatim, the `k`-punctuation special cases included), `mfind0`
(the hidden-monster scan, with C's `(events, mfres)` result and the
`mfres > 0` early return in `dosearch0`'s ring walk), the
autosearch hook (`props.has_property(Prop.SEARCHING)` +
`LevelFlags.noautosearch`, between the command dispatch and the
monster phase, C's allmain.c 343 position) and the state they need:
`Monster.mundetected` + `step.restrap` (the ROOM arm of C
mon.c 4670-4702, the only writer; the monster loop's is_hider gate
of mon.c 1291-1299).  Named skips: the mimic (`M_AP_TYPE`) and
invisible-map-glyph arms (no state), the trapped-door / trapped-chest
arms of `findone` (no chest-trap memory), `via_warning` (no warning
system), `sensemon` (no telepathy).  37 tests in
`tests/test_detect_find.py`, one mutation check; see CHANGES.md's
Wave 43 entry for the five C facts the round pinned.