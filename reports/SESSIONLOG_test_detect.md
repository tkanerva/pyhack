# Session log: `tests/test_detect.py` (verified)

Verified against `src/detect.c` (`dosearch0`
2016-2093, `dosearch` 2097-2104, `find_trap` 1935-1962,
`cvt_sdoor_to_door` 1587-1604, `findit` 1792-1898), `src/objnam.c`
(`just_an` 2136-2171, `an` 2174-2184), `src/trap.c` (`trapname`
7102-7158), `include/defsym.h` (the `explanation` strings),
`src/mklev.c` (`dosdoor` 615-676, `maybe_sdoor` 1796-1800),
`src/sp_lev.c` (`dig_corridor` 2550-2664) and `src/lock.c`
(`doopen_indir` 780-923).  Every assertion holds; only three
docstrings were tightened (the `aflag` gate list, the push-open's C
home/roll, and the meaning of the `fund` cap).
