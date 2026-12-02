# Session log: `tests/test_calendar.py` (verified)

Verified against `src/calendar.c` (`getyear`,
`yyyymmdd`, `hhmmss`, `yyyymmddhhmmss`, `time_from_yyyymmddhhmmss`,
`phase_of_the_moon`, `friday_13th`, `night`, `midnight`).

Four phase-of-the-moon values were wrong (only the 2026-01-01 -> 3 case held); they are
now re-derived from the C formula in `calendar.c`: `goldn = (tm_year % 19) + 1`,
`epact = (11*goldn + 18) % 30`, correction `if ((epact == 25 && goldn > 11)
|| epact == 24) epact++;`, `phase = (((diy + epact) * 6 + 11) % 177) / 22 & 7`
(diy = tm_yday).  2000-01-10 -> 1 (goldn 6, epact 24->25, diy 9),
2011-01-17 -> 3 (goldn 17, epact 25->26, diy 16), 2026-10-28 -> 4
(goldn 13, epact 11, diy 300).  The malformed-time test was narrowed to
length-mismatch cases only; months/dates that pass the length check are
NOT pinned (mktime normalizes/validates them, which is exactly the
C-vs-Python difference the guidance says to skip).  All other assertions
(getyear/yyyymmdd/hhmmss/yyyymmddhhmmss/roundtrip/night boundaries/
midnight/friday_13th guards/default smoke tests) check out.
