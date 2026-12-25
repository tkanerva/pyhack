# feedback from review

**Wave 265 status: ALL NINE findings are FIXED and pinned in
`tests/test_swallow265_pins.py` (20 pins) -- this review is CLOSED.**

## Review: `465cfe6` + `30db06a` — Wave 250, the swallow system

`465cfe6` is just the HANDOFF work order (no code). All substance is in `30db06a`. I checked the port against `../NetHack/src/{mhitu,uhitm,mon,mhitm}.c
` directly, and re-ran the targeted tests/mypy/flake8 (106 passed, clean).

**Verdict: good wave, shippable — but the monster-facing half is under-pinned, and there are two real fidelity bugs plus a few smaller ones.**



### Findings (in severity order)

**1. `gulpmu` double-applies its damage.** `core/mhitu.py:1199` does `events += mdamageu(...)`, then `yield events`. `mdamageu` calls `apply_damage`, which *mutates* `hero.hp` immediately and returns a `DamageEvent`; `process_events` then re-applies that `DamageEvent`. So the hero takes `2 × tmp` (death only once, since the second call no-ops on `alive`). `gulpum` avoided exactly this with the `_ad_curs` idiom — `gulpmu` should use the same fresh-`DamageEvent` pattern, or have `mdamageu` return a bare intent. No pin covers `gulpmu` at all (see below), which is how this slipped through.

**2. `touch_petrifies` subject inverted in both `gulpmu` arms.** mhitu.c 1357 / 1567 read `touch_petrifies(gy.youmonst.data)` (the *hero's* form petrifies) and `!resists_ston(mtmp)` (the swallower resists). The port tests both on the swallower: `touch_petrifies(pa) and not resists_ston(pa)` (mhitu.py:1022, :1211). As written, a cockatrice-form hero swallowed by a purple worm never petrifies it; only a petrifying *swallower* would.

**3. The `mattacku` AT_ENGL dispatch drops C's gate.** mhitu.c 844–871: at melee, `gulpmu` runs only when `u.uswallow || (!mtmp->mspec_used && tmp > rnd(20+i))`, else `missmu`, plus the `foundyou`-false air-gulp / lunge / wind arms. The port (mhitu.py:743–751) calls `gulpmu` unconditionally at melee, and its comment claims a "roll beats `rnd(20+i)` with a free cooldown" that the code never performs. The `getmattk` `mspec_used` cooldown substitution (mhitu.c 388–413) is also still deferred, so the cooldown `unstuck` sets never actually gates re-engulf. Acceptable given the `attack-substitution` SKIP row, but the comment should not claim what it doesn't do.

**4. Hero dispatch is grafted into `_hitum`, not `hmonas`.** C's `case AT_ENGL` (uhitm.c 5769) lives in `hmonas` (5424–5860) — the polymorphed-hero loop over *all* `NATTK` attacks. The port's `_hitum` is the single-attack human pipeline (`hmonas` is only a `pmidx` predicate stub in the port). Consequences: the intercept returns after the *first* AT_ENGL, so a form with both an engulf and e.g. a sting (soldier ant) only ever engulfs; also a wasted `double_punch()` draw happens before the intercept for unarmed poly'd heroes, which C's `hmonas` path never makes. This is a reasonable house simplification, but the commit/HANDOFF phrasing "`_hitum` AT_ENGL dispatch (5769–5794)" is slightly misleading — worth one line of doc noting the `hmonas`→`_hitum` graft.

**5. `gulpum` fog-cloud check is on the wrong subject.** uhitm.c 5108 tests the *hero's* form (`gy.youmonst.data == PM_FOG_CLOUD`); the port tests `pd.pmidx` (the *target*). Similarly, `gulpmu`'s fog-cloud arm (mhitu.py:1091) drops C's `tmp = 0` when the hero is `Breathless`/`Amphibious` and not `flaming`, so a fog-cloud swallower always deals full damage.

**6. Rider digest never kills the hero.** C 5037–5044: `fatal_gulp && !is_rider` goes to the petrify arm; a rider goes to the `else`/`start_engulf` switch, where the AD_DGST rider arm does `done(DIED)` on the hero. The port's comment claims "fatal_gulp catches every rider BEFORE the head's else branch", but `fatal and not is_rider` is *false* for a rider, so control falls into the AD_DGST forced-kill arm and the rider dies instead. The hero should die.


**7. Small arm divergences:**
- `gulpmu` AD_DREN: port `_rn2(rng,4) == 0` (25%) vs C `rn2(4)` truthy (75%). `gulpum`'s `!rn2(4)` version is correct.
- `expels`: `attacktype_fordmg(pa, AT_ENGL, AD_BLND)` should be `AD_ANY` — with `AD_BLND` the sparks/frost `blast` can never fire for a non-BLND engulfer (always "with a squelch").
- `gulpmu` AD_BLND: `Prop.BLINDED` (worn blindfold/towel) is used as the `can_blnd` stand-in, conflating blind *resistance* with current blindness; the `if not is_blind(hero)` after appending the `StatusEvent` reads pre-application state, so "Your vision clears." prints whenever the hero wasn't already blind. No `haseyes` check, no `HBlinded += 1` else-branch.
- `gulpum` zombie/mummy tail: missing C's `!Sick_resistance` check and the "You feel sick." line.
- `gulpum` AD_DGST: port prints "You totally digest" unconditionally; C prints it only in the `tmp == 0` branch (else just "You digest"). Also the lifesave branch leaves `world.mswallower` set (dead branch in practice).
- `gulpmu` dismount verb ladder misses C's `unsolid → "flows"` and `amorphous → "oozes"`.

**8. `gulp_blnd_check` is defined but never called.** No `apply.c`/`do_wear.c` call sites ported, and its `uswallow` gate is missing (C requires `u.uswallow` before re-running `gulpmu`). Also it returns `result == M_ATTK_HIT` where C returns `TRUE` whenever the gate passes.

**9. Coverage gap.** `tests/test_swallow_pins.py` has 11 pins, all hero-facing. Its docstring claims the monster-facing half "is pinned in `tests/test_mhitu.py`'s AT_ENGL tests and `tests/test_mhitm.py`'s engulf gates" — neither file tests `gulpmu`/`expels`/`set_ustuck`/`unstuck` (the `test_mhitm` AT_ENGL tests are `_gulpmm`, monster-vs-monster). The work order asked for the swallow-you sequence, timer draw, per-turn countdown, expels tail, and the `touch_petrifies` arm — none landed. That's how findings 1 and 2 survived. The two mutation gates claimed (dispatch, head gate) are hero-side only; a `gulpmu`/`expels` mutation gate would have caught both.



