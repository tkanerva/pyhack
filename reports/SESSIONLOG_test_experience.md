# Session log: `tests/test_experience.py` (verified)

Ground truth: `src/exper.c` (all 402 lines), `src/attrib.c`
`newhp`/`minuhpmax`, `src/u_init.c` 990-1000, `src/role.c` (the role
and race tables + `Goodbye`), `src/worn.c` `find_mac`, `src/mon.c`
`xkilled`, `src/zap.c` ZT_DEATH, and
`include/{monattk,mondata,monsters,you,global}.h`.

Every number in the file was re-derived and holds, except the port's
Pw ladder.  The reusable facts:

- `newuexp(lev)`: `< 1` -> 0, `< 10` -> `10 * 2^lev`, `< 20` ->
  `10000 * 2^(lev-10)`, else `10000000 * (lev - 19)`.
- `experience(mtmp, nk)`: `1 + m_lev^2`; then `find_mac` `< 3` ->
  `(7 - i) * (i < 0 ? 2 : 1)` (a NEGATIVE ac pays double); then
  `mmove > NORMAL_SPEED` (12) -> +3 and `> 3*NORMAL_SPEED/2` (18) ->
  +5; then per attack slot `aatyp > AT_BUTT` (4) -> WEAP 5 / MAGC 10 /
  else 3 (CLAW 1 / BITE 2 / KICK 3 get nothing); then per damage slot
  `AD_PHYS < adtyp < AD_BLND` (11) -> `2*m_lev`, DRLI/STON/SLIM -> 50,
  any other non-PHYS -> `m_lev`, `damd*damn > 23` -> `+m_lev` (every
  slot, whatever the type), and `AD_WRAP` + `S_EEL` + `!Amphibious` ->
  +1000; then `extra_nasty` (M2_NASTY only, mondata.h 120) ->
  `7*m_lev`; then `m_lev > 8` -> +50; then the PM_MAIL_DAEMON
  override `tmp = 1`.  The `nk` halving only applies to a
  `mrevived`/`mcloned` monster (pyhack has neither).
- The demo hero is a **human Wizard**: the init Pw 8 = 4 (Wizard
  `enadv.infix`) + 1 (human `enadv.infix`) + `rnd(3)` (Wizard
  `enadv.inrnd`), the ONE draw `new_world` makes.  Wizard
  `hpadv = {10,0,0,8,1,0}`, `enadv = {4,3,0,2,0,3}` (infix/inrnd/
  lofix/lornd/hifix/hirnd, you.h 23-28), `xlev = 12`; human
  `hpadv = {2,0,0,2,1,0}`, `enadv = {1,0,2,0,2,0}`.  `rn1(x,y)` is
  `rnd(x) + y - 1`; `ACURR(A_WIS)/2` = 6; `enermod` doubles for
  Cleric/Wizard, `*3/2` Healer/Knight, `*3/4` Barbarian/Valkyrie.
- `newhp` ulevel 0: role+race `hpadv.infix` + the `hpadv.inrnd` rolls
  and NO Con adjustment (attrib.c 1096); ulevel >= 1: lofix sums +
  `rnd(lornd)` + the Con row (<=3 -2, <=6 -1, <=14 0, <=16 +1, 17 +2,
  18 +3, else +4), floored at 1.  Both newhp and newpw record
  `uhpinc[ulevel]` / `ueninc[ulevel]` with the OLD level, and both have
  a MAXULEV throttle (`5 - uhpmax/300`, `4 - uenmax/200`, min 1).
- `pluslvl(incr)` order: (`!incr` only) `You_feel("more
  experienced.")` -> newhp -> newpw -> `if (u.ulevel < MAXULEV)`:
  cap uexp at `newuexp(ulevel+1) - 1` when `incr`, else SET it to
  `newuexp(ulevel)`; `++u.ulevel`;
  `"Welcome [back] to experience level %d."` ("back" iff
  `ulevelmax >= ulevel`); `ulevelmax`; `adjabil`; `ulevelpeak`.
- `losexp(drainer)`: `"#levelchange"` -> drainer = NULL (and the
  `resists_drli` early return is skipped); otherwise a drain-resistant
  hero returns untouched.  `"%s level %d."` is gated on
  `u.ulevel > 1 || drainer`; at level 1 WITH a drainer the hero dies
  (`done(DIED)`, killer = drainer), without one `u.uexp = 0` and the
  level is kept.  Then `uhpmax -= uhpinc[new]` floored at
  `minuhpmax(10) = max(ulevel, 10)` and never RAISED, `uhp` floored at
  1, `uenmax`/`uen` -= `ueninc[new]` floored at 0, and
  `uexp = newuexp(new) - 1` only when it was > 0.  `ulevelmax`/
  `ulevelpeak` are not lowered -- which is why a regained level says
  "Welcome back".
- `Goodbye()` is role-dependent (Knight "Fare thee well", Samurai
  "Sayonara", Tourist "Aloha", Valkyrie "Farvel", else "Goodbye");
  the demo hero gets "Goodbye".
- `more_experienced` is silent: `uexp += exper`, `urexp += 4*exper +
  rexp`.
- Only `xkilled()` pays XP, so a kill by another monster, a trap or
  poison leaves uexp at 0 while a wand-of-death kill credits the
  caster.  C's `ZT_DEATH` needs no damage roll at all (it sets
  `type = -1`, "so they don't get saving throws", and kills outright)
  -- the six d6 in that test's SeqRng are the port's beam model.
- The demo arc: goblin 6, hill orc 10, bat 6 (the bat's +5 is the
  SPEED bonus; its AT_BITE is not a "special" attack).  4 goblins ->
  24 -> level 2; the 6th kill (second orc, 44) -> level 3; the arc
  ends at 62 XP / level 3 (62 is far below newuexp(3) = 80).

`black` and `flake8` are clean on the file.

## Open question (the one thing left unsettled)

The port's per-level **Pw gain** numbers (7 at level 1, 6 at level 2, 60 at
MAXULEV) cannot be derived from C.  C's `newpw()` for the demo hero
(a human Wizard) is `enermod(rn1(enrnd, enfix))` = `2 * (rnd(8) + 1)`
below `xlev` 12 -- always EVEN, 6 with this file's draw -- and at
MAXULEV it throttles to `lim = max(4 - uenmax / 200, 1)` = 4.  The
file's own numbers are mutually inconsistent (level 1 draws once,
level 2 not at all), so they were left alone like the draw-free
`newhp` base 2 -- they pin the port -- and the module docstring now
says exactly that.  Resolve it if `core/energy.py` /
`core/experience.py` ever become readable.
