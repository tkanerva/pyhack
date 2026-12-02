# Session log: `tests/test_uhitm.py` (verified)

Ground truth read: `src/uhitm.c` -- `find_roll_to_hit` 364-427,
`check_caitiff` 330-347, `mon_maybe_unparalyze` 350-359, `do_attack`
447-583 (the `Upolyd ? hmonas : hitum` fork 565-568), `known_hitum`
586-646, `double_punch` 735-754, `hitum` 757-815 (roll + STRICT test
780-781), `hmon` 818-834, `hmon_hitmon_barehands` 837-882,
`hmon_hitmon_weapon_ranged` 884-917, `backstabbable` 920-931,
`hmon_hitmon_weapon_melee` 933-1067, `hmon_hitmon_weapon` 1069-1092,
`hmon_hitmon` 1753-1935 (`mon->mhp -= hmd.dmg` 1845,
`hmon_hitmon_stagger` call 1827-1828, `wakeup(mon, TRUE)` 1926),
`hmon_hitmon_dmg_recalc` 1435-1507, `hmon_hitmon_stagger` 1569-1585,
`hmon_hitmon_msg_hit` 1636-1660, `missum` 5197-5214, `hmonas`
5423-5860 (return 5859); `src/weapon.c` `hitval` 148-187, `dmgval`
215-356, `abon` 949-989, `dbon` 991-1010, `weapon_hit_bonus`
1544-1630, `weapon_dam_bonus` 1643-1712; `src/worn.c` `find_mac`
716-736; `src/zap.c` `exclam` 3560-3567; `src/mhitu.c` `mattacku`
708-724 / 806 / 912; `include/hack.h` 1555 (`AC_VALUE`);
`include/monflag.h` 214-215 (`enum mgender`); `include/monsters.h`
goblin 727-733, bat 1269-1275, ogre 2052-2059, dwarf lord 502-510
(the NAMS order); `include/objects.h` 114-119 (the WEAPON macro) and
244-246 (short sword).

**No assertion was changed.**  Eleven docstrings/comments were
rewritten: the file presented the port's to-hit threshold and the
port's `backstabbable`/`hmonas` predicates as C rules, and one comment
described a fixture that does not exist ("`make_hero()` has no
`mdata`" -- conftest sets `mdata=MONS[PM_HUMAN]`).

## The repo-wide open item, settled

C's hero-vs-monster to-hit is `find_roll_to_hit` (uhitm.c 364-427):

```
tmp = 1 + abon() + find_mac(mon) + u.uhitinc
      + sgn(Luck)*((abs(Luck)+2)/3) + maybe_polyd(mlevel, u.ulevel)
      [+ hitval(weapon) + weapon_hit_bonus(weapon)]      (418-424)
mhit = (tmp > rnd(20) || u.uswallow)                      (780-781)
```

So the test is **strict** and the last *hitting* roll is `tmp - 1`.
For this file's hero (level 1, STR 12, DEX 12):

| case | abon | find_mac | u_level | weapon bonus | C `tmp` | C last hit |
|---|---|---|---|---|---|---|
| bare hand vs goblin (AC 10) | 1 | 10 | 1 | +0 (bh skill 0) | **13** | **12** |
| P_SKILLED short sword vs goblin | 1 | 10 | 1 | +2 + hitval 0 | **15** | **14** |
| bare hand vs ogre (AC 5) | 1 | 5 | 1 | +0 | **8** | **7** |

(abon: STR 12 -> sbon 0, `u.ulevel < 3` kludge +1, DEX 12 -> unchanged,
weapon.c 962-988.  The leading `1 + u_level` is part of the formula.)

The port models the roll as `dieroll <= 20 - AC + abon + weapon_hit_bonus`
(its `known_hitum`), i.e. **10** bare-handed and **13** armed, one point
below C's armed last roll and two below C's bare-handed one.  The tests
keep the port's numbers (nothing about the port can be inspected or run
here) and every comment now says which side of the line it is on.  The
`HANDOFF`'s "open item" is therefore closed as a *documented delta*, not
as a fix; `test_rings.py`'s `test_str_ring_feeds_to_hit` already carries
the same wording (it was done in the `test_rings` session).

Damage deltas of the same kind, also now labelled:

* melee weapon: C's `dmgval` = 1d6 vs a MZ_SMALL target (short sword
  sdam 6 / ldam 8, objects.h 244-246; `bigmonst` picks sdam), then
  `hmon_hitmon_dmg_recalc` adds `dbon()` (0 at STR 12) **and
  `weapon_dam_bonus` +1 at P_SKILLED** (weapon.c 1669-1671 added at
  1484-1503).  The port's `DamageEvent.amount` is the bare d6, so a C
  d6 of 4 lands 5 HP of damage and the port's lands 4.
* bare hand: `rnd(!martial_bonus() ? 2 : 4)` (847) + dbon 0 +
  bare-hand `weapon_dam_bonus` 0 (unskilled), so the port's 1d2 charges
  nothing extra.  C additionally rolls `hmon_hitmon_stagger`'s
  `rnd(100)` for every unarmed hit whose damage exceeds 1 (1827-1828,
  gated by `!bigmonst && !thick_skinned`); the port has no stagger, so
  two presets are the whole draw list.
* a **surviving** hit costs C one more draw: `known_hitum`'s
  `if (!rn2(25) && mon->mhp < mon->mhpmax / 2 ...)` -> `monflee`
  (625-633).  `rn2(25)` is the first operand, so it is drawn before the
  HP test, on every hit that leaves the monster alive.  The port's
  `SeqRng(5, 2)` / `SeqRng(5, 4)` preset lists show it is not modelled.

## Corrections made (docstrings/comments only)

* module docstring: added the ground-truth map, and split the two port
  models out explicitly -- the `20 - AC + bonuses` threshold with the
  `tmp`/`rnd(20) <` table above, and the message rendering (C gives
  `"You hit the goblin."` / `"You miss the goblin."`: article from
  `mon_nam`, and `exclam()` is only punctuation -- `"."` at damage <= 4,
  `"!"` above, `"?"` negative, zap.c 3560-3567 -- never a number).  The
  port's `"⚔️ You hit goblin for 2 damage."` / `"🛡️ You miss."` is
  pinned in `test_demo.py:82` and `test_rings.py:608`, so it is
  documented, not changed.
* `_typed`: explained `pmnames[2]`.  It is **NEUTRAL**, not "the female
  name": `enum mgender { MALE, FEMALE, NEUTRAL }` (monflag.h 214-215),
  and `NAMS(male, female, neutral)` (e.g. dwarf lord 502: "dwarf lord",
  "dwarf lady", "dwarf leader").  Also: `ac` is C's DESCENDING
  `mons[].ac`, and `m_lev` stays at the dataclass default 0 (right for
  the goblin's `LVL(0, ...)`, wrong for the ogre's 5).
* `test_known_hitum_is_twenty_minus_monster_ac`: named as a PORT MODEL
  and given C's counterpart (`find_roll_to_hit`, tmp 13 / 8 for these
  two targets, last hitting roll 12 / 7).
* `test_backstabbable`: this was the worst misattribution.  C's
  `backstabbable` (919-931) is
  `!amorphous && !is_whirly && !noncorporeal && mlet != S_BLOB &&
  mlet != S_EYE && mlet != S_FUNGUS && canseemon(mon) && (mflee ||
  helpless(mon))` -- **no size, no flying**, a visibility gate and a
  fleeing/helpless gate.  The old comments ("small, grounded, orc" /
  "flies" / "large") describe the port's species test, so they are
  labelled as such, and the real rule (plus its single caller, the
  rogue's `dmg += rnd(u.ulevel)` at 960-965) is spelled out.  The
  fixture note is new too: `_typed` sets `mdata` but leaves
  `Monster.is_flying` False, so the bat's M1_FLY can only come from the
  species row (1274).
* `test_hmonas`: the old comment claimed `make_hero()` "has no mdata";
  conftest's `make_hero` sets `mdata=MONS[PM_HUMAN]`.  The second
  assertion only holds because human != goblin.  Also stated that C's
  `hmonas` takes ONE argument, is `do_attack`'s `Upolyd` half
  (565-568), runs the hero's own attack loop and returns
  `!DEADMONSTER(mon)` "to match hitum()" (5858-5859); no C code
  compares the hero's species with the target's, so the two-argument
  predicate is the port's shape.
* `test_uhitm_hit_produces_damage`, `test_uhitm_miss`,
  `test_uhitm_weapon_hit_rolls_the_weapon_path`,
  `test_uhitm_weapon_threshold_includes_the_bonus`,
  `test_uhitm_weapon_miss`: presets kept, each `PORT MODEL` comment now
  gives C's tmp/last-roll and the damage-build-up behind the number, and
  the "roll 14 still misses" comment says out loud that C hits on 14.
* `test_uhitm_ignores_flat_and_dead_targets`: "flat" (no PerMonst) is a
  pyhack concept; `Monster.alive` is book-keeping for C's
  `DEADMONSTER(mon)` (`mhp < 1`), which C tests at the call sites
  (577, 5848) and never inside `hmon`.
* `test_process_events_applies_uhitm_damage`: C subtracts HP inside the
  producer (`mon->mhp -= hmd.dmg`, 1845) and then runs the death
  handling / `wakeup`; the intent + `process_events` split is pyhack's.
* `test_step_hero_bumps_typed_monster_uses_uhitm`: the counter-attack is
  mhitu's formula (`AC_VALUE(u.uac) + 10 + m_lev > rnd(20 + i)`), a roll
  of 20 can never hit, and C runs that attack in the monster's own turn
  out of a movement budget (mon.c 1256-1259) -- "same hero turn" is the
  port's model.
* `test_step_hero_bumps_flat_monster_keeps_simple_path`: the flat-stat
  path is pyhack-only, and the capitalised "Goblin" is the fixture's
  `Monster.name`; C's `mon_nam()` gives "the goblin".
* `_hero_with_sword`: the +3 breakdown is C-correct (abon +1,
  weapon_hit_bonus +2, hitval 0) and is now cited; the docstring adds
  where the port's `20 - AC` differs from C's `1 + u_level`.

## Deliberately NOT changed

* Every assertion.  `core/` holds only `types.py` in this snapshot, so
  the port cannot be imported, and no port behaviour could be checked.
  The port's `20 - AC` threshold is one/two points off C, but it is
  what the port does; the fix belongs to the port, not to the test.
* The message strings, the `SeqRng` presets (all re-derived from
  `conftest.SeqRng`: `randint` returns the value as-is, `rn2(x)` is
  `value % x` -- every preset here is a `randint`/1-based die, so no
  0-based trap hides in this file), the `DamageEvent` field names, and
  the `is True`/`is False` identity checks.
* Not verified and not asserted: whether the port rolls one or two
  attacks (C's `double_punch`, 735-754, needs bare-handed skill >
  P_BASIC, so an unskilled bare hero swings once -- the presets assume
  exactly that), and whether it applies the 4%-flee `rn2(25)`.
