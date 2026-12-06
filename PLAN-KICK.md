# PLAN-KICK.md — the kick (`#kick`, C: src/dokick.c) and the locked door

Status: **phase A landed** (Wave 14; baseline 1757 tests, mypy clean
over 126 files).  Phases B and C below are not started.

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
  `setmangry` / the hidden reveal / the encumbrance clumsy / the
  passive counterattack / `exercise` are named (anger bookkeeping,
  stealth, encumbrance and attribute exercise are all unported);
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

## 3. Phase B — keys and lockpicking (not started)

C's other way past a locked door: `use_key` / `pick_lock` (src/lock.c).
Needs first: the key ring (keys drop / are made), the credit card, the
PickLock skill (thieving), and the unlocking strength / skill rolls.
The shop is the motivation (every shop's door is locked; C's shopkeeper
opens them for customers — the port's shop has no door key yet).

## 4. Phase C — the other half of the search story (not started)

PLAN-SEARCH.md §5's remainder, which this wave does NOT take:
`findit()` (the wand of secret door detection / `^E` / `#detect`),
`mfind0()` (the hidden-monster scan) and the autosearch intrinsic
(`dosearch0(1)` — the `aflag` parameter is already there, gated on
`mfind0` per PLAN-SEARCH.md D1).  They are detect.c machinery and
belong to the detect follow-on wave, not to dokick.