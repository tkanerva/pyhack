# PLAN-POLYMORPH.md — the polymorph system (C: src/polyself.c + the callers in potion.c / zap.c / rings / traps)

Status: **LANDED (phases A-E; the system `core/polymorph.py`, the
potion / wand / trap / ring callers, the `step` timer hook and the
`apply_damage` form-death arm; `tests/test_polymorph.py` pins it).
Phase E's progress: the `worn.can_wear` polyform checks LANDED as
Wave 133, the polymorph KICK-attack loop (`kick_monster`'s Upolyd
AT_KICK arm, dokick.c 183-223) LANDED as Wave 134, the death
ray's form immunity (`zhitu`'s nonliving / is_demon arm, zap.c
4507-4510) LANDED as Wave 135, the genocide scroll's Unchanging
exemption (`do_genocide`'s 2929-2931 arm, the self-genocide kill
gated by `props.has_property(Prop.UNCHANGING)`) LANDED as Wave 136,
and the m_consume_obj polyfood / slimer newcham arm (mon.c 1420-1431;
`newcham` gained C's `mntmp` / NC_SHOW_MSG parameters) LANDED as
Wave 137, the monmove / meatobj polymorph re-read arms (mon.c
1636-1638 / 1717-1718 -- the res == 2 early exit when a devour CHAMs
the eater; m_move's monmove.c 1745 ptr re-read CLOSED as a
VERIFIED-NO-OP) LANDED as Wave 138, and the dogfood polyfood MANFOOD
arm (dog.c 1076-1079 -- a mtame > 1 non-starving pet CONSIDERS a
polyfood corpse; the cham lands through the Wave-137 delegate) LANDED
as Wave 139, and m_lined_up's Upolyd-concealment arm (mthrowu.c
1385-1389 -- a polymorphed hero is NOT lined up on an rn2(25) roll;
the u.uundetected / U_AP_TYPE disjuncts stay behind the new
`hero-disguise` token) LANDED as Wave 140, and weight_cap's
Upolyd arms (hack.c 4313-4323 -- the nymph / cwt / size scaling
behind `rules.is_polymorphed`) LANDED as Wave 141, and the dogmove
vampshifter rows (dogmove.c 811-820 / dog.c 1093-1096 -- the
`is_vampshifter` level upgrade + the garlic arm's disjunct) CLOSED as
NAMED DIVERGENCES as Wave 142 (the per-monster `cham` field the
macros read, monst.h 228-230, is not in the port's table and no pet
ever cham's into a vampirshifter's weak form -- unreachable by design;
Wave 142's verify gate also found the dogmove rows were NOT the last
`poly` rows: fourteen `poly` + eight `polymorph` rows are still live,
waiting for the `cham` / rock / hero-catch / gremlin machinery --
neither token enters `LANDED_SYSTEMS` until its LAST row closes).
The leftovers stay open and are tracked in HANDOFF §5:** the
remaining per-module Upolyd arms (the `poly_when_stoned` rows etc.) + the remaining
"no polymorph" docstring closures
across the tree (each lands as its caller needs it -- §4 item 10's
own rule), the `#monster` abilities and the controlled path (§8's
hand-offs).  The original
plan text below is kept as the spec of record; the tree today carries
the shape of the system in stubs and named skips: `rules.can_polymorph`
(the demon/golem gate), `potions.quaff`'s POLYMORPH arm (renames the
actor "Polymorphed <name>"), `zap._zap_polymorph` (the same trick on a
zap target), the `RIN_POLYMORPH` ring STUB, **no polymorph-trap effect
at all** (`TrapType` has no member for it), and ~20 docstring lines across `worn.py` /
`wield.py` / `kick.py` / `doors.py` / `hunger.py` / `invent.py` /
`mhitu.py` / `uhitm.py` / `weapon.py` / `pickup.py` / `makemon.py` /
`zap.py` / `mthrowu.py` that say "no polymorph" and name this wave as
their owner.  This plan lands the real thing: a hero (and a monster)
whose form is a `mons[]` row, with the C state machine, the callers,
and the per-turn timer.

Ground truth is the NetHack 5.0 C source (local clone at `../NetHack`);
the deep reference is `src/polyself.c` (read in full for this plan)
plus the verified callers cited in §1.  The house conventions hold:
pure functions over `World`, events out, producers through
`rules.process_events`, table-driven deterministic tests with
`SeqRng`, and **C wins wherever a pinned test and C disagree** (the
fidelity rule — re-ground the test, record it in CHANGES.md).

---

## 1. What the C code actually does (reference)

### 1.1 The two forms and the state machine

The hero is a human until something changes that.  C models the change
with one boolean (`Upolyd`) and a small state block:

| C state | Meaning | pyhack field (new, on `Monster`) |
|---|---|---|
| `u.umonnum` / `u.umonster` | the CURRENT form's `mons[]` index; `umonster` is the saved human form | `mnum` (exists) + new `human_mnum` (the saved form; `PM_HUMAN` initially) |
| `Upolyd` | the hero is NOT in human form | computed: `mnum != human_mnum` — **no new field** (decision 2) |
| `u.macurr` / `u.mamax` | the SAVED human abilities (set on human→monster) | new: `saved_abilities` (a dict or tuple) |
| `u.mfemale` | the saved human gender | `saved_female: bool` |
| `u.mh` / `u.mhmax` | the monster form's hit points (the human's `uhp`/`uhpmax` are saved in place) | the hero's `hp`/`max_hp` BECOME the form's — see decision 3 |
| `u.mtimedone` | the polymorph TIMER: turns until rehumanize; `rn1(500,500)` on every form change, prorated by level ratio | new: `polymorph_timer: int = 0` |

The transformation sequences (polyself.c's own header comment):

```
           /-> polymon                 poly into monster form
polyself =
           \-> newman -> polyman       fail to poly, get human form
rehumanize -> polyman                  return to original form
polymon (called directly)              usually golem petrification
```

### 1.2 `set_uasmon()` — the form's intrinsics (C polyself.c 38-135)

Setting a new form recomputes EVERY intrinsic from the `mons[]` row:
the eight elemental resistances from `mresists` (MR_FIRE..MR_ACID,
plus MR_STONE), DRAIN_RES (with the wielded weapon suppressed),
ANTIMAGIC (`dmgtype(AD_MAGM) || baby gray dragon || AD_RBRE`),
SICK_RES (`S_FUNGUS || ghoul`), STUNNED (stalker or bat), HALLUC_RES,
SEE_INVIS / TELEPAT / INFRAVISION / INVIS / TELEPORT /
TELEPORT_CONTROL / LEVITATION (`is_floater`) / FLYING (`is_flyer &&
!is_floater`) / SWIMMING / PASSES_WALLS / REGENERATION / REFLECTING
(silver dragon only) / BLINDED (`!haseyes`) / BLND_RES.  The mechanism
in C is `u.uprops[X].intrinsic |= FROMFORM`; pyhack's `Monster.
intrinsics` set is the port's home — **the whole set is REPLACED from
the row** (`set_uasmon` recomputes, it does not merge; decision 5).

### 1.3 `polymon(mntmp)` — the transformation (C polyself.c 690-960)

The order C follows, which the port keeps:

1. **genocide check** — `G_GENOD` → "You feel rather <type>-ish." +
   `exercise(A_WIS, TRUE)` + return 0 (failure).  `G_EXTINCT` is
   allowed through.
2. the conduct / livelog (named skip: no conduct system).
3. `exercise(A_CON, FALSE)` + `exercise(A_WIS, TRUE)` (named skip: no
   attribute exercise).
4. **save the human stats** (human→monster: `macurr`/`mamax`/`mfemale`;
   monster→monster: restore the human's first, then overwrite with the
   new form's).
5. the mimic / hiding state (named skip: no mimic).
6. **gender**: a form with a fixed gender flips `female` if needed
   (the `dochange` flag) — the message carries it ("You turn into a
   female <x>!").
7. **the message**: "You turn into <an> <form>!" (or "You feel like a
   new <form>!" when the form index is unchanged).
8. **stone**: `Stoned && poly_when_stoned()` → the form becomes
   `PM_STONE_GOLEM` + "You turn to stone!" (`poly_when_stoned` is
   already ported in `core/mondata.py` — it reads `G_GENOD` off the
   MonState).
9. **the timer**: `u.mtimedone = rn1(500, 500)`.
10. `u.umonnum = mntmp; set_uasmon()` — the form and its intrinsics.
11. **strength**: `uasmon_maxStr()` (C polyself.c 1000-1050 — the
    race-table cap; strongmonst forms get max==current, others get
    max only, current clamped down).  The port's `Monster.ustr` has no
    roll table, so this is the flat `18` cap with the strongmonst
    exception (decision 8).
12. the stone / sick / slime cures (`poly_when_stoned`'s stone-resist
    arm, `Sick_resistance`, `Slimed` — named skips: no sick / slime
    state).
13. `check_strangling(FALSE)` (named skip: no strangling amulet).
14. **hands**: `nohands()` → `make_glib(0)` (named skip: no glib
    state — but the `break_armor` half below is live).
15. **hit points**: the form's `mhmax` — dragons (`S_DRAGON && mntmp >=
    PM_GRAY_DRAGON`): `4*mlvl + d(mlvl,4)` (8*mlvl in endgame — the
    port has no endgame, so `4*mlvl + d(mlvl,4)`); golems: `golemhp`
    (named skip: `golemhp` is makemon.c's fixed table — the port's
    golems carry their `m_lev`-driven HP, so the form HP is `d(mlvl,8)`
    like any other); else `mlvl == 0 → rnd(4)` else `d(mlvl, 8)`,
    ×3 for a home elemental.  `mh = mhmax` — the form starts full.
16. **the level proration**: `ulevel < mlvl → mtimedone *= ulevel/mlvl`
    (a low-level hero wears a high-level form for less time).
17. `skinback(FALSE)` if the skin no longer fits (named skip: no
    dragon-scales merge — §5).
18. **`break_armor()`** (C polyself.c 1130-1290): the form's anatomy
    decides what falls off — `breakarm` (a golem etc.: suit DESTROYED +
    the cloak's clasp breaks + the shirt is shredded, with C's lines),
    `sliparm` (the gear falls to the floor, not destroyed), `has_horns`
    (the helmet falls), `nohands || verysmall` (gloves + weapon +
    shield + helmet fall), `slithy || S_CENTAUR` (boots), `!has_head`
    (eyewear).  The pyhack pieces exist: `mondata.nohands` /
    `verysmall` / `has_horns` / `slithy` are ported; the armour half
    routes through `core.worn` (the `setnotworn` + `invent.freeinv` +
    the floor placement the drop wave built); the messages are C's
    verbatim.  This is the plan's biggest single function.
19. `drop_weapon(1)` (C polyself.c 1295-1345): with `alone=1` the
    wielded weapon drops unless the form `cantwield` (nohands); the
    "You find you must drop/release <weapon>!" line; two-weapon ends
    silently (`untwoweapon` — `worn.setworn` already clears
    `twoweap` silently when a slot is displaced, so the port gets this
    for free).
20. `find_ac()` — computed, never cached: the port's `worn.uac()`
    already IS this (decision 4).
21. the trap / stuck arms: the pit timer reset (`set_utrap(rn1(6,2),
    TT_PIT)` — the port's `Monster.stuck` is the trap stand-in, so
    this is the stuck-timer reset arm, the rest named: no in-floor /
    buried-ball / web state beyond `stuck`), the blind cure
    (`was_blind && !Blind` → `make_blinded(0)` — live: `Monster.blind`
    ticks in `rules.tick_actor`), `newsym` (the display half — live:
    `display.docrt` re-renders from tile state, so a form change that
    changes the glyph needs no special case; the monster glyph is
    `Monster.mdata`'s, decision 9).
22. the egg knowledge (named skip: no eggs).
23. the engulf / stuck arms (named skips: no `u.ustuck`).
24. the steed arms (named skip: no steed).
25. `spoteffects(TRUE)` if the new form cannot levitate / fly and
    stands on pool/lava (the port's terrain has pools — the fire
    resistance of the new form decides; live, small).
26. the `Passes_walls` / `likes_lava` / `amorphous` trap arms
    (named skips beyond the pit reset: those trap types do not exist
    in the port's TrapType enum).
27. `disp.botl` / `see_monsters` / `encumber_msg` (the status line is
    the console's; `encumber_msg` is ported — live), `retouch_equipment`
    (named skip), `selftouch` (named skip: no cockatrice corpse
    contact).
28. the `#monster` advice lines (named skip: no #monster).
29. return 1.

### 1.4 `polyman(fmt, arg)` — the human form (C polyself.c 218-290)

The rehumanize half: restore `acurr`/`amax` from `macurr`/`mamax`,
`flags.female = u.mfemale`, `set_uasmon()` back to human, `mh =
mhmax = 0` (the human's `uhp`/`uhpmax` take over — decision 3),
`mtimedone = 0`, `skinback(FALSE)`, `uundetected = 0`, `find_ac()`,
the mimic stop (named skip), `newsym`, the message ("You return to
<race> form!" / "You feel like a new <form>!"), the genocided-self
check (named skip: no genocide), the mimic-blocking toggle (named
skip), `untwoweapon` if the form cannot two-weapon (free via
`setworn`), the pit timer reset, the blind cure, `check_strangling`
(named skip), `spoteffects` (live), `see_monsters`.

### 1.5 `polyself(psflags)` — the entry point (C polyself.c 560-680)

The random-poly path (the one the callers use):

1. `Unchanging` → "You fail to transform!" (named skip: no amulet of
   unchanging).
2. **the system shock** (`!Polymorph_control && !forcecontrol &&
   !draconian && !iswere && !isvamp`): `rn2(20) > ACURR(A_CON)` →
   "You shudder for a moment." + `losehp(rnd(30), "system shock")` +
   `exercise(A_CON, FALSE)` + return.  The port's `losehp` is
   `apply_damage` with `source="system shock"` (the killer text is
   C's `KILLED_BY_AN` "system shock").
3. the controlled path (`getlin` — named skip: no input in the core;
   the wizard-mode arms too).
4. the draconian / were / vampire paths (named skips: no dragon
   armor merge, no werecritters, no vampires-as-hero).
5. **the random pick** (C polyself.c 655-665): `tryct = 200`; pick
   `mntmp = rn1(SPECIAL_PM - LOW_PM, LOW_PM)` — i.e. `rn2(SPECIAL_PM)`
   over the ordinary band — until `polyok(&mons[mntmp])` and not
   `is_placeholder()`.  Both are ported (`mondata.polyok` reads
   `M2_NOPOLY`, `mondata.is_placeholder` exists).
6. **the failure roll**: `!polyok || (!forcecontrol && !rn2(5)) ||
   your_race()` → `newman()` (a new HUMAN, not a monster); else
   `polymon(mntmp)`.  The `rn2(5)` is the 1-in-5 "you feel like a new
   human" arm.
7. the light source (named skip: no light system).

`newman()` (C polyself.c 340-460) — the new-human path: the level
shuffle `newlvl = oldlvl + rn1(5,-2)` clamped to [1, MAXULEV] with the
`ulevelmax` bookkeeping, the 1-in-10 sex change (named skip: the port
has no gender mechanic beyond the name), `adjabil` (named skip),
`rndexp(FALSE)` for the new level's XP (the exper.c `rndexp` is NOT
ported — named skip, the XP stays), `redist_attr` (named skip: the
port's attributes are fixed), the HP recompute (the `uhpinc`-subtract,
`rn1(4,8)`-scale, `newhp`-re-add — the port's `uhpinc[]` exists from
PLAN-EXPERIENCE; `newhp` is the CON-table stand-in `energy.newhp`
already has), the Pw recompute (`ueninc[]` exists), `uhunger =
rn1(500,500)` (PLAN-HUNGER.md §5's named hand-off — **live**), the
sick / stoned cures (named skips), the "Your new form doesn't seem
healthy enough to survive." death arm (live: `apply_damage` with
`source="unsuccessful polymorph"` — the `Polymorph_control` arm is a
named skip), `newuhs` (ported), the message ("You feel like a new
%s!"), `encumber_msg` (live), `retouch_equipment` (named skip),
`selftouch` (named skip).

### 1.6 `rehumanize()` (C polyself.c 1490-1540)

The timer's answer: `Unchanging` arms (named skip), the light source
(named skip), `polyman("You return to %s form!")`, the `uhp < 1`
death arm ("Your old form was not healthy enough to survive." — the
port's `apply_damage` with `source="reverting to unhealthy human
form"`), `nomul(0)` (named skip), `encumber_msg`, `update_inventory`
(named skip), the steed line (named skip), `retouch_equipment` /
`selftouch` (named skips).

### 1.7 The callers (the wiring table)

| Caller | C location | What it calls | pyhack site |
|---|---|---|---|
| potion of polymorph | `potion.c` `peffect_polymorph` (1318) → `polyself(POLY_NOFLAGS)` on the quaffer (gated on `!Unchanging && !Antimagic`); a THROWN polymorph potion hitting a monster goes `potionhit` → `bhitm` → `newcham` | `polyself(0)` on the quaffer | `core/potions.py`'s POLYMORPH arm (today: rename) — **re-routed** |
| wand of polymorph | `zap.c` `weffects` WAN_POLYMORPH / SPE_POLYMORPH (263-310) → `newcham(mtmp, NULL, ncflags)` on the TARGET (a MONSTER polymorph, `monst.c#newcham` — NOT the hero's `polyself`; a hero target is impossible, the wand cannot hit its caster) | `newcham` on the victim | `core/zap.py` `_zap_polymorph` (today: rename) — **re-routed to `newcham`** |
| spell of polymorph | `spell.c` `spelleffects` SPE_POLYMORPH → the same `newcham` | `newcham` on the victim | `core/spells.py` (routes through `zap.py`'s registry today — the re-route lands with the spell) |
| polymorph trap | `trap.c` `trapeffect_poly_trap` (2456-2530) → `polyself(POLY_NOFLAGS)` on the hero (2498), `newcham(mtmp, NULL, NC_SHOW_MSG)` on a monster (2522) | `polyself(0)` / `newcham` | `core/traps.py` `TRAP_EFFECTS` — `TrapType` has **no POLY member today** (the enum is the port's subset; the member is appended, `auto()` so no value shift); the effect **lands here** |
| ring of polymorph | the ring's per-turn tick → `polyself(0)` | `polyself(0)` | `core/rings.py` `tick_rings`' RIN_POLYMORPH STUB — **lands here** |
| the timer | `timeout.c` `nh_timeout` (641-648): every turn `if (u.mtimedone && !--u.mtimedone)` → `rehumanize()` (the `Unchanging` re-arm and the `is_were` `you_unwere` arm are named skips) | `rehumanize()` | `core/step.py`'s hero upkeep (next to `tick_actor` / `tick_energy` / `tick_hunger`) — **new hook** |
| death while polymorphed | `end.c` / `mhitu.c`'s `mh < 1` arm → `rehumanize()` instead of death | `rehumanize()` | `rules.apply_damage`'s hero death arm — **new arm** (decision 6) |
| hunger | `eat.c`'s `Upolyd ? u.mh : u.uhp` read | (read) | `core/hunger.py`'s line-243 comment says the field is missing — decision 3 lands it |
| breath | `zap.c` `ubreatheu` (3030-3036) | (read) | `core/zap.py`'s docstring names this wave as its owner — §5 |
| canwearobj polyform checks | `do_wear.c` `canwearobj` (verysmall / nohands / horns / hooves / foot-traps) | (read) | `core/worn.py`'s named skips — the predicates exist (`mondata.nohands` etc.); the check lands in `can_wear` |
| kick / lock / doors / wield / pickup | their Upolyd arms | (read) | named skips in each module — each lands a one-line arm once `Upolyd` is computable |

### 1.8 What already exists in pyhack (the substrate)

- `core/mondata.py`: `polyok` (`M2_NOPOLY`), `poly_when_stoned`
  (reads `G_GENOD` off the MonState), `nohands`, `verysmall`,
  `has_horns`, `slithy`, `strongmonst`, `is_floater`, `is_placeholder`,
  `can_breathe`, `attacktype_fordmg`, `dmgtype`, `set_mon_data` (the
  `mdata`/`mnum` writers + the movement proration).
- `core/monst.py` / `monst_data.py`: the whole 383-row `mons[]` table
  (`tools/convert_monsters.py`-generated), `PM_HUMAN` and the
  `SPECIAL_PM = 330` band boundary.
- `core/makemon.py`: `mkclass` (the class picker — the controlled-poly
  path's `mkclass_poly` would slot in here later), `rndmonst_adj` (the
  weighted pick — NOT the polyself pick; polyself's is the flat
  `rn2(SPECIAL_PM)` band walk), `adj_lev`.
- `core/rules.py`: `apply_damage` (the only HP writer — the system
  shock and the two death arms route through it), `can_polymorph`
  (today's demon/golem gate — **replaced** by decision 7),
  `process_events`, `tick_actor`.
- `core/worn.py`: `setnotworn` / `setworn` / `uac` / `doddoremarm` /
  `doddotool` — the armour-removal machinery `break_armor` rides.
- `core/invent.py`: `freeinv` / `useup` / `delobj` — the single
  writer; `invent.py`'s `Upolyd` arms (748-749) name this wave.
- `core/drop.py`: `freeinv → flooreffects → place_object → stackobj`
  — the drop chain `break_armor`'s `dropp` rides.
- `core/occupation.py`: the generator-occupation pattern (the
  picklock precedent — the timer is NOT an occupation; it is per-turn
  upkeep, but the pattern for "state that ticks" is established).
- `core/hunger.py`: `uhunger` (the gauge + the `Upolyd ? u.mh :
  u.uhp` read at line 243 — decision 3 closes it).
- `core/energy.py`: `newpw` / `init_energy` / `tick_energy`; and
  `core/experience.py`: `newhp` (the CON-table HP-per-level gain —
  **this** is the `newman` HP recompute's helper, not energy's),
  `pluslvl` / `losexp` / the `uhpinc[]` / `ueninc[]` bookkeeping (the
  `newman` recompute reads it).
- `core/display.py` / `glyph.py`: the memory display (a form change
  needs no special case — the monster is drawn from `mdata`, decision
  9).
- The `#pray` / `#offer` / `#talk` extended-command pattern
  (`commands.py` + the console's `#` ladder) — the `#polymorph` /
  `#change` shape for the controlled path if it ever lands.

---

## 2. Design decisions (decide once, keep consistent)

1. **One new module: `core/polymorph.py`** (the polyself.c port), plus
   the `core/polyself` name kept free for the C-file-named subset if a
   later wave wants it.  Pure functions over `World` + injected `rng`;
   messages out as `MessageEvent`s; the state mutation happens through
   the module's own writers (`polymon` / `polyman` / `rehumanize`),
   which ARE the choke points for form changes — the same way
   `rules.apply_damage` is the choke point for HP.  No new `Event`
   subclass: C's transformation is a pline + a state change, and the
   `MessageEvent` stream carries it (the hunger / experience precedent:
   "no new Event subclasses" is the house policy for state-machine
   ports).

2. **`Upolyd` is computed, never stored.**  `polymorph.is_polymorphed
   (mon)` is `mon.mnum != mon.human_mnum`.  C's `Upolyd` is a boolean
   that must stay in sync with `umonnum`; the port removes the
   possibility of disagreement by construction (the `uac` /
   `current_ability` house style — computed, never cached).  The one
   field that IS new is `human_mnum: int = PM_HUMAN` (the saved human
   form, C's `u.umonster`) and `polymorph_timer: int = 0` (C's
   `u.mtimedone`).  The saved human ABILITIES ride a new
   `saved_abilities: Optional[Tuple[int, ...]]` field (C's
   `macurr`/`mamax` — a tuple of the seven abilities in C's A_* order,
   None while human).

3. **The form's HP IS the hero's HP.**  C keeps `u.mh`/`u.mhmax`
   separate from `u.uhp`/`u.uhpmax` because the human's numbers must
   survive the transformation.  The port collapses them: on
   `polymon`, the form's `mhmax` is computed and WRITTEN to
   `mon.max_hp` / `mon.hp` (the old human numbers are NOT saved —
   they are recomputed from `uhpinc[]` on `rehumanize`, the same way
   `newman` recomputes them; the `uhpinc[]` array IS the saved state,
   C's own bookkeeping).  This keeps `apply_damage`, the status line,
   the hunger read (`Upolyd ? u.mh : u.uhp` — the port reads `hp`
   either way) and every other HP reader unchanged: **one HP field,
   the form decides its size**.  The `hunger.py` line-243 comment
   closes.  Divergence recorded: C's `uhp` survives a monster→monster
   poly (the human's current HP is kept for the return); the port's
   `rehumanize` recomputes `hp = min(hp, uhpmax)` instead — the
   `uhpinc` recompute is C's `newman` path, and a monster→monster poly
   that rehumanizes is the timer's job, where C also recomputes from
   the level.  Verified against C: `polyman` restores `acurr`/`amax`
   but NOT `uhp` — the human's `uhp` is whatever it was when the human
   form was last active, and `setuhpmax`-style clamping applies.  The
   port's `rehumanize` does `mon.hp = min(mon.hp, recomputed_max)`,
   which is C's clamp; the exact-`uhp`-restore arm is a named
   divergence (§5) because the port has no second HP field to restore
   into.

4. **AC is computed, never cached — free.**  `worn.uac(world, mon)`
   already reads `mon.ac` (the BASE body AC) minus the worn gear.  On
   a form change, `mon.ac` is set to the form's `mdata.ac` (C's
   `find_ac()` reads `mons[u.umonnum].ac` as the base) — the one line
   `polymon`'s step 20 becomes.  The `mattacku` differential and the
   `uhitm` side read `uac()` as they already do; a polymorphed hero's
   AC changes with no further wiring.

5. **`set_uasmon` REPLACES the intrinsics.**  C's `PROPSET` writes
   `u.uprops[X].intrinsic |= FROMFORM` per property, but the set is
   recomputed from the row every time (the `|=` is on a per-property
   bit that the recompute owns).  The port's `Monster.intrinsics` is a
   `set[Prop]`: `set_uasmon` clears it and adds the form's properties
   (the eight resistances from `mresists` through the `_MON_RESISTS`
   map `rules.py` already has, plus the `dmgtype`-driven ones —
   ANTIMAGIC / HALLUC_RES / SEE_INVIS / TELEPAT / INFRAVISION / INVIS /
   TELEPORT / LEVITATION / FLYING / SWIMMING / PASSES_WALLS /
   REGENERATION / REFLECTING / BLINDED / BLND_RES / SICK_RES /
   STUNNED / DRAIN_RES).  The FROMFORM / FROMOUTSIDE split (C's
   `u.uprops` two halves) collapses to one set — the port's `props.py`
   docstring already says the extrinsic half is computed per query, so
   the intrinsic half is the only storage; the `FROMFORM` provenance
   is not needed by any ported reader.  Divergence recorded (§5): a
   polymorphed hero who ALSO wears a ring of fire resistance keeps the
   ring's contribution through `worn_properties` (the computed half),
   and losing the form does not touch it — which is C's behaviour too
   (the ring is extrinsic, the form intrinsic; the two halves are
   independent in C's `uprops` as well).

6. **Death while polymorphed rehumanizes instead of dying — one arm
   in `apply_damage`.**  C: `mhitu.c`'s `hitmu` / `zap.c`'s `zhitu`
   reduce `u.mh`; at `mh < 1` the hero rehumanizes with the
   "Your old form was not healthy enough to survive." line + the
   `done(DIED)`-avoiding `newuhs(FALSE)` (life-saving) — but the port
   has no life-saving, so the arm is: `apply_damage`'s hero death
   branch checks `is_polymorphed`; if so, it calls
   `polymorph.rehumanize` (the HP floor: `hp = 1`, the C
   `newuhs(FALSE)`-after-`done(DIED)` state) and emits C's line, and
   the hero SURVIVES with 1 HP in human form.  This is a deliberate
   simplification of C's life-saving-dependent arm (C only reaches
   `rehumanize`-instead-of-death through `lifesaved` or
   `Polymorph_control`; without either, `mh <= 0` IS death and the
   `done(DIED)` fires with the "killed while polymorphed" killer).
   The port's rule: **the first form-death rehumanizes at 1 HP, the
   second kills** — recorded as a divergence (§5) because the port has
   no `u.mh` to die in.  (Alternative: kill outright, matching C
   without lifesaving.  The plan picks rehumanize-at-1 because it
   keeps the demo survivable and the arm is one `if`; the C-faithful
   alternative is a one-line change, noted in the module docstring.)

7. **`can_polymorph` is REPLACED, not extended.**  Today's
   `rules.can_polymorph` (demon/golem) is the demo's placeholder; C's
   gate is `polyok` (`M2_NOPOLY`) + the `!is_placeholder` + the
   `G_GENOD` checks, all of which exist in `mondata.py`.  The new
   `polymorph.can_polymorph(world, mon)` reads them; the old
   `rules.can_polymorph` is deleted and its two callers (`potions.py`,
   `zap.py`) re-routed (decision 10).  Golems and demons are NOT
   universally immune in C — a stone golem IS a polymorph target
   (`polyok` is true; the M2_NOPOLY set is the placeholders, the
   quest-and-role rows and a few uniques) — so the old gate was wrong
   against C and goes (the fidelity rule: C wins).

8. **Strength: the flat cap.**  C's `uasmon_maxStr` reads the
   `Race` attribute tables (`character_race`), which the port has no
   equivalent of (no race system).  The port's rule: `strongmonst`
   forms get `ustr = 18` (max AND current — C's `STR18(100)` is the
   default for a non-race-limited strong form); non-strong forms get
   `AMAX = 18` with the current clamped down if it was higher.  The
   18/50-orc / 18/00-elf / live-giant 18/100 exceptions are named
   skips (§5) — they need the race tables.

9. **The display needs no special case.**  A polymorphed hero is drawn
   with the hero glyph `@` today; C draws the form's monster glyph
   (`mon_to_glyph` → the tile).  The port's console draws the hero as
   `@` regardless of form (the tty stand-in, the web port draws species
   tiles for monsters — a polymorphed hero would need the web port to
   read `mdata` for the hero too, which it can: `Monster.mdata` IS the
   form).  Decision: the console keeps `@` (the human is the hero);
   the web port MAY switch to the form's tile in a follow-up (a
   one-line change in `tiles.py`'s hero arm, not in this plan's
   scope).  The MEMORY display (`display.py`) is unaffected — the
   hero's own glyph is not remembered as terrain.

10. **The callers are re-routed, not duplicated.**  `potions.quaff`'s
    POLYMORPH arm and `zap._zap_polymorph` stop renaming and call
    `polymorph.polyself(world, rng)` on the target.  The trap and ring
    callers land with their own modules' stub-fill (the POLY_TRAP
    effect in `traps.py`, the RIN_POLYMORPH tick in `rings.py`), each
    a one-line call.  The per-turn timer hook lands in `step.py`'s
    hero upkeep, next to `tick_actor` / `tick_energy` / `tick_hunger`
    (C's `monpolmod` position in `allmain.c`).

11. **The rng discipline.**  `polyself`'s draws, in C order: the
    system-shock `rn2(20)` + the `rnd(30)` (shock path only); the
    random pick's `rn2(SPECIAL_PM)` per try (up to 200); the failure
    `rn2(5)`; `polymon`'s timer `rn1(500,500)` + the proration (no
    draw) + the form HP `d(mlvl,4)` (dragon) or `d(mlvl,8)` / `rnd(4)`
    + the home-elemental ×3 (no draw); `newman`'s level `rn1(5,-2)` +
    the HP scale `rn1(4,8)` ×2 (hp + pw) + the sex `rn2(10)` (named
    skip) + `rndexp` (named skip) + `uhunger = rn1(500,500)`.  A
    successful `polymon` on a random pick is therefore: 1 pick draw +
    1 failure roll + 1 timer + 1 HP die = **4 draws** (the demo path's
    budget — pinned by an empty-SeqRng tripwire test).  The draws go
    through the duck-typed `_rnd` / `_rn2` helpers (the kick / detect
    precedent — the demo cave runs on `random.Random`, which has no
    C rng family; for `core.rnd.Rng` the draws ARE C's).

12. **No new commands.**  C's `#polymorph` / `#change` / the
    `POLY_CONTROL` wizard path are input-driven (the `getlin` "Become
    what kind of monster?" prompt) and out of scope (the core has no
    input; the controlled path is the §5 named skip).  The port's
    polymorph is the RANDOM one — the potion, the wand, the trap, the
    ring.  A `#polymorph` extended command that calls
    `polyself(POLY_RANDOM)` is a trivial follow-up if wanted (the
    `#pray` / `#talk` pattern), not in this plan.

---

## 3. The module: `core/polymorph.py`

```python
# public surface (the plan's contract)

def is_polymorphed(mon: Monster) -> bool
    """C: Upolyd -- mon.mnum != mon.human_mnum."""

def can_polymorph(world: World, mon: Monster) -> bool
    """C: polyok(&mons[mon.mnum]) and not is_placeholder(...) and not
    genocided.  Replaces rules.can_polymorph."""

def pick_random_form(world: World, rng) -> Optional[PerMonst]
    """C: polyself's random pick -- rn2(SPECIAL_PM) over the ordinary
    band until polyok and not placeholder; None after 200 tries
    (C's tryct).  NOT rndmonst_adj (that is the weighted spawn pick)."""

def polymon(world: World, mon_id: str, mntmp: PerMonst, rng) -> List[Event]
    """C: polymon() -- the transformation into mntmp.  Returns events;
    mutates mon (the form, the intrinsics, the HP, the timer, the
    armour via break_armor).  The single writer of a form change."""

def polyman(world: World, mon_id: str, fmt: str, arg: str, rng) -> List[Event]
    """C: polyman() -- the human form (the rehumanize half).  The
    single writer of the return-to-human."""

def rehumanize(world: World, mon_id: str, rng) -> List[Event]
    """C: rehumanize() -- the timer's answer.  polyman("You return to
    human form!") + the timer clear + the death arm."""

def polyself(world: World, mon_id: str, rng, *, force: bool = False) -> List[Event]
    """C: polyself(0) -- the entry point.  The system shock, the
    random pick, the 1-in-5 newman failure.  force=True skips the
    shock (C's POLY_CONTROLLED / POLY_FORCECONTROL)."""

def newman(world: World, mon_id: str, rng) -> List[Event]
    """C: newman() -- the new-human path (the level shuffle, the HP/Pw
    recompute, the hunger reset, the death arm)."""

def set_uasmon(world: World, mon: Monster) -> None
    """C: set_uasmon() -- recompute mon.intrinsics from the form's
    mons[] row (the replace, not the merge)."""

def break_armor(world: World, mon_id: str, rng) -> List[Event]
    """C: break_armor() -- the anatomy-driven gear loss (the suit
    destroy / the slip / the horns / the nohands / the slithy / the
    eyewear arms).  Rides core.worn + core.drop."""

def drop_weapon_poly(world: World, mon_id: str, alone: bool) -> List[Event]
    """C: drop_weapon() -- the wielded weapon's fate (alone=1 drops
    unless cantwield)."""

def uasmon_maxStr(mon: Monster) -> int
    """C: uasmon_maxStr() -- the flat 18 cap (decision 8)."""

def tick_polymorph(world: World, mon_id: str, rng) -> List[Event]
    """C: nh_timeout()'s timer half (timeout.c 641-648) -- the per-turn
    decrement; at 0, rehumanize().  Called from step's hero upkeep."""

def newcham(world: World, mon_id: str, rng) -> List[Event]
    """C: newcham() (mon.c) -- the MONSTER polymorph (the wand / spell /
    thrown-potion target).  A mons[] swap + set_mon_data + the HP
    recompute + the message; refuses a !polyok target.  Distinct from
    the hero's polyself / polymon (the hero path is polyself.c's)."""
```

The module docstring carries the named-skips list (the controlled
path, the were / vampire / draconian paths, the mimic, the steed, the
engulf, the eggs, the strangling, the glib, the sick / slime, the
genocided-self, the light source, the conduct, the attribute exercise,
the race-table strength exceptions, the `#monster` advice, the
`retouch_equipment`, the `selftouch`) each with its C span — the
house rule: every skip is named, none is silent.

---

## 4. The wiring (the call sites, in order)

1. **`core/types.py`**: `Monster.human_mnum: int = PM_HUMAN`,
   `Monster.polymorph_timer: int = 0`,
   `Monster.saved_abilities: Optional[Tuple[int, ...]] = None`.
   (Three fields; `mnum` already exists and `set_mon_data` already
   keeps it in step with `mdata`.)

2. **`core/polymorph.py`**: the module (§3).

3. **`core/rules.py`**: DELETE `can_polymorph` (decision 7); add the
   death arm in `apply_damage` (decision 6 — the rehumanize-at-1 HP,
   the "Your old form was not healthy enough to survive." line, the
   `source="reverting to unhealthy human form"` killer text).

4. **`core/potions.py`**: the POLYMORPH arm calls
   `polymorph.polyself(world, actor.id, rng)` instead of renaming
   (decision 10).  The `can_polymorph` import goes.

5. **`core/zap.py`**: `_zap_polymorph` calls `polymorph.newcham`
   (the MONSTER polymorph, `mon.c#newcham` — the wand / spell poly's
   the TARGET, a monster, NOT the hero; a hero target is impossible,
   the wand cannot hit its caster).  `newcham` is the monster half of
   the system (a `mons[]` swap + the `set_mon_data` + the HP recompute
   + the message), distinct from the hero's `polyself` / `polymon`;
   it lands in the same module (§3's surface gains `newcham`).  The
   "cannot be polymorphed" line stays (C's `newcham` refuses a
   `!polyok` target — the port's `can_polymorph` gate answers C's
   "X cannot be polymorphed!" before the swap).

6. **`core/types.py` + `core/traps.py`**: `TrapType.POLY_MORPH`
   (appended to the enum — `auto()`, so no existing value shifts; the
   `S_polymorph_trap` glyph already exists in `glyph.py`) and its
   `TRAP_EFFECTS` entry — `dopolymorphtrap`'s `polyself(0)` on the
   victim.  The trap type has no member today (the enum is the port's
   subset); adding it is the only new enum member this plan needs.

7. **`core/rings.py`**: the `RIN_POLYMORPH` tick (the
   `tick_rings` STUB — C's `monpolmod`-via-ring path: a worn
   polymorph ring rolls `rn2(100)` per turn and poly's on a hit; the
   exact odds are C's, cited in the rings docstring's stub list).

8. **`core/step.py`**: the `tick_polymorph` hook in the hero upkeep
   (next to `tick_actor` / `tick_energy` / `tick_hunger` — C's
   `nh_timeout` timer tick, `timeout.c` 641-648).

9. **`core/worn.py`**: the `can_wear` polyform checks (the
   `verysmall` / `nohands` / `has_horns` / foot-trap arms of
   `canwearobj` — the predicates exist in `mondata.py`; the check is
   a few lines in `can_wear`, answering C's "You are too small to
   wear those." / "You have no hands." / "Your horns get in the way."
   lines).  The `worn.py` docstring's named skips close.
   **LANDED as Wave 133** — with C's OWN message wording (the
   2037-2041 gate says "You can't wear any armor in your current
   form.", not the speculative lines above), the Upolyd gate left
   unported (the pure predicates answer a human form identically --
   the divergence is recorded in `can_wear`'s docstring and
   CHANGES.md Wave 133), and the foot-trap boots arm left a named
   `trap-type` skip (the port's trap-type stand-in).  The slithy /
   centaur boots arms landed too (C 2107-2118).

10. **The one-line Upolyd arms** (each module's docstring names this
    wave as its owner; each lands when the arm is reachable):
    `hunger.py`'s `Upolyd ? u.mh : u.uhp` read (decision 3 — the
    field is `hp` either way, so the arm is just the comment closing);
    `wield.py`'s Upolyd / Glib arms (the `cantwield` read — live once
    `nohands` is the form's); `kick.py`'s Upolyd AT_KICK loop;
    `doors.py`'s no-hands check; `pickup.py`'s poly arms; `mhitu.py`'s
    passive-attack arms (a polymorphed hero with a passive-attack form
    — the `uhitm` side already reads `mdata`, so the arm is live);
    `weapon.py`'s `upolyd` / `poly_lev` parameters (the `hth` / `dbon`
    polyd arms — the call sites pass `is_polymorphed` + the form's
    level).  These are NOT all in this plan's scope (the plan lands
    the SYSTEM; the per-module arms land as their callers need them),
    but the system makes them reachable, and the docstrings' "no
    polymorph" lines become "polymorph is ported; the arm is the
    caller's".

---

## 5. Named skips / divergences (the honest list)

Every skip below is in the module docstring with its C span; none is
silent.  The divergences are recorded here and in CHANGES.md when the
plan lands (the fidelity rule: C wins, the deviation is documented).

**Named skips (the C machinery the port does not have):**

- the controlled poly path (`getlin` "Become what kind of monster?",
  the `name_to_mon` / `name_to_monclass` pickers, the `mkclass_poly`
  retry, the wizard-mode arms) — C polyself.c 590-650;
- the draconian dragon-armor merge (`do_merge` / `armor_to_dragon`) —
  C 700-730;
- the werecritter shift (`do_shift` / `were_beastie` /
  `counter_were`) — C 730-740;
- the vampire shift (`do_vampyr`) — C 740-760;
- the mimic / `M_AP_TYPE` state (the hiding arms of `polymon` /
  `polyman`) — C 760-770, 250-260;
- the steed arms (`u.usteed` / `dismount_steed` /
  `can_ride`) — C 880-900;
- the engulf / `u.ustuck` arms (`expels` / `set_ustuck` / `uunstick`)
  — C 860-880;
- the egg knowledge (`lays_eggs` / `learn_egg_type`) — C 850-860;
- the strangling amulet (`check_strangling` / `AMULET_OF_STRANGULATION`)
  — C 180-210;
- the glib state (`make_glib` / `Glib`) — C 830;
- the sick / slime / stoned state (`Sick` / `Slimed` / `Stoned` /
  `make_sick` / `make_slimed` / `make_stoned`) — C 800-830 (the
  `poly_when_stoned` arm IS live — it reads the MonState, not a
  status field);
- the genocided-self check (`ugenocided` / `find_delayed_killer`) —
  C 270-290;
- the light source (`emits_light` / `new_light_source` /
  `del_light_source`) — C 670-680;
- the conduct / livelog (`u.uconduct.polyselfs` / `livelog_printf`) —
  C 720-730;
- the attribute exercise (`exercise(A_CON/WIS/STR)`) — C 730, 810,
  1180 (the port has no exercise system);
- the race-table strength exceptions (`uasmon_maxStr`'s
  `character_race` / the 18/50-orc / 18/00-elf / live-giant 18/100
  arms) — C 1000-1050 (decision 8's flat 18);
- the `retouch_equipment` / `selftouch` (the cockatrice corpse
  contact) — C 940, 960;
- the `#monster` advice lines — C 960-1000;
- the `Polymorph_control` / `Unchanging` / `Stunned` / `Unaware`
  arms — C 565, 575 (no amulet-of-unchanging, no stun state beyond
  the port's `stuck`);
- the `newman` sex change (`change_sex` / `poly_gender`) — C 380
  (the port has no gender mechanic beyond the name);
- the `newman` XP recompute (`rndexp`) — C 395 (the exper.c `rndexp`
  is not ported; the XP stays at the old level's value);
- the `newman` attribute recompute (`redist_attr` / `adjabil`) —
  C 390 (the port's attributes are fixed);
- the `dobreathe` / `dospit` / `doremove` / `dospinweb` / `dosummon`
  / `dogaze` / `dohide` / `dopoly` / `domindblast` (#monster
  abilities) — C 1540-1900 (these are the FORM's abilities, not the
  transformation; they land with the #monster wave, if ever);
- the `were_summon` / `cloned_mon` / `create_critters` — the
  makemon.c group machinery (PLAN-MAKEMON phase F's owner).

**Divergences (the port's deliberate simplifications, recorded):**

1. **`Upolyd` is computed** (`mnum != human_mnum`), not a stored
   boolean — no field can disagree with the form.  (C: `Upolyd` is a
   boolean kept in sync by hand; the port removes the hand.)
2. **One HP field.**  C's `u.mh`/`u.mhmax` collapse into the hero's
   `hp`/`max_hp`; the human's numbers are recomputed from `uhpinc[]`
   on rehumanize, not restored from a saved pair.  The exact-`uhp`
   restore arm (C `polyman`'s `u.mh = u.mhmax = 0` + the human's
   `uhp` surviving) is a named divergence: the port's `rehumanize`
   clamps `hp` to the recomputed max instead.
3. **The death arm rehumanizes at 1 HP** (decision 6) instead of C's
   `done(DIED)`-with-lifesaving.  The C-faithful alternative (kill
   outright) is a one-line change; the plan picks survivability for
   the demo.
4. **`can_polymorph` is the `polyok` + placeholder + genocided gate**
   (decision 7), replacing the demo's demon/golem placeholder — C
   wins (a stone golem IS a poly target).
5. **Strength is the flat 18 cap** (decision 8), not the race-table
   exceptions.
6. **The intrinsics are one set** (decision 5), not C's
   `intrinsic`/`temp` + `FROMFORM`/`FROMOUTSIDE` provenance halves —
   the port's `props.py` already computes the extrinsic half per
   query, so the intrinsic half is the only storage and the
   provenance is not read by any ported code.
7. **The console draws the hero as `@` regardless of form** (decision
   9); the web port's species-tile switch is a follow-up, not in
   scope.
8. **No light source, no conduct, no exercise** (the named skips
   above) — the transformation is silent where C would log / exercise.

---

## 6. Testing — the spec for `tests/test_polymorph.py`

Conventions (match `tests/test_worn.py` / `tests/test_rings.py`):
build the hero with `conftest.make_world` / `make_hero`; deterministic
dice from `conftest.SeqRng`; the architecture under test: `polymon` /
`polyman` / `rehumanize` / `polyself` are **producers** (they return
events and mutate `World` through their own writers — the form-change
choke point); `tick_polymorph` is called by `step`.

### A. The state machine (the headline)

1. `test_upolyd_is_computed` — `is_polymorphed(hero)` is False
   initially; after `polymon(world, "player", MONS[PM_KOBOLD], rng)`,
   `hero.mnum == PM_KOBOLD` and `is_polymorphed` is True; after
   `rehumanize`, `hero.mnum == PM_HUMAN` and it is False again.  No
   `Upolyd` field exists (the test asserts the computed answer, not a
   stored flag).
2. `test_human_mnum_is_the_saved_form` — a monster→monster poly keeps
   `human_mnum == PM_HUMAN` (the saved form is the human, not the
   previous monster); a rehumanize restores `mnum == human_mnum`.
3. `test_polymorph_timer` — `polymon` sets `polymorph_timer` to
   `rn1(500,500)` (the SeqRng preset IS the returned die — §4's house
   rule, the HANDOFF's Wave 38 lesson); `tick_polymorph` decrements it
   each turn; at 0 it calls `rehumanize` (the form reverts, the
   message "You return to human form!" rides the same turn's events).
4. `test_level_proration` — a `ulevel < form.mlevel` hero gets
   `polymorph_timer *= ulevel / mlevel` (the C proration, pinned at
   the exact integer division).

### B. The form's stats

5. `test_form_hp` — `polymon` into a `mlevel 3` monster sets
   `max_hp == d(3,8)` (the SeqRng preset pins the die) and `hp ==
   max_hp`; a `mlevel 0` form gets `rnd(4)`; a dragon (`S_DRAGON &&
   mntmp >= PM_GRAY_DRAGON`) gets `4*mlvl + d(mlvl,4)`; a home
   elemental's HP is ×3.
6. `test_form_ac_is_the_base` — `polymon` into a monster with
   `mdata.ac == 0` sets `hero.ac == 0` (the BASE body AC); `worn.uac()`
   reads it (the effective AC changes with no further wiring — the
   `mattacku` differential test, if any, reads `uac`).
7. `test_intrinsics_replaced_not_merged` — `polymon` into a fire-
   resistant form (e.g. a red dragon, `MR_FIRE`) sets
   `Prop.FIRE_RESISTANCE in hero.intrinsics`; `rehumanize` clears it
   (the human has no fire resistance).  A hero who ALSO wears a ring
   of fire resistance keeps the ring's contribution through
   `worn_properties` after rehumanize (the extrinsic half is computed,
   decision 5).
8. `test_strongmonst_gets_18` — `polymon` into a `strongmonst` form
   (e.g. a hill giant) sets `hero.ustr == 18`; a non-strong form caps
   `AMAX` at 18 and clamps the current down.

### C. The armour (break_armor)

9. `test_breakarm_destroys_the_suit` — a hero wearing a suit
   `polymon`s into a `breakarm` form (e.g. a stone golem): the suit is
   DESTROYED (`invent.delobj` / `useup` — the item is gone), the cloak
  's clasp breaks (the cloak falls, NOT destroyed), the shirt is
   shredded (destroyed), with C's lines ("You break out of your
   armor!", "The clasp on your cloak breaks open!", "Your shirt rips
   to shreds!").
10. `test_sliparm_drops_the_gear` — a `sliparm` form (e.g. a
   floating eye): the suit / cloak / shirt FALL to the floor (not
   destroyed — `place_object` + `stackobj`, the drop chain), with C's
   lines ("Your armor falls around you!", "You shrink out of your
   cloak!", "You become much too small for your shirt!").
11. `test_horns_drop_the_helmet` — a `has_horns` form (e.g. a
   minotaur): the helmet falls ("Your helm falls to the <surface>!").
12. `test_nohands_drops_gloves_weapon_shield` — a `nohands` form (e.g.
   a jelly): the gloves + the wielded weapon + the shield + the helmet
   all fall ("You drop your gloves and weapon!", "You can no longer
   hold your shield!", the helm line).
13. `test_slithy_drops_boots` — a `slithy` form (e.g. a snake): the
   boots fall ("Your boots slide off your feet!").
14. `test_eyewear_falls_without_a_head` — a form with `!has_head`
   (the port's `haseyes` / `has_head` predicates — verify against
   `mondata.py`; a floating eye has no head): the blindfold / lenses
   fall ("Your lenses fall off!").
15. `test_rings_stay_worn` — a `nohands` form keeps the rings worn
   (C: "rings stay worn even when no hands" — the comment in
   `break_armor`, C 1280).

### D. The entry point (polyself)

16. `test_system_shock` — `polyself` with `SeqRng` set so the
    `rn2(20) > ucon` arm fires: "You shudder for a moment." + the
    `rnd(30)` damage through `apply_damage` (`source="system shock"`),
    no form change.  With `ucon` high enough to pass, no shock.
17. `test_random_pick_is_polyok` — `pick_random_form` never returns a
    `!polyok` or placeholder or genocided form (the 200-try walk; the
    test builds a world with a genocided species and asserts the pick
    skips it).
18. `test_one_in_five_newman` — `polyself` with `SeqRng` set so the
    `!rn2(5)` arm fires: `newman` runs (the level shuffle, the
    "You feel like a new human!" line) instead of `polymon`.
19. `test_newman_level_shuffle` — `newman` sets `ulevel` to
    `old + rn1(5,-2)` clamped to [1, MAXULEV], with the `ulevelmax`
    bookkeeping (the level-down drops the peak by the same amount).
20. `test_newman_hunger_reset` — `newman` sets `uhunger = rn1(500,500)`
    (PLAN-HUNGER §5's named hand-off — the test pins the C draw).
21. `test_newman_death_arm` — `newman` with `hp <= 0` after the
    recompute: "Your new form doesn't seem healthy enough to survive."
    + the `apply_damage` death (`source="unsuccessful polymorph"`).
    The `Polymorph_control` arm is a named skip.

### E. The death arm (apply_damage)

22. `test_form_death_rehumanizes` — a polymorphed hero takes lethal
    damage: `apply_damage`'s death arm calls `rehumanize` (the form
    reverts, `hp == 1`, the "Your old form was not healthy enough to
    survive." line) and the hero SURVIVES (decision 6).  The second
    form-death kills.
23. `test_human_death_is_unchanged` — a HUMAN hero's `apply_damage`
    death arm is unchanged (no rehumanize; the `GameOverEvent` fires).

### F. The callers (the re-routes)

24. `test_potion_polymorph_poly_s` — quaffing a potion of polymorph
    calls `polyself` on the quaffer (the form changes, NOT a rename —
    the old "Polymorphed <name>" test is RE-GROUNDED per the fidelity
    rule).
25. `test_wand_polymorph_poly_s_the_target` — zapping a wand of
    polymorph poly's the TARGET (the form changes; the "cannot be
    polymorphed" line stays for a `!polyok` target).
26. `test_poly_trap_poly_s_the_victim` — stepping on a polymorph trap
    poly's the hero (the `TRAP_EFFECTS` registry entry).
27. `test_polymorph_ring_ticks` — a worn `RIN_POLYMORPH` ring rolls
    per turn and poly's on a hit (the `tick_rings` STUB closes).
28. `test_step_hooks_tick_polymorph` — `step` calls `tick_polymorph`
    in the hero upkeep (the timer decrements across turns; at 0 the
    rehumanize rides the turn's events).

### G. Determinism / regression

29. `test_polyself_draw_budget` — a successful random `polyself` on a
    `SeqRng`-controlled world makes exactly 4 draws (the pick + the
    failure roll + the timer + the HP die — decision 11's budget); an
    empty-SeqRng tripwire (no draws beyond the budget).
30. `test_new_world_draw_sequence_unchanged` — the existing
    `test_new_world_makes_no_new_rng_draws` stays green (the new
    fields are zero-default; no draw is taken at world creation).
31. `test_demo_path_unchanged` — the demo hero (human, no poly gear)
    steps the same as before (the `tick_polymorph` hook is draw-free
    for a non-polymorphed hero — the empty-SeqRng tripwire).

---

## 7. Execution order

1. **Phase A — the substrate**: the three `Monster` fields
   (`human_mnum` / `polymorph_timer` / `saved_abilities`),
   `core/polymorph.py`'s `is_polymorphed` / `can_polymorph` /
   `set_uasmon` / `pick_random_form` (the pure reads + the form
   pick), the `rules.can_polymorph` deletion + the two caller
   re-routes.  Tests: A1, A2, B5 (the `can_polymorph` gate), D17.
2. **Phase B — the transformation**: `polymon` + `polyman` +
   `rehumanize` (the state machine, the intrinsics, the HP, the AC,
   the timer, the strength), `break_armor` + `drop_weapon_poly` (the
   gear loss), the `apply_damage` death arm (decision 6).  Tests:
   A1-A4, B5-B8, C9-C15, E22-E23.
3. **Phase C — the entry point**: `polyself` + `newman` (the system
   shock, the random pick, the 1-in-5 failure, the level shuffle, the
   HP/Pw recompute, the hunger reset, the death arms).  Tests: D16-D21,
   G29.
4. **Phase D — the callers**: the `potions` / `zap` / `traps` /
   `rings` re-routes + the `step` tick hook.  Tests: F24-F28, G30-G31.
5. **Phase E — the paperwork**: the `worn.can_wear` polyform checks
   (the `verysmall` / `nohands` / `has_horns` arms); the per-module
   Upolyd arms that become reachable (the docstrings' "no polymorph"
   lines close); the CHANGES.md entry with the divergences; the
   `done/README.md` row.  Tests: C9-C15 (the `can_wear` arms), the
   keymap table test (no new keys — decision 12).

The plan is **dependency-correct**: phase A is the pure reads (no
state change), phase B is the state machine (the choke points), phase
C is the entry point (the callers' shape), phase D is the wiring (the
re-routes), phase E is the reachability (the arms that were dead
without a form).  Each phase's tests land with it (the house rule: a
phase is not "landed" until its tests are green).

---

## 8. What this plan does NOT do (the hand-offs)

- **The controlled poly path** (`#polymorph` / `#change` / the
  `getlin` picker) — §5's named skip; a trivial follow-up if wanted
  (the `#pray` / `#talk` pattern), not in this plan.
- **The #monster abilities** (`dobreathe` / `dospit` / `dogaze` /
  `dohide` / `dosummon` / `dospinweb` / `doremove` / `domindblast`) —
  C polyself.c 1540-1900; these are the FORM's abilities, not the
  transformation.  They land with the #monster wave, if ever (the
  `#monster` command does not exist in the port).
- **The dragon-scales merge** (`uskin` / `armor_to_dragon` / the
  `do_merge` path) — §5's named skip; needs the dragon-armor items
  (PLAN-MKOBJ's artifact wave, if ever).
- **The werecritter / vampire paths** — §5's named skips; need the
  were / vampire mechanics (no role system in the port).
- **The `ubreatheu` hero breath** (C zap.c 3030-3036) — the breath
  weapon of a polymorphed form.  `core/zap.py`'s docstring names this
  wave as its owner, but the breath itself is PLAN-BREATH's engine
  (landed); the hero-side caller (`dobreathe` → `ubreatheu`) lands
  with the #monster wave (the breath is a FORM ability, not a
  transformation).  Noted here so the owner is not lost.
- **The `mhitu` passive-attack arms** (a polymorphed hero with a
  passive-attack form — `uhitm`'s "still a monster" branch) — the
  `uhitm` side already reads `mdata`, so the arm is reachable; it
  lands with the `uhitm` completion wave (the port's `uhitm` is a
  subset).
- **The `mthrowu` Upolyd-concealment arm** (C mthrowu.c 1385-1388) —
  §5's named skip in that module; lands with the `mthrowu` completion
  wave.
- **The gender mechanic** (`change_sex` / `poly_gender` / the
  `mfemale` save) — §5's named skip; the port has no gender mechanic
  beyond the name (the `female` field exists but nothing reads it for
  gameplay).
- **The race / role systems** (`character_race` / `adjabil` /
  `redist_attr` / the strength-table exceptions) — the port has no
  race / role selection (the demo hero is human / Wizard); these land
  with the role wave, if ever.

---

## 9. Cross-references (the plans that name this wave)

- **PLAN-BREATH.md** §5.11 / §8: "polymorph / undead turning rows are
  untouched"; `ubreatheu` / `dobreathe` "need the hero polymorphed
  into a monster form (`polyself.c`, 34 functions, `none`).  Deferred
  with the polymorph wave."  This plan lands the form; the breath
  caller is the §8 hand-off above.
- **PLAN-RING.md** phase 6 item 6: "Fill the STUB active effects as
  their systems land (hunger, polymorph, ...)"; the `RIN_POLYMORPH`
  tick is phase D item 7 above.
- **PLAN-HUNGER.md** §5 item 7: "Polyself nutrition (`polyself.c`
  `uhunger = rn1(500,500)`) and the polymorphic `is_edible` branches —
  land with the polymorph port."  Phase C item 20 above lands the
  nutrition; the `is_edible` polymorphic branches are a named skip
  (§5) — they need the fire-elemental / metallivorous / slimes /
  golems edibility rules, which are `eat.c`'s, not `polyself.c`'s.
- **PLAN-ARMOR.md** §5: "the polyform checks (`verysmall`/`nohands`/
  horns/hooves/foot-traps) are dead without polymorph — dropped,
  noted."  Phase E item 9 above lands them.
- **PLAN-THROW.md** §5.9: `ucatchgem` / `u_catch_thrown_obj` "needs a
  free hand, a polymorphed hero" — deferred; the free-hand check is
  `nohands` (reachable now), the catch itself is a throw-wave follow-up.
- **PLAN-MKOBJ.md** row: `stone_object_type` / `stone_furniture_type`
  "deferred (needs the polymorph system)" — the stone-to-flesh
  classification; reachable now (the form's `poly_when_stoned` arm is
  live), the classification itself is a mkobj follow-up.
- **PLAN-MAKEMON.md** §5-G: the trap-type table + `mktrap_victim` —
  the POLY trap effect (phase D item 6) is the trap-type table's
  polymorph row; the rest of the table is PLAN-MAKEMON's.
- **PLAN-INVENT.md** phase D: the `Upolyd` / wounded-leg / steed /
  boots-sequencing arms of `weight_cap` (C hack.c 4313-4323) — "the
  port has no polymorph (the hero is always `PM_HUMAN`), so ..."
  (invent.py 748-749).  The `Upolyd` arm is reachable now (the size
  scaling needs the form's `msize`, which `PerMonst` has); it lands
  with the invent completion wave.
- **PLAN-KICK.md** phase A: "`verysmall` — false for the human hero,
  kept so a polymorphed one would answer C's lines" (kick.py 39) —
  the arm is reachable now; the `Upolyd && AT_KICK` attack loop lands
  with the kick completion wave.
- **HANDOFF.md** / **CHANGES.md**: the ~20 "no polymorph" docstring
  lines across the tree name this wave as their owner; phase E closes
  them (the docstrings' lines become "polymorph is ported; the arm is
  the caller's").
- **ARCHITECTURE.md** "Suggested next steps": the queue does not name
  polymorph explicitly, but the `RIN_POLYMORPH` ring stub, the
  POLY_TRAP trap, the `ubreatheu` breath and the ~20 named skips all
  point here.  This plan is the polymorph wave the queue has been
  deferring to.

---

## 10. The fidelity rule (restated, because this plan exercises it)

Where C and a pinned test disagree, **C wins and the test is
re-grounded** (ever documented, never silently).  This plan re-groots
at least two: the `potions.py` "Polymorphed <name>" rename test
(decision 10 — the potion poly's, it does not rename) and the
`rules.can_polymorph` demon/golem gate (decision 7 — C's `polyok` is
the gate, golems are NOT universally immune).  Both are recorded in
CHANGES.md when the plan lands, per the house rule.