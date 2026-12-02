# Session log: `tests/test_spells.py` (verified)

Verified against `src/spell.c` (`dowizcast` 786-815, `docast` 818-829,
`spelleffects_check` 1219-1380, `spelleffects` 1384-1603, `percent_success`
2170-2283, `study_book` 467-641, `age_spells` 667-682, `rejectcasting`
686-708), `src/zap.c` (`weffects` 3444-3490, `spell_damage_bonus`
3492-3516, `spell_hit_bonus` 3522-3558, `zapyourself`'s SPE_HEALING arm
2922-2927, `bhit` 3841-4150, `zhitm` 4251-4412, `ubuzz`/`buzz`/`dobuzz`
4772-5051, `bounce_dir` 4677-4715, `zap_hit` 4718-4734),
`src/mhitm.c` (`sleep_monst` 1222-1246, `slept_monst` 1248-1257),
`src/potion.c` (`healup` 1428-1458), `include/spell.h` (36
`SPELL_LEV_PW`, 12 `MAX_SPELL_STUDY`), `include/objects.h` (1277-1281 the
`SPELL()` macro, 1293-1411 the 39 spellbook rows), `include/obj.h` 169
(`spestudied` == `usecount`), `include/mondata.h` 218-220 (`nonliving`).

## Verdict

**Three tests carried a C claim in their NAME** (the beam stops at the
first monster; a wall stops the beam; the book is consumed after the last
charge), and the first two were false for C's RAY-spell walker, the third
is not a C rule at all.  No assertion was outright impossible against C,
so the values stand -- but every docstring that claimed C behaviour was
rewritten and the three tests are now named `test_port_*` (plus one added
assertion that the dead book left the pack as well as the world).

## The five load-bearing C facts

1. **The price ladder is real.**  `spelleffects_check` does
   `*energy = SPELL_LEV_PW(spellev(spell))` and `spell.h 36` is
   `#define SPELL_LEV_PW(lvl) ((lvl) * 5)`.  `spellev` is `oc_level`, and
   the `SPELL()` macro (objects.h 1277-1281) puts its 6th argument
   (`level`) into `oc_oc2` == `oc_level`.  So the file's numbers are
   right: magic missile **2 -> 10** (objects.h 1297-1298), sleep **3 ->
   15** (1304-1305), fireball **4 -> 20** (1300-1301), polymorph **6 ->
   30** (1388-1390), finger of death **7 -> 35** (1306-1307).  HEALING
   is **level 1 -> 5** (1313-1315; the test never asserts its Pw).
   `u.uen -= energy` happens in *spelleffects* (1397), only after the
   check returns FALSE, and the refusal arm sets `res = ECMD_OK` -- so
   "energy unchanged AND no turn spent" is a C rule, not a port choice.
2. **Two different beam walkers.**  Only the five contiguous RAY rows
   `SPE_MAGIC_MISSILE .. SPE_FINGER_OF_DEATH` (objects.h 1296-1307,
   "must be in this order; see buzz()") reach `ubuzz`/`dobuzz`
   (zap.c 3475-3476) with `nd = u.ulevel / 2 + 1`.  Everything IMMEDIATE
   (healing, polymorph, cancellation, teleport away, force bolt, ...)
   takes `weffects`' `bhit(u.dx, u.dy, rn1(8, 6), ZAPPED_WAND, bhitm,
   bhito, &obj)` (3462) -- the *same* walker as a thrown missile, which
   stops on the first monster it affects (`(*fhitm)(mtmp, obj)` -> stop,
   else `range -= 3`, 4044-4051) and one square in front of a wall
   (4090-4093).
   **`dobuzz` does not stop at a monster**: a hit costs `range -= 2`
   (4965) and the loop walks on, so one magic missile hits the whole
   line (this is why one wand of death clears a corridor).  The *only*
   spell that breaks there is the fireball -- `if (mon) { if (fireball)
   break; ...}` (4879-4880) then `explode(sx, sy, type, d(12,6), 0,
   EXPL_FIERY)` (5041).  Cone of cold does *not* (`fireball` is
   `type == ZT_SPELL(ZT_FIRE)` only, 4807).
   => the port's "one line, stop at the first monster, stop at the wall"
   walker matches C for the four IMMEDIATE rows it ports and simplifies
   the three RAY rows it ports (magic missile, sleep, death).
3. **A wall does not stop a `dobuzz` bolt -- it bounces.**  `STONE` (and
   off-map) is tested *before* the monster lookup and jumps to
   `make_bounce` (4848-4849); `make_bounce` spends one more range point,
   prints "The <bolt> bounces!" and calls `bounce_dir`.  A bolt with a
   zero delta on either axis -- any straight N/S/E/W zap -- reverses with
   **no draw** (`!*ddx || !*ddy`, 4682) and flies back at the caster,
   where the `u_at(sx, sy) && range >= 0` arm makes it hit the hero
   (4971-5006).  A diagonal bolt reverses only 1 time in `bchance`
   (10 for stone/off-map, 20 for a mines wall, 75 otherwise,
   5017-5019).  The port stops the bolt instead; the goblin behind the
   stone survives either way, so only the name and the wording had to
   change.
4. **The per-spell effects are dice, not constants.**
   * magic missile: `tmp = d(nd, 6)` + `spell_damage_bonus(tmp)` when the
     zapper is a spellcaster (zhitm 4265-4273); the bonus is 0 for Int 15
     while `u.ulevel < 5` (3506-3507) -> 1d6 at level 1.  The port's
     `SeqRng(2, 3, 5)` = range then a 5 is C-consistent (8 - 5 = 3).
   * sleep: `sleep_monst(mon, d(nd, 25), type == ZT_WAND(ZT_SLEEP) ?
     WAND_CLASS : '\\0')` (4306-4312) -> **one 1d25 roll**, so the pinned
     flat 25 is the die's MAXIMUM; `sleep_monst` (mhitm.c 1222-1246)
     checks `resists_sleep`/`defended(AD_SLEE)` first, ADDS to `mfrozen`
     (a *frozen* counter, NOT `msleeping`), caps at 127, and `dobuzz`
     skips the wakeup for ZT_SLEEP (4961-4962).
   * finger of death: a living target dies outright (`tmp = mon->mhp + 1`,
     no saving throw, 4328/4354) unless `nonliving(data) ||
     is_demon(data) || is_vampshifter(mon) || resists_magm(mon)`
     (4322-4323).  `nonliving` = `is_undead || PM_MANES || is_golem ||
     S_VORTEX` (mondata.h 218-220) -- **undead is one of five escapes**.
     A Rider is not in the list (dobuzz 4901-4915) and Death is *healed*
     by the ray (4315-4321).
   * healing: `zapyourself`'s arm is `healup(d(6, 4), 0, FALSE,
     obj->blessed || otyp == SPE_EXTRA_HEALING)` (2922-2927) -> **6d4 =
     6..24**, with `nxtra` 0 so the overflow arm can only clamp at the
     unchanged max (potion.c 1428-1441).  Note this is NOT the potion's
     `8 + d(4 + 2*bcsign, 4)`.  And C heals the *target* of the bolt, not
     the caster: even an IMMEDIATE row asks for a direction and hands the
     pseudo object to `weffects` (1479-1512); the caster is healed only
     when the direction is self (`.`).
5. **Casting never consumes a book.**  `docast` casts from
   `svs.spl_book[]` (818-829) and `spelleffects` builds a throw-away
   `pseudo` object with `quan = 20L; /* do not let useup get it */`
   (1401-1403).  The book dies in `study_book` (467-641): a cursed or
   too-hard read can crumble it ("The spellbook crumbles to dust!",
   `gone || !rn2(3)`, 605-619), and re-reading a known spell past
   `MAX_SPELL_STUDY` (3) fades it to blank paper (400-411).  The counter
   is `obj->spestudied`, the `usecount` overload (obj.h 169) -- not
   `obj->spe`.  So `Item.spe` as a book "charge" is a **port model**.

## Corrections made (documentation, not values)

| test | what was wrong | now |
| --- | --- | --- |
| `test_beam_hits_first_monster_only` | "NetHack beams stop at the first hit monster" -- false for `dobuzz` | renamed `test_port_beam_stops_at_the_first_monster`; docstring states the `range -= 2` pass-through, the fireball exception and `nd = u.ulevel/2 + 1` |
| `test_wall_stops_beam` | "a wall stops the beam" -- false, C bounces | renamed `test_port_beam_stops_at_stone`; docstring states `make_bounce`/`bounce_dir` and that the goblin is safe either way |
| `test_sleep_spell` | "the sleep ray itself draws nothing (the flat 25 turns)" | docstring states `d(nd,25)`, `mfrozen`, the 127 cap and the resistance gate |
| `test_healing_spell` | "the flat healing draws nothing" | docstring states `healup(d(6,4), 0, ...)`, the 6..24 range, the nxtra-0 clamp, and that C heals the *target* |
| `test_death_spell_ignored_by_undead` | implied undead is the whole immunity | docstring lists all five C escapes (`nonliving`/demon/vampshifter/`resists_magm`, plus the Rider and Death arms) |
| `test_book_consumed_after_last_charge` | the name *is* a C claim | renamed `test_port_book_charge_model_consumes_the_book`; docstring says PORT ONLY and spells out `study_book`; added `assert w.hero.inventory == []` so "consumed" means deleted, not just un-listed (`w.items == {}` alone would pass for a port that left it in the pack) |
| the two "drains" tests | nothing wrong; the Pw ladder was re-derived | added the `SPELL_LEV_PW` citation and the note that C also spends `2 * energy` hunger (1321-1368) |
| `test_cast_fails_without_enough_energy` | "energy unchanged" was pinned as if it were port behaviour | docstring shows C's `*energy > u.uen` gate (1305-1319), `res = ECMD_OK` (no turn), and C's three message suffixes ("" / " yet" / " anymore") |

## Tests kept unchanged (values re-derived and confirmed)

`test_cast_spell_drains_energy` (15 - 10 = 5),
`test_cast_high_level_spell_drains_more` (35 - 30 = 5),
`test_cast_fails_when_energy_at_zero` (the cheapest 5 Pw still exceeds 0),
`test_port_beam_stops_at_the_first_monster` (8 - 1d6(5) = 3),
`test_port_book_charge_model_consumes_the_book` (port model).

## Notes for the next reader

* `SpellType` (core.types) has 10 rows; C has 39 spellbooks.  The port's
  rows map to `SPE_MAGIC_MISSILE`, `SPE_FIREBALL`, `SPE_CONE_OF_COLD`,
  `SPE_SLEEP`, `SPE_FINGER_OF_DEATH`, `SPE_POLYMORPH`, `SPE_CANCELLATION`,
  `SPE_TELEPORT_AWAY`, `SPE_HEALING` -- and **`LIGHTNING` has no C spell
  at all** (lightning is only a wand, `WAN_LIGHTNING`; the
  `ZapEffect.LIGHTNING` comment in core/types.py already says "the 3.x
  lightning spell").  Nothing in this suite uses it.
* The port's success chance is one hundred-sided draw against a number
  the test comments spell out as `86 - 4 * spell level` (82 / 78 / 74 /
  62 / 58 for level 1 / 2 / 3 / 6 / 7).  C's `percent_success`
  (2170-2283) is `11 * ACURR(spelstat) / 2` + role bonuses - armour
  penalties, then `difficulty = (spellev - 1) * 4 - (6 * skill +
  u.ulevel / 3 + 1)` giving `-isqrt(900 * difficulty + 2000)` or
  `+min(15 * -difficulty / spellev, 20)`, clamped 0..120, halved
  (`spelspec`) or quartered for a heavy shield, then
  `chance * (20 - splcaster) / 15 - splcaster`.  A port that ever grows
  into that formula must re-derive all five presets.
* `spelleffects_check` also prints the spell-knowledge warnings
  ("Your knowledge of this spell is growing faint.", 1261-1269) *before*
  the energy gate, and `age_spells` (667-682) drains `spellknow` once per
  turn -- the port models neither, which is why "exactly one event" holds
  in the two refusal tests.
* A good next-family reminder: **`ubuzz`'s `nd` is `u.ulevel / 2 + 1`,
  not the spell level** -- at level 1 every RAY spell is a single die.
