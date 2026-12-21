# HANDOFF status archive: Waves 198-199

Archived from HANDOFF.md §2 (the Wave-201 session: §2 keeps the
current wave and the previous one only).  Per-wave history is also
in CHANGES.md.

**Wave 199 (THE WERE-CREATURE SYSTEM -- `core/were.py`, the were.c
port): LANDED.**  `core/were.py` (NEW): the 8 were.c functions --
`counter_were` 47-66 / `were_beastie` 69-93 (pure tables),
`were_change` 8-45 (the moon gate: `rn2(night ? (full ? 3 : 30) :
(full ? 10 : 50))` in the human form, `rn2(30)` in the beast, the
canine-howl line + `wake_nearto` 4*4), `new_were` 95-138 (the form
swap, the wake, the quarter heal, the dead `onscary` flee arm),
`were_summon` 141-189 (`rnd(5)` tries, the three family rolls, a
`WereSummon(total, visible, generic)` NamedTuple for C's out-params),
`you_were` 191-210 / `you_unwere` 212-228 (the `confirm` parameter is
C's `paranoid_query` answer; `you_were_question` /
`you_unwere_question` carry the prompt text) and `set_ulycn` 231-237.
State: `You.ulycn` (both YOU_FIELDS tripwires) + the World fields
`night` / `moonphase` / `were_changes`; `main.py` + `ui/web/server.py`
sample `calendar.night()` / `phase_of_the_moon()` once per game.
Wiring: `core/step.py`'s monster loop runs `were_change` (C:
m_calcdistress mon.c 1198 -- DRAW-FREE for a non-were) and the hero
block runs the lycanthropy lottery (C: allmain.c 328-330);
`core/polymorph.tick_polymorph` routes a were-form expiry to
`you_unwere(FALSE)` (C: timeout.c 644-645).  `tests/test_were.py`:
35 pins; 3 mutations, 3 caught.  Ledger: 7 rows opened in core/were.py
(all standing tokens: deafness / sound / frozen / mon-worn-gear /
unwield-states / move-context / elbereth) -> rows 1716 -> 1723, tokens
427 (no new token, no retirement).  Suite: 4132 -> 4167 green + 64
skipped.

**Wave 198 (THE MONSTER SPELLCASTING PORT -- `core/mcastu.py` + the
mhitu AT_MAGC arm): LANDED.**  `core/mcastu.py` (NEW): the
`include/mcastu.h` tables (`MCastSpell` numbering, `MCAST_DATA`
level/flags, `MON_CLERIC_SPELLS` / `MON_WIZARD_SPELLS`),
`is_undirected_spell` 899-905, `spell_would_be_useless` 908-985,
`has_aggravatables` (wizard.c 474-491's live half),
`choose_monster_spell` 88-123, `cursetxt` 62-85, `castmu` 129-305,
`mcast_spell` 800-897 with the per-spell bodies (`m_cure_self`,
`mcast_psi_bolt`, `mcast_open_wounds`, `mcast_geyser`,
`mcast_fire_pillar`, `mcast_lightning`, `mcast_confuse_you`,
`mcast_stun_you`, `mcast_blind_you`, `mcast_destroy_armor`,
`mcast_death_touch`) and `buzzmu` 988-1012 (the ranged
`BZ_M_SPELL` beam through `zap.dobuzz`).  `core/mhitu.py`'s AT_MAGC
arm (C 926-931): `buzzmu` at range, `castmu` at melee -- the two
`mhitu.c 926-928` ledger rows are CLOSED and `zap.py`'s
`mcastu.c 1006 -- needs mcastu` row closed with them; 27 rows opened
in core/mcastu.py (two new tokens: `attrib`, `aggravate`; `mcastu`
retired to LANDED_SYSTEMS).  `tests/test_mcastu.py`: 35 new pins.
Suite: 4097 -> 4132 green + 64 skipped; 3 mutations, 3 caught.
PLAN-SKELETON.md group 8 now has its `core/mcastu.py` home: the
remaining group-8 gap is the deferred arms (see `core/mcastu.py`'s
ledger rows) -- `mcast_insects`, `mcast_weaken_you`,
`mcast_disappear`, `mcast_summon_mons`, `mcast_clone_wiz`, the
aggravate / rndcurse arms and the `flashburn` / `destroy_items`
tails.
