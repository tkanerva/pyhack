# PLAN-PRAYER.md — prayer, sacrifice and the altar (`src/pray.c`)

**Status: NOT STARTED (phase 0).**  Written against the tree at commit
`391c929` (ledger **2016 rows / 468 tokens**, suite 6077 passed / 64
skipped).  Spans verified against `nethack_index/symbols/pray.json`
(45 fn / 2,721 lines) and `.../priest.json`.

## 1. Why — the ledger truth

`pray.c` is the largest unported file that already has a **command
surface waiting for it**: `PrayCommand` and `OfferCommand` exist
(`core/commands.py` 242 / 250), the console and the web bind `#pray` /
`#offer` (`ui/console.py` 779-781, `ui/web/server.py` 248-254), `step`
routes them (`core/step.py` 438-441) — and both answer C's own
misaligned-shrine line and nothing else:

    core/priest.py  do_pray  ->  "You feel you should not do that here."
    core/priest.py  do_offer ->  the same line

`core/priest.py` is the `priest.c` subset (the shrine, the priest, the
entry message, `pri_move`, `move_special`); it says so loudly: the
prayer system is **not ported**.

| token | rows | where |
|---|---|---|
| `pray-system` | 2 | `priest.py` 85 (dopray), 86 (doturn) |
| `prayer` | 4 | `kick.py` 3 (the altar kick's `altar_wrath`), `engrave.py` 1 (`altar_wrath`) |
| `altar-wrath` | 1 | `priest.py` 81 (`ghod_hitsu`) |
| `altars` | 2 | `throw.py` 228 / 1821 (`doaltarobj`) |
| `priest-talk` | 1 | `priest.py` 77 (the priest service economy) |
| `priest-names` | 1 | `priest.py` 62 (`priestname`) |
| `priest-ranged` | 1 | `zap.py` 184 (the priest's divine lightning) |
| `sanctuary` | 5 | `monmove.py` — the `ALLOW_SANCT` gates |
| `alignment` | 15 | 5 in `priest.py`, 2 each in `monmove.py` / `scrolls.py` / `shk.py` / `worn.py`, 1 in `attrib.py`, 1 in `des.py` |

That is the work list: 2 + 4 + 1 + 2 + 1 + 1 + 1 = 12 rows that die
here, 5 `sanctuary` rows that need the amenity, and the alignment rows
the prayer's record arithmetic rides.

## 2. What already exists

| piece | where | note |
|---|---|---|
| the shrine / temple | `core/priest.py` (`priestini`, `has_shrine`, `findpriest`, `intemple`) | `Tile.altarmask` + the `Epri` extra (`epri.shralign`), the peace / forbidding entry lines |
| the commands | `PrayCommand` / `OfferCommand`, `#pray` / `#offer`, the `step` arm | already routed; both refuse |
| the luck / alignment record | `You.uluck` (`types.py` 1899), `You.ualign_record` / `ualign_abuse` (1904-1905), `attrib.adjalign` / `alignlim` | the record is written by the existing alignment sites |
| the gods | `Role.lgod` / `ngod` / `cgod` (`role.py`) | the per-role pantheon the names are built from |
| the minion summoner | `core/minion.py` `summon_minion` | C's caller is `pray.c` (`pleased`'s guard) |
| the conduct record | `You.uconduct` (`types.py` 1920) | `sacrifice`'s gnostic conduct count rides it |
| the altar rules | `des.altar`, `mklev.mkaltar`, `mkroom.mktemple`, `des.AM_SHRINE` / `AM_SANCTUM` | the terrain side is landed |

**Missing state** (C `you.h` 482-484, `pray.c`): `You.ugangr` (divine
anger), `You.ugifts` (artifacts bestowed), `You.ublessed` (divine
protection), `You.ublesscnt` (the prayer cooldown), `You.uinvulnerable`
(the `Bitfield` of `prayer_done`), and `u.uevent.uhand_of_elbereth`.
`You.uhave.amulet` is needed by `dosacrifice`'s amulet arm.

## 3. The phases

| Phase | Module | C (fn) | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth | — | S | — |
| A | `core/pray.py` — the state, the god names, the cooldown | pray.c 2489-2649 | M | — |
| B | `core/pray.py` — the sacrifice surface (`#offer`) | pray.c 1445-2120 | L | A |
| C | `core/pray.py` — the prayer proper (`#pray`) | pray.c 115-1426, 2123-2343 | L | A, B |
| D | the altar wrath + the priests | pray.c 2651-2719, priest.c 795-911 | M | C |
| E | `#turn` undead | pray.c 2346-2487 | M | A |
| F | the `priest_talk` economy | priest.c 557-721 | M | A |
| G | the sanctuary gates | monmove.c 2095-2332 | S | F |
| H | the closure sweep | — | M | all |

### Phase 0 — the ledger truth (S, comments only)

The 12 rows above exist.  Phase 0 adds the **home rows**: `core/pray.py`
is new, so its docstring carries `pray.c`'s 45 functions as `SKIP:` rows
(the `core/artifact.py` precedent).  One **new token** for the prayer
cooldown's moveloop tick: none — the cooldown tick rides the standing
`timers` token (it is a `step`-boundary decrement, not a timer queue
entry; see phase A).

### Phase A — the state, the god names, the cooldown (M)

- **The `You` fields** (C `you.h` 482-484): `ugangr: int`,
  `ugifts: int`, `ublessed: int`, `ublesscnt: int`, plus
  `uinvulnerable: bool` and `uhand_of_elbereth` in the `uevent`
  dataclass (PLAN-QUEST.md phase A lands the struct).
- **The cooldown tick**: C decrements `u.ublesscnt` once per turn in
  the moveloop (`allmain.c` 277-278: `if (u.ublesscnt) u.ublesscnt--;`).
  The port's site is the same one `nh_timeout` sits at in `step`
  (`core/timeout.py`), **before** the timers, once per turn.
- **The names** (pray.c 2489-2649): `altarmask_at` 2489-2504,
  `a_gname` 2506-2510, `a_gname_at` 2513-2520, `u_gname` 2523-2527,
  `align_gname` 2529-2555, `halu_gname` 2576-2624, `align_gtitle`
  2627-2649.  They read `Role.lgod/ngod/cgod` and `world.hero_align`.
  These strings are printed everywhere else (the altar lines, the
  priest greeting), so they land first.
- Pins: the name ladder per alignment and per role; the cooldown
  decrements once per turn and stops at 0; `ugangr` 0 default.

### Phase B — the sacrifice surface (`#offer`) (L)

Order is C's, and the prompt (the object pick) is the front-end's
question — the port already has the `getobj`-style asks.

- `dosacrifice` 1853-1896 (the entry), `can_pray` 2123-2173 (the gate:
  the altar, the priest's presence, the cooldown).
- `offer_too_soon` 1479-1498, `consume_offering` 1445-1475,
  `desecrate_altar` 1500-1523, `sacrifice_value` 1838-1850,
  `eval_offering` 1898-1956, `offer_corpse` 1958-2120 (the big one:
  the corpse value, the alignment effect, the `ugangr` /
  `ublesscnt` arithmetic at 2031-2072).
- The refusal arms: `offer_negative_valued` 1591-1599,
  `offer_fake_amulet` 1601-1627, `offer_real_amulet` 1528-1589,
  `offer_different_alignment_altar` 1630-1695,
  `sacrifice_your_race` 1697-1778.
- `bestow_artifact` 1780-1836 — **depends on PLAN-ARTIFACTS**: it is
  the `mk_artifact` caller with `gift_value` and the `rn2(6 + 2*ugifts*n)`
  roll.  Until the artifact table lands it is a named row and the
  offering still pays out.
- Pins: each refusal's message and its `ugangr` / `ublesscnt` change;
  `sacrifice_value` per corpse; `eval_offering`'s body-count ladder;
  the cooldown bump (`rnz(300)`); the conduct count.

### Phase C — the prayer proper (`#pray`) (L)

- `dopray` 2198-2273 — the entry (today's refusal becomes the real
  thing): the trouble assessment, the `prayer_done` call, the
  `gonear` / `align` gates.
- `in_trouble` 197-284, `critically_low_hp` 115-156, `stuck_in_wall`
  160-181, `worst_cursed_item` 287-346, `fix_curse_trouble` 348-370,
  `fix_worst_trouble` 372-600 (229 lines — the `trouble` fixer).
- `pleased` 1070-1381 (312 lines: the blessed outcome ladder —
  `ublessed`, `ublesscnt`, `gcrownu`, `give_spell`),
  `gcrownu` 804-996 (the crowning), `give_spell` 998-1068.
- `angrygods` 703-784 (`ugangr`, `ublesscnt`), `god_zaps_you` 609-691,
  `fry_by_god` 693-701, `gods_angry` 1428-1432, `gods_upset` 1435-1443,
  `godvoice` 1414-1426, `at_your_feet` 787-802.
- `prayer_done` 2275-2343, `pray_revive` 2176-2195, `water_prayer`
  1386-1412.
- Pins: `in_trouble`'s trouble ladder; a blessed prayer's outcome and
  the `ublesscnt = rnz(350)` draw; an angry prayer's `god_zaps_you`
  damage and `ugangr` bump; the crowning arm; `water_prayer`'s gate.

### Phase D — the altar wrath and the priests (M)

- `altar_wrath` 2651-2673 (the hero's own altar desecration),
  `blocked_boulder` 2676-2719.
- `priest.c` `ghod_hitsu` 795-874 (the lightning bolt: the
  `priest-ranged` row in `zap.py` 184 is its `buzz()` call) and
  `angry_priest` 876-911 (the priest turns roamer).
- The three call sites that carry the `prayer` token:
  `kick.py`'s altar kick (dokick.c 1071), `engrave.py` 1476
  (engrave.c 1022), and the `altars` token's `doaltarobj` in
  `throw.py` (dothrow.c 614-615: an object landing on an altar).
- `doaltarobj` also needs the drop path's altar arm (`core/drop.py`
  56-58 names it as deferred today).
- Pins: the altar kick's `altar_wrath` roll; the engraving's;
  `doaltarobj`'s BUC feedback; `ghod_hitsu`'s bolt and its
  `ugangr` change.

### Phase E — `#turn` undead (M)

- `doturn` 2413-2487 and `maybe_turn_mon_iter` 2346-2410: the
  `#turn` command (the priest.py row 86 promises it; the command is
  **not bound** in the port today).
- State it needs: the hero's alignment (`hero_align`), `You.ualign_record`,
  the undead `mlet`/`resists` queries, `monmove.monflee`.
- The command surface: a `TurnCommand` in `core/commands.py`, the
  console / web `#turn` binding, the `step` arm.
- Pins: the turn radius ladder, the "you feel a surge" line, the
  undead's flee, the `ugangr` cost of turning.

### Phase F — the `priest_talk` economy (M)

- `priest.c` 557-721: the service menu (the heal / the unblessed
  water / the "you are not welcome" arms), the donation, the
  `cheapskate_count`, the gnostic conduct count, the `mflee` refusal.
- Depends on the shop-style `pay` surface (`core/shk.py`'s `PayCommand`
  exists) and on the gold-carrying code.
- Pins: the menu's answers, the donation arithmetic, the
  cheapskate counter.

### Phase G — the sanctuary gates (S)

- `mon.c` 2095-2096 (the priest `SSM | SANCT` arm), 2119-2120 (the
  minion / rider `ALLOW_SANCT` arm), 2304-2307 / 2325-2332 (the
  `has_temple` gate of `mfndpos`) — the five `sanctuary` rows in
  `monmove.py`.
- They read `priest.in_temple` / `in_your_sanctuary` (priest.c 770-792,
  the `alignment` row) — the same state phase F lands.

### Phase H — the closure sweep (M)

`python tools/list_skips.py --need pray-system` (and `prayer`,
`altar-wrath`, `altars`, `priest-talk`, `priest-names`,
`priest-ranged`, `sanctuary`) is the work list.  When a token's last
row closes it moves to `LANDED_SYSTEMS` in the same commit.

## 4. Design decisions that bind

1. **`core/pray.py` is new; `core/priest.py` stays the priest/shrine
   module.**  `priest.do_pray` / `do_offer` become thin delegations
   (the `Ring_on` precedent in `worn.py`) so the command surface does
   not move.
2. **The prayer state is `You` fields**, C's names, not new globals.
3. **The `ublesscnt` tick is a `step`-boundary decrement** (C's
   `allmain.c` 277-278), not a timer-queue entry — the queue is for
   *scheduled callbacks* (PLAN-STATE §5).
4. **Every effect is a producer**: `dopray` / `dosacrifice` / `doturn`
   return events; the mutation rides the existing appliers
   (`rules.apply_damage`, `props`, `attrib.change_luck`,
   `attrib.adjalign`, `experience`).
5. **`bestow_artifact` waits for PLAN-ARTIFACTS** and stays a named row
   until then; the rest of the offering still works.
6. **The alignment arithmetic is C's**: `u.ualign.record` is
   `You.ualign_record`, and `adjalign` is already the writer.
7. **The gods' names come from `Role`** — no second pantheon table.

## 5. Testing — the spec for `tests/test_prayer.py`

- **A. the state** — the `You` defaults; the `ublesscnt` tick from
  `step` (one decrement per turn, floor 0); the name tables.
- **B. the offering** — `can_pray`'s gates; each refusal's line and
  delta; `sacrifice_value`; `eval_offering`; `offer_corpse`'s
  arithmetic; the conduct count.
- **C. the prayer** — `in_trouble`'s ladder; a blessed outcome
  (the `rnz(350)` draw budgeted with a `SeqRng`); an angry outcome
  (`god_zaps_you`'s damage, the `ugangr` bump); `critically_low_hp`'s
  emergency heal; the cooldown gate.
- **D. the altar** — `altar_wrath` from the kick and the engraving;
  `doaltarobj`'s feedback; `ghod_hitsu`'s bolt.
- **E. `#turn`** — the radius, the flee, the cost.
- **F. the priest** — `priest_talk`'s menu; the donation.
- **G. the sanctuary** — an aligned priest's square is not attacked.
- **H. determinism** — a prayer-free turn draws nothing new (the
  `test_new_world_draw_sequence_unchanged` pattern).

The fixtures: `conftest.make_world` / `make_hero`; the altar is an
`ALTAR` `Tile` with `altarmask` (the `des.altar` writer); the priest is
a `Monster` with the `Epri` extra (`core.priest.priestini`).

## 6. Gates (per wave, unchanged)

mypy -> flake8 -> black -> whole-suite pytest -> `test_skip_markers.py`
alone -> mutation check every new pin -> ledger recount -> CHANGES.md
entry, HANDOFF §2, this file's status header -> commit.

## 7. Out of scope

- The Sanctum high priest / the endgame's Moloch lines
  (`sanctum-endgame`, 9 rows) — the endgame plan.
- `priestname`'s titles (priest.c 301-367) — cosmetic; a named row.
- The `record_achievement(ACH_TMPL)` arm — the achievements system.
- `pray.c`'s water-prayer only where the water level exists (named row
  until the planes land).
