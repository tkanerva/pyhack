# HANDOFF archive -- Wave 260 (the opoisoned state + the hero poison cluster)

Archived by Wave 261's compaction (the current + previous wave rule).
Wave 260 is DONE -- read CHANGES.md for the per-wave detail.

**Wave 260 (the opoisoned state + the hero poison cluster -- uhitm.c
1048-1066 / 1509-1538 / 1897-1921) LANDED AND VERIFIED.**

- **`Item.opoisoned`** (core/types.py) + `weapon.permapoisoned()` (the
  Grimtooth artifact read, dead -- always False) + `is_poisonable`
  re-grounded.
- **uhitm.py**: the C 1048-1063 thrown poison + racial bonus gates (the
  samurai YA/YUMI +1, the elf elven-arrow/bow +1, the
  `obj.opoisoned && is_poisonable` -> ispoisoned gate) + the C
  1064-1066 permapoisoned gate; `_hmon_hitmon_poison` LIVE (C
  1509-1538: the consume lottery `nopoison = max(10 - owt//10, 2)`,
  the samurai / lawful-coward alignment arms, the consume roll clearing
  `opoisoned` + the deferred "no longer poisoned" line,
  `resists_poison` -> needpoismsg, else the `rn2(10)` -> 1d6 / poiskilled
  fork); the C 1887-1921 message tails (saved_oname reformat, the
  needpoismsg / poiskilled lines, the poison-kill top-up `amount =
  mon.hp`, the vtense tail, `destroyed = poiskilled or not mon.alive`);
  `_align_type` (the `World.hero_align` reader).
- **makemon.py**: `initthrow`'s orcish arrow carries the poison (C
  makemon.c 155-156).  **u_init.py**: the kit clear LIVE (C u_init.c
  1224-1225); the `opoisoned` row CLOSED.
- **mkobj.py**: the C 886-887 genesis roll was DEFERRED to the throwing
  wave (Wave 261 landed it).

**The C fact that shapes the pins**: C's poison gate lives INSIDE the
`hmd->thrown == HMON_THROWN && (is_ammo || is_missile)` arm -- a MELEE
weapon hit never sets ispoisoned (a hero swinging a poisoned dagger in
melee does NOT poison in NetHack).  The pins drive the real
`_hmon_hitmon` generator through `run_effects` with
`thrown=HMON_THROWN`.

**A REAL BUG the wave fixed**: the first draft of `_hmon_hitmon_poison`
had the `rn2(10)` fork INVERTED (`elif not _rn2(...)` -- poiskilled
9-in-10); C is `else if (rn2(10)) dmg += rnd(6); else poiskilled` (the
9-in-10 bonus, the rare 1-in-10 deadly).  The pins caught it.

Ledger **1660 rows / 414 tokens** (FIVE rows closed: the four
`hero-weapon` rows 1048-1063 / 1064-1066 / 1509-1538 / 1899-1910 and
the one `opoisoned` row u_init.c 1224-1225).  15 new pins
(`tests/test_poison260_pins.py`); TEN mutation gates -- NINE caught,
ONE masked (the thrown-gate conjunct removal is SEMANTICALLY
EQUIVALENT -- `_hmon_hitmon_weapon` only routes ammo / missile to the
melee path when `thrown == HMON_THROWN`, so removing the conjunct
changes nothing -- recorded as a fact).  Suite **5110 passed, 64
skipped**; mypy / flake8 / black clean.