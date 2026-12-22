**Wave 218 (`mcast_insects` -- the first deferred mcastu arm): LANDED
AND VERIFIED.**  `core/mcastu.py` `_mcast_insects(world, mon, rng)`
(mcastu.c 644-726: the `mkclass(S_ANT)` / snakes fallback, the
`enexto`+`mkclass`+`makemon(MM_ANGRY|MM_NOMSG)` loop with `i <= quan`
and the floor at 3, `set_malign`, and C's message ladder), plus the
two helpers it needed: `_unaware` (C's Unaware stand-in) and
`_you_hear` (pline.c 436-452 -- the FIRST `You_hear` port: the deaf
silence, the dream prefix).  `core/hacklib_inflection.py` gained
`upstart` (hacklib.c 114-119) and `vtense` (objnam.c 2592-2682),
re-exported through `core.hacklib`.  **Latent bug fixed:** `_highc`
used `~0x40`; C's mask is OCTAL `~040` == 0x20 ('a' -> ')' instead of
'A': `makeplural("He")` was "4hey").  Ledger unchanged (1811 / 430:
one `monster-spawn` row closed, one `hallucination` row opened).


