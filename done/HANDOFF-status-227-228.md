# HANDOFF status blocks: Waves 227-228

(Archived from HANDOFF.md §2 by Wave 229's compaction; the
CHANGES.md entries for the two waves stand.)

**Wave 228 (the `roles` sweep's tail -- the Cleric knowledge arms and
the role read sites): LANDED AND VERIFIED.**  The `roles` token RETIRED
to LANDED_SYSTEMS (its last 13 rows closed, 11 of them here plus the
two `roles+justpicked` re-tokenised).  `core.invent.count_buc` /
`tally_bucx` / `allow_category` carry C's Cleric bknown writes
(invent.c 3600-3601 / 3640-3641, pickup.c 538-539) -- the two tallies
take the `World` now (the role read is C's global `gu.urole`), and the
write lands BEFORE `count_buc`'s filterfunc test / after
`allow_category`'s coins' early answer, as in C; `mergable`'s
`Role_if(PM_CLERIC)` guard closed as a NO-OP (it is a disjunct of the
Blind||Hallucination term that the sighted branch the port models skips).
`core.shk.get_cost` gained the visible-gear x4/3 (DUNCE_CAP, else the
tourist under MAXULEV/2, else a shirt nothing covers) and the
ACURR(A_CHA) ladder -- the `charisma` token retires with it (the
attribute system's `acurr` is its reader).  `core.splev.fixup_special`
sets the quest cleric's graveyard flag through `role_if(world,
PM_CLERIC) && in_quest` (`_role_is_cleric`'s False stand-in is gone);
`core.dungeon._fixup_level_locations` rewrites the quest protos to the
hero role's filecode ("x-strt" -> "Wiz-strt"); `core.levels.tut1`'s
`u.role` is `ROLES[hero_role].name.m`.  Ledger: **1776 -> 1764 rows,
425 -> 422 tokens** (`roles`, `roles+justpicked`, `charisma` left
KNOWN_NEED_TOKENS; `roles` + `charisma` entered LANDED_SYSTEMS; the two
`roles+justpicked` rows re-tokenised to the standing `justpicked`).
Suite **4744 passed, 64 skipped** (8 new pins); mypy / flake8 / black
clean; thirteen mutation checks all caught.

**Wave 227 (the `mspeed` consumer + the `nomul` home -- the review's
Steps 1-3): LANDED AND VERIFIED.**  `core.monmove.mcalcmove` reads
`Monster.mspeed` now (mon.c 1138-1146: MSLOW's `(2*m+1)//3` /
`4 + m//3`, MFAST's `(4*m+2)//3`, the adjustment BEFORE the
`m_moving` rounding) -- the Wave-221 state has its consumer.
`core/hack.py` (NEW) is the `hack.c` home: `nomul_zero(world)` (hack.c
4161-4173), with C's `if (gm.multi < nval) return;` guard read through
the port's asleep / fainted / paralysed trio; wired at every `nomul(0)`
site (mthrowu x4, ball, zap x2, teleport; mcastu's two already did it).
The sweep debt: `minstapetrify` runs `mon_adjust_speed(mon, -3)` +
the Monnam stone line, `searches_for_item` the invisibility / speed
arms, `demon_talk` the `is_dprince && minvis` reveal, `_buzz_hero`'s
docstring is true again.  The pythonic pass: `mon_adjust_speed`,
`mcast_spell`, `spell_would_be_useless` and `castmu`'s adtyp switch
are `match` statements; the dead `obj` / `via_lightning` parameters
are gone; `worn._monnam` frames the speed lines ("The goblin is
slowing down." -- the review's message bug).  Ledger: **1793 -> 1776
rows, 427 -> 425 tokens** (`mspeed` + `minvis+mspeed` retired;
`movement-multipliers` keeps ONE row: hack.c 2984-2987's `nomul(-2)`
needs the `gm.multi` counter).  Suite **4736 passed, 64 skipped** (14
new pins + 2 re-grounded to C's guard); mypy / flake8 / black clean;
five mutation checks all caught.
