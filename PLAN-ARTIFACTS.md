# PLAN-ARTIFACTS.md — the artifact subsystem (`src/artifact.c` + `include/artilist.h`)

**Status: phase 0 LANDED; phase A in progress.**  Phase 0 added five `artifacts` `SKIP:` rows (mkobj.c 889-893, 1098-1102, 1252-1256; objnam.c 660-661, 1006-1008) for a ledger of 2011 rows / 462 tokens.  Written against the tree at commit
`391c929` (ledger **2016 rows / 468 tokens**, suite 6077 passed / 64
skipped).  Companion to `PLAN-EQUIPMENT.md` §5 phase G, which named the
three phases G1/G2/G3 and the design decisions; this file is the
standalone work list for the whole C file, with every span checked
against `nethack_index/symbols/artifact.json` and the 72 `SKIP:` rows
that already sit in `core/artifact.py`.

## 1. Why — the ledger truth

`artifact.c` is **76 functions / 2,843 lines** and `core/artifact.py` is
today a DOCSTRING with 72 `SKIP:` rows and no code.  The artifact family
is the largest unported block that other systems read:

| token | rows | where the rows sit |
|---|---|---|
| `artifacts` | 121 | `artifact.py` 72, `throw.py` 15, `monmove.py` 7, `mthrowu.py` 6, `worn.py` 3, `attrib.py` 2, `invent.py` 2, `lock.py` 2, `minion.py` 2, `objnam.py` 2, `shk.py` 2, `zap.py` 2, `detect.py` / `dogmove.py` / `mondata.py` / `mplayer.py` 1 each |
| `artifact` | 10 | `uhitm.py` 3, `mcastu.py` 2, `mhitm.py` 2, `worn.py` 2, `zap.py` 1 |
| `artifact-dmgval` | 4 | `kick.py` 4 |
| `artifact-immovable` | 3 | `kick.py` 3 |
| `quest-artifacts` | 2 | `dogmove.py` 1, `throw.py` 1 |
| `quest-art` | 1 | `zap.py` 1 |

**141 rows, six tokens, one missing system.**  Two of those rows are not
this plan's: `artifact.py` 118-128 / 132-146 (`save_artifacts` /
`restore_artifacts`) carry `save-format` and close with
PLAN-SAVE-RESTORE.md.

## 2. What is already in the tree (and is not a stub)

| piece | where | note |
|---|---|---|
| `Item.oartifact: int = 0` | `types.py` 1442 | C's `obj->oartifact`, the index into `artilist[]`. Today always 0; `getattr(item, "oartifact", 0)` reads exist in `mkobj.py` 1435 and `mplayer.py` 260. |
| the property hook | `props.artifact_properties(mon)` — `props.py` 317 | The **empty** hook the `has_property` query already calls (the UP_ARTIFACT half). |
| one artifact index | `props.ART_EYES_OF_THE_OVERWORLD = 27` — `props.py` 281 | The 5.0 `w_blocks` eyewear case (`MONK`'s quest artifact). |
| the quest-artifact names | `role.Role.questarti` — `role.py` 750 | A string (`"ART_EYES_OF_THE_OVERWORLD"`), one per role, 13 of them. |
| two stand-ins | `attrib.confers_luck`, `weapon.permapoisoned` | The artifact arms are dead today (the `core/artifact.py` docstring says so). |
| the generation hook | `mkobj.mk_artifact`'s `artif` parameter | Accepted and **ignored** (`mkobj.py` 70); the `mksobj(..., artif)` callers already pass it. |

Nothing else exists: no table, no `arti_info`, no `oartifact` writer, no
artifact naming in `objnam`, no `#invoke`, no `artifact_hit`.

## 3. The phases

| Phase | Module | C (fn) | Effort | Depends on |
|---|---|---|---|---|
| 0 | the ledger truth (no code) | — | S | — | LANDED -- five rows added, 2006 + 5 = 2011 rows / 462 tokens |
| A | `core/artifact_data.py` (generated) + the table loader | artifact.c 86-116, 150-156 | S | — |
| B | `core/artifact.py` — the state + the queries | artifact.c 328-513, 1112-1143, 2807-2833, 2298-2305 | M | A |
| C | `core/artifact.py` — the predicates | artifact.c 515-571, 574-623, 625-709, 715-893, 978-1109, 2319-2370, 2375-2424, 2774-2803 | L | B |
| D | `core/artifact.py` — the generation + the naming | artifact.c 171-309, 311-319; `mkobj` / `objnam` / `wish` wiring | M | C |
| E | `core/artifact.py` — the combat | artifact.c 1248-1434, 1446-1721, 2465-2502, 2707-2770 | L | C |
| F | `core/artifact.py` — the effects | artifact.c 2263-2317, 2426-2462 | S | C |
| G | `core/artifact.py` — the invoke family (`#invoke`) | artifact.c 1726-2260 | M | C, F |
| H | `core/artifact.py` — the 5.0 touch family | artifact.c 2507-2705 | M | C |
| I | the disclosure + the closure sweep | artifact.c 1146-1209 | M | all |

### Phase 0 — the ledger truth (S, comments only) — LANDED (2006 + 5 = 2011 rows, tokens remain 462)

- The 72 home rows exist already (`core/artifact.py`'s docstring).  The
  wave added the **only missing rows**: the three `mkobj` `mk_artifact`
  call sites (mkobj.c 889-893, 1098-1102, 1252-1256) and the two
  `objnam` `xname` / `doname` artifact arms (objnam.c 660-661,
  1006-1008).  The wish path needed none: `zap.py` already carries the
  `zap.c 6327-6436` `makewish` row, `objnam.py` the `objnam.c
  4906-4915` and `5405-5415` rows, and `invent.py` the `objnam.c
  1828-1829` row.  The `artifact.c 118-146` pair stays closed by
  deletion (PLAN-SAVE-RESTORE); it is not re-tokenised here.
- **No new tokens**: the six existing ones (`artifacts`, `artifact`,
  `artifact-dmgval`, `artifact-immovable`, `quest-artifacts`,
  `quest-art`) are the vocabulary.  `tests/test_skip_markers.py`'s
  count pin does not move (no row is added or removed here).

### Phase A — the table (S)

New `core/artifact_data.py`, GENERATED by a new
`tools/convert_artifacts.py` from `include/artilist.h` — the
`tools/convert_monsters.py` precedent ("the table is C's, whole; nothing
renumbers").

- `artilist.h` holds **35 `A(...)` rows**: index 0 is the dummy
  (`STRANGE_OBJECT`, `NONARTIFACT`), indices **1..34** are the 34
  artifacts in `ARTI_ENUM` order (`ART_EXCALIBUR` = 1 ... 
  `ART_EYE_OF_THE_AETHIOPICA` = 34).  `props.ART_EYES_OF_THE_OVERWORLD`
  = 27 is the checkpoint that proves the numbering.
- The `Artifact` dataclass carries `struct artifact`'s fields
  (`artifact.h` 44-60): `otyp`, `name`, `spfx`, `cspfx`, `mtype`, the
  three `struct attack` rows (`attk`, `defn`, `cary`), `inv_prop`,
  `alignment`, `role`, `race`, `gen_spe`, `gift_value`, `cost`,
  `acolor`.
- The `SPFX_*` bit constants (`artifact.h` 14-40) and the
  `invoke_prop_types` enum (`artifact.h` 62-75: TAMING ... BLINDING_RAY)
  go to `core/artifact_data.py` as plain ints, C order.
- The loader: `hack_artifacts` (86-107) + `init_artifacts` (110-116) —
  the index -> name map and the `NONARTIFACT` guard, as
  `artifact.artiname(idx)` (150-156) and `artifact.artilist` (a tuple).
- Pins (`tests/test_artifacts.py`): row count 35; index 0 is the dummy
  with `otyp == STRANGE_OBJECT`; `artiname(27) == "The Eyes of the
  Overworld"`; every `role.questarti` string resolves to an index whose
  `Artifact.role` is that role's `Role.mnum`; every `spfx` bit used is a
  named `SPFX_*`.

### Phase B — the state and the queries (M)

- **`World.artifact_info: List[ArtiInfo]`** — C's `struct arti_info
  artiexist[]` (`artifact.h` 79-95): 34 entries with the bitfields
  `exists`, `found`, `gift`, `wish`, `named`, `viadip`, `lvldef`,
  `bones`, `rndm` (read the exact bits from the clone before writing
  the dataclass; the first six are named in the header comment).  Not
  module globals — the architecture rule (state lives on `World`).
- The queries (artifact.c 328-513, 1112-1143, 2807-2833):
  `artifact_name` (328-353), `exist_artifact` (355-366),
  `artifact_exists` (370-405), `found_artifact` (408-417),
  `find_artifact` (421-459 — the name -> artifact lookup `readobjnam`
  calls), `nartifact_exist` (461-471), `artifact_origin` (477-513),
  `discover_artifact` (1112-1127), `undiscovered_artifact` (1130-1143),
  `get_artifact` (2820-2833), `is_art` (2807-2813),
  `artifact_has_invprop` (2298-2305).
- `discover_artifact` / `undiscovered_artifact` are the **discovery
  bookkeeping**: they route through the existing
  `core.rules.apply_discovery` choke point (the `DiscoveryEvent`
  precedent in `core/rings.py`), not a direct `artifact_info` write from
  the producer.
- Pins: `exists` set by the first `artifact_exists`; `found` only after
  the hero sees it; `nartifact_exist` counts `exists`; `find_artifact`
  case-insensitive match (C's `strstri`) and its `NONARTIFACT` return;
  `artifact_origin`'s `lvldef`/`bones`/`rndm` ladder.

### Phase C — the predicates (L)

The bulk of the file, all pure functions over `(artifact, item/monster)`:

- `spec_ability` 515-522, `arti_reflects` 536-550, `shade_glare`
  554-571, `restrict_name` 574-623, `attacks` 625-633, `defends`
  635-683, `defends_when_carried` 686-694, `protects` 697-709.
- `set_artifact_intrinsic` 715-893 — **the one with state**: it is the
  UP_ARTIFACT source for `props.has_property`.  The port derives it on
  query: `props.artifact_properties(mon)` (the empty hook, `props.py`
  317) reads the wielded/worn artifacts' `spfx` / `cspfx` and returns
  the `Prop` set.  Do **not** cache a mask; the port's property model is
  computed (PLAN-EQUIPMENT decision 1).
- `touch_artifact` 907-974, `arti_immune` 978-990, `bane_applies`
  992-1005, `spec_applies` 1008-1060, `spec_m2` 1064-1072, `spec_abon`
  1075-1087, `spec_dbon` 1090-1109.
- The name tables: `abil_to_adtyp` 2319-2341, `abil_to_spfx` 2343-2370,
  `what_gives` 2375-2424.
- The magic-key pair: `is_magic_key` 2774-2786, `has_magic_key`
  2789-2803.
- `confers_luck` (525-533) and `permapoisoned` (2835-2840) are already
  stand-ins in `attrib.py` / `weapon.py` — **re-point them** at the real
  table instead of writing a second copy (the one-home rule).
- Pins: a table per predicate — for each of the 34 artifacts the
  expected `spec_abon` / `spec_dbon` verdict against one matching and
  one non-matching monster; `arti_reflects` for the three reflecting
  artifacts; `shade_glare` for the two shades; `protects`' `PROT_FIRE`
  ladder; `spec_applies`' `SPFX_DALIGN` / `SPFX_DCLAS` / `SPFX_DFLAG1|2`
  arms; `what_gives` for a prop no artifact gives (returns `None`).

### Phase D — the generation and the naming (M)

- `mk_artifact` 171-309 (the big one: the `rn2` ladder over alignment,
  role, `gift_value`, `exists`) and `dispose_of_orig_obj` 311-319.
- `mkobj.py`'s `artif` parameter stops being ignored: `mksobj(..., artif)`
  routes its `mk_artifact` call into `core/artifact.py` at C's position
  (`mkobj.c`), **preserving the draw order** — the makemon / mkobj
  draw-stream pins are the tripwire.
- `restrict_name` (574-623) closes `objnam` 1828-1829 and the
  `readobjnam` "name it Excalibur" path.
- `objnam.xname` / `doname` grow the `artifact_name` prefix (C's
  `"the blessed +2 Excalibur"` shape); the `objnam.py` 2 rows close.
- Pins: `mk_artifact` calls the rng a known number of times per branch
  (a `CountingRng`); an artifact is unique (`exists` blocks a second);
  the `SPFX_NOGEN` arm; the naming round-trip `artifact_name` in
  `xname`; `mkobj`'s draw sequence unchanged for a non-artifact
  `mksobj`.

### Phase E — the combat (L)

- `artifact_hit` 1446-1721 (276 lines) and `Mb_hit` 1248-1434 (187) —
  both are **producers**: they return events / damage numbers and call
  `spec_abon` / `spec_dbon` / `spec_applies`; they mutate nothing.
- `Sting_effects` 2465-2502, `count_surround_traps` 2707-2749,
  `mkot_trap_warn` 2752-2770 (the magic key's trap warning).
- The call sites that close here (one arm at a time, each with its own
  pin): `uhitm.py` 3 `artifact` rows, `mhitm.py` 2, `mcastu.py` 2,
  `zap.py` 1, `kick.py`'s `artifact-dmgval` (4) and
  `artifact-immovable` (3), the `throw.py` 15, `mthrowu.py` 6,
  `monmove.py` 7, `lock.py` 2, `minion.py` 2, `shk.py` 2, `detect.py`
  1, `mplayer.py` 1, `dogmove.py` 1, `mondata.py` 1.
- `weapon.dmgval`'s two STUB comments (`weapon.py` 639-662, 760) are the
  `spec_abon` / `spec_dbon` hooks — they become real calls.
- Pins: the `artifact_hit` dice table (each `SPFX_ATTK` artifact's
  damage roll against a matching and a non-matching monster), the bane
  multiplier, the instakill arms (Vorpal / Magicbane / the `SPFX_BEHEAD`
  roll), `Sting_effects`' message ladder, `count_surround_traps`.

### Phase F — the effects (S)

- `artifact_light` 2263-2275 (+ the `arti_light_radius` /
  `arti_light_description` pair in `light.py`: light.c 880-931, which
  have `artifacts` rows waiting today).
- `arti_speak` 2278-2296 (the "artifact speaks" lines; the
  `apply.py` 92 `arti_speak` row closes).
- `arti_cost` 2308-2317 (the selling price; the `shk.py` 2 rows close).
- `glow_color` 2426-2433, `glow_strength` 2441-2448, `glow_verb`
  2450-2462 (the "glows" messages keyed on the artifact's `acolor`).

### Phase G — the invoke family (`#invoke`) (M)

- The dispatcher `arti_invoke` 2130-2232 and the 13 arms: `invoke_ok`
  1726-1745, `doinvoke` 1748-1759, `nothing_special` 1761-1766,
  `invoke_taming` 1768-1777, `invoke_healing` 1779-1815,
  `invoke_energy_boost` 1817-1835, `invoke_untrap` 1837-1845,
  `invoke_charge_obj` 1847-1864, `invoke_create_portal` 1866-1931,
  `invoke_create_ammo` 1933-1960, `invoke_banish` 1962-2019,
  `invoke_fling_poison` 2021-2037, `invoke_storm_spell` 2039-2051,
  `invoke_blinding_ray` 2053-2086, `finesse_ahriman` 2235-2260.
- The cost ladder: `arti_invoke_cost_pw` 2090-2102, `arti_invoke_cost`
  2105-2128.
- The command surface: `InvokeCommand` in `core/commands.py`, the
  console and web bindings (`#invoke`), the `step` arm.  The `#invoke`
  extended command is **not bound today** — the plan adds it.
- Arms whose machinery is absent get a named `SKIP:` row, not a
  silent `pass` (the storm spells need `zap.dobuzz`; `invoke_banish`
  needs `monmove`; `invoke_create_portal` needs the level-change path).

### Phase H — the 5.0 touch family (M)

- `retouch_object` 2507-2591, `untouchable` 2597-2636,
  `retouch_equipment` 2639-2705 — "touching an artifact you may not
  use".
- Call sites: the `apply.py` retouch arm and the pickup / wield paths
  (`invent.py` 989's `artitouch` is `quest.c`'s, a different function —
  see PLAN-QUEST.md).
- Pins: the refusal for an unaligned touch, the `SPFX_RESTR` case, the
  equipment walk.

### Phase I — the disclosure and the closure sweep (M)

- `disp_artifact_discoveries` 1146-1173 and `dump_artifact_info`
  1176-1209 (the `\`-command listing and the wizard dump).
- `python tools/list_skips.py --need artifacts` (and the five siblings)
  is the work list; every row either closes or is re-tokenised to what
  it *actually* waits for.  When the LAST `artifacts` row closes the
  token retires to `LANDED_SYSTEMS` in the same commit
  (`tools/list_skips.py` + `tests/test_skip_markers.py`'s pin).

## 4. Design decisions that bind

1. **The table is generated, never hand-typed** (`tools/convert_artifacts.py`
   from `include/artilist.h`), and the `ART_*` indices are C's.
2. **`artifact_info` is `World` state**, like `World.toptens` /
   `World.obj_tables` — not a module global.
3. **`set_artifact_intrinsic` is computed**: `props.artifact_properties`
   derives the prop set per query (no cached mask), the same shape as
   `worn_properties`.
4. **`artifact_hit` / `Mb_hit` are producers**: they return the damage
   / the events; the mutation rides `rules.apply_damage` /
   `process_events`.
5. **`Item.oartifact` stays a plain int** — 0 means "not an artifact".
   Every existing `getattr(item, "oartifact", 0)` stays valid.
6. **No artifact is named in the port's demo kit.**  The demo world
   keeps drawing its pinned stream; the artifacts tests build their own
   items.
7. **A wish naming an artifact goes through `find_artifact` +
   `restrict_name`** — the `readobjnam` path, not a second lookup.

## 5. Ledger bookkeeping

- Rows to close: 121 `artifacts` + 10 `artifact` + 4 `artifact-dmgval`
  + 3 `artifact-immovable` + 2 `quest-artifacts` + 1 `quest-art` = 141
  (two of them, the `save_artifacts` pair, belong to the save plan).
- Tokens that retire to `LANDED_SYSTEMS` when their last row closes:
  `artifacts`, `artifact`, `artifact-dmgval`, `artifact-immovable`,
  `quest-artifacts`, `quest-art` — each in the same commit as its last
  row, with the `tests/test_skip_markers.py` pins moved.
- No new tokens are needed.

## 6. Testing — the spec for `tests/test_artifacts.py`

Conventions (`tests/test_rings.py` is the model): items built from the
REAL table row (`Item(otype=..., otyp=int(ObjType.X), oclass=int(ObjClass.WEAPON))`),
worlds from `conftest.make_world` / `make_hero`, dice from
`conftest.SeqRng` (shallow) or a `_ScriptRng` (the deep `mkobj` /
`makemon` chains — the H2b lesson, HANDOFF §2p).

- **A. the table** — 35 rows, index 0 dummy, `artiname`, the
  `questarti` cross-check, `SPFX_*` names.
- **B. the state** — `exists` / `found` / `gift` / `wish` transitions;
  `discover_artifact` through `apply_discovery` (the producer is pure);
  `nartifact_exist`; `find_artifact`'s match rules.
- **C. the predicates** — a table over the 34 artifacts for
  `spec_abon` / `spec_dbon` / `spec_applies` / `arti_reflects` /
  `shade_glare` / `protects` / `arti_immune` / `bane_applies`;
  `artifact_properties`' prop set for a wielded artifact (and its
  absence with the artifact carried but not wielded).
- **D. the generation** — `mk_artifact`'s branch table and draw COUNT
  (`CountingRng`), the uniqueness gate, the naming in `xname`.
- **E. the combat** — `artifact_hit`'s dice per `SPFX_ATTK` artifact
  against a match and a non-match; the bane multiplier; the instakill
  arms; the `dmgval` / `abon` hook reading the artifact table
  (the `weapon.py` STUBs).
- **F. the effects** — `arti_cost`, `arti_speak`'s line,
  `artifact_light`'s radius.
- **G. the invoke** — `invoke_ok`'s gate, `arti_invoke_cost`'s ladder,
  one pin per landed arm and a `pytest.mark.skip`-free named-skip check
  for the deferred ones.
- **H. the touch** — the unaligned refusal.
- **I. determinism** — a world with no artifact makes **no new rng
  draws** in `step`; the `mkobj` draw stream is unchanged for a
  non-artifact `mksobj` (the `test_new_world_draw_sequence_unchanged`
  pattern).

## 7. Gates (per wave, unchanged)

mypy -> flake8 -> black -> whole-suite pytest -> `test_skip_markers.py`
alone -> mutation check every new pin (neuter / run the keyword /
restore by read-back / re-run) -> ledger recount if a row moved ->
`nethack_index/INDEX.md` regenerated -> `CHANGES.md` entry,
`HANDOFF.md` §2, this file's status header -> commit.

## 8. Out of scope

- `save_artifacts` / `restore_artifacts` (artifact.c 118-146) — the
  pickle save needs no code (PLAN-SAVE-RESTORE.md).
- The `#invoke`'s UI *menu* polish; the arm that needs an unported
  system gets a named row.
- The endgame artifacts' use (the Amulet / the invocation) — PLAN-ENDGAME
  territory; this plan only makes the items exist.
