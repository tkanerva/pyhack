# Wave 254 lesson block (archived at Wave 255)

**Wave 254 (the swallowed-hero interactions, part 4) lessons**

- **C's u_teleport_mon engulfing_u arm (2278) is GATED on
  `noteleport_level(mtmp)`**: on an ORDINARY level the swallowed
  engulfer teleports away WITH the hero still inside (the plain rloc
  tail; no line, no unstuck) -- the expulsion arm only fires on a
  noteleport level (or the stasis field).  A pin that forgets
  `w.map.flags.noteleport = True` exercises the PLAIN tail, not the
  arm.  The rloc tail carries C's RLOC_MSG appear line regardless of
  `give_feedback` (only the "no longer inside" line is feedback-gated).
- **The swallowed-state fixture needs the FULL state**: hero.pos ON
  the engulfer's square (the gulpmu shape) + `world.mswallower` (the
  Wave-250 writer) -- a half-built state (fields only) reads fine for
  `_engulfing_u` but leaves the `mswallower` bookkeeping untested.
- **`rloc` returns a LIST (empty on failure), not a bool** -- C's
  `if (!rloc(...))` reads as `if not rloc(...)`; never invent a
  `moved = ...` intermediate that changes the return shape.