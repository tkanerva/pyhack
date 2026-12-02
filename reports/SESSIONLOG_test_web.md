# SESSIONLOG test_web.py

Ground truth: `../NetHack` only.  In this review snapshot `tests/` is the
whole project (`core/` holds only `types.py`, and there is no `ui/` at all),
so nothing about the port's own behaviour can be re-derived here -- only the
claims the file makes *about C* can be settled, and a port-only statement had
to be either left alone or relabelled a PORT MODEL.

`test_web.py` is the **tiled window port** (`ui/web/`), not the turn engine.
It has two halves and they needed different treatment:

* the **atlas half** is arithmetic over NetHack's own art files and headers,
  so every number in it is checkable (`grep '^# tile N '`);
* the **server half** (frame JSON, key map, HTTP) has no C counterpart at
  all; its only C content is `getobj` / `getdir` and the command table.

Both halves were checked; the numbers in the atlas half were all correct,
the C *citations* around them were not all correct.

## Verified C ground truth

Art blocks (one `# tile N (name)` line each, so the last index + 1 is the
count):

| file | count | last tile | checked indices |
| --- | --- | --- | --- |
| `win/share/monsters.txt` | **789** | `# tile 788 (invisible monster, nogender)` :15113 | 52 `hell hound,male` :1037, 54 `Cerberus,male` :1075, 56 `gas spore,male` :1113, 66 `beholder,male` :1303, 144 `goblin,male` :2805, 256 `bat,male` :4940, 532 `human,male` :10227 |
| `win/share/objects.txt` | **483** | `# tile 482 (splash of venom / splash of acid venom)` :9211 | 0 `strange object` :33, 1 `strange / generic strange` :53, 2 `weapon / generic weapon` :73, 17 `venom / generic venom` :373 |
| `win/share/other.txt` | **243** | `# tile 242 (sokoban walls trwall)` :4632 | 0 stone :33, 1 main walls vertical :52, 19 floor of a room :394, 22 corridor :451, 25 staircase up :508, 33 unaligned altar :660, 34 chaotic :679, **35 neutral altar** :698, 36 lawful :717, 37 other altar :736, 38 grave :755, 63 pit :1230, 77 trapped chest :1496, 197 unexplored :3777, 198 nothing :3796 |

789 + 483 + 243 = **1515**, and the packing order is `win/share/tile2bmp.c`
116-119: `/* monsters must be first because main uses it twice */` over
`{"monsters.txt", "objects.txt", "other.txt"}` -- so `OBJECT_BASE` 789 and
`OTHER_BASE` 789+483 = 1272 are forced.

Constants: `TILE_X`/`TILE_Y` = 16 (`win/share/tile.h` 28, 31) and
`TILES_PER_ROW` = 40 (`include/tile2x11.h` 24).  The atlas is blitted as
`src_x = (tile % TILES_PER_ROW) * tile_width`, `src_y = (tile /
TILES_PER_ROW) * tile_height` (**`win/X11/winmap.c` 1570-1571**).

`include/defsym.h` cmap symbols (numbers are explicit in `PCHAR`):
`S_stone` 0, `S_vwall` 1, `S_room` 19 (:112), `S_corr` 22 (:116),
`S_upstair` 25 (:120), `S_altar` 33 (:129), `S_grave` 34 (:131),
`S_pit` 59 (:167), `S_trapped_chest` 73 (:182); then the four beams 74-77
(:190-193) and cmap C 78-87 with `S_goodpos` 87 (:207) -> **MAXPCHARS is
88** (`include/sym.h` 29-34).  The art names are the *alternate*
descriptions of `PCHAR2` ("corridor" not "dark corridor", "staircase up"
not "up stairs"), which is why the art reads like the C table.

The one altar → five art tiles expansion is real and the middle one is
C's: `cmap_to_glyph` has `((cmap_idx) == S_altar) ? altar_to_glyph(AM_NEUTRAL)`
(**`include/display.h` 625**), and art tile 35 is `neutral altar`.

Object classes: `enum objclass_classes { RANDOM_CLASS = 0, ...defsym.h...,
MAXOCLASSES }` (`include/objclass.h` 136-142) gives `WEAPON_CLASS` 2,
`VENOM_CLASS` 17, `MAXOCLASSES` 18 -- exactly the art's `objects.txt` 0..17,
so `CLASS_TILES[i] == OBJECT_BASE + i` for i in 0..17.

Monster rows: the table is `mons_init[]` in **`include/monsters.h`** (not
`src/monst.c`, which only `memcpy`s it).  Two art pairs have no row in this
build:

* `Cerberus` is at monsters.h 311-321 inside `#ifdef CHARON`, and `CHARON`
  is `#define`d **nowhere** in the tree -> not compiled in;
* `beholder` is at monsters.h 367-377 inside `#if 0 /* not yet
  implemented */`.

So the art's Cerberus pair is spare, row 26 (hell hound) is art 52/53 and
row 27 (**gas spore**, not Cerberus) is art 56/57 -- the test's numbers were
right and its "obsolete name" story was the only thing off.  Glyph side:
`mon_to_glyph(mon, rng)` = `what_mon(monsndx(mon->data), rng)` + the
`mon->female` offset (`include/display.h` 554-556); `glyph_to_mon` answers
`NUMMONS` for anything unclassified, "because of trailing fencepost entry"
(display.h 775-793); `obj_to_glyph` (display.h 963-968) is per-*otyp* with
statue / corpse / `obj_is_generic` special cases.

`map_all_unexplored` (`win/X11/winmap.c` 1172-1205) is where a fresh screen
becomes `GLYPH_NOTHING` in column 0 and `GLYPH_UNEXPLORED` everywhere else
-- the two glyphs the port's last-two-terrain-tiles test pins.

`getobj` (`src/invent.c`): `Sprintf(qbuf, "What do you want to %s?", word)`
:1919, `" [*]"` :1931-1932, `" [%s or ?*]"` :1934, quitchar ->
`pline1(Never_mind)` :1950-1953, `HANDS_SYM` -> `&hands_obj` **only when
`allownone`**, else `mime_action(word)` :1955-1958, `"You don't have that
object."` :2058-2062, `obj_ok() == GETOBJ_EXCLUDE` -> `silly_thing()` :2071-2073,
whose text is `"That is a silly thing to %s."` (`src/decl.c` 43).
`HANDS_SYM` is `'-'` (`include/hack.h` 577), and both of the "lone key"
commands pass the flag that makes `'-'` mean hands: `dowield`'s
`getobj("wield", wield_ok, GETOBJ_PROMPT | GETOBJ_ALLOWCNT)`
(`src/wield.c` 378, with the comment at 372-374 about wielding nothing) and
`ready_weapon`'s (:537, answering `&hands_obj` with "now have no ammunition
readied." :542-551).

`dozap` (`src/zap.c` 2652-2667): `getobj("zap", zap_ok, ...)`, then
`need_dir = objects[obj->otyp].oc_dir != NODIR`, then `getdir`.  `doclose`
(`src/lock.c`): `if (!getdir((char *) 0)) return ECMD_CANCEL;` :974, and a
square with no door answers `You("%s no door there.")` :1014-1015.
`getdir` (`src/cmd.c` 3966-4118) prompts `"In what direction?"` :3996 and
gives up with `pline("What a strange direction!")` :4117 / `return 0` :4119;
`'<'`/`'>'` are its up/down pair -- the branch that proves they are
recognised is the prefix handling at 4213-4217 ("You can't %s upward.").

Command table (`src/cmd.c`, `cmdlist[]`): `'Z'` cast :1695, `'c'` close
:1701, `'>'` down :1709, `'d'` drop :1714, `'e'` eat :1718, `'i'`
inventory :1746, `'p'` pay :1801, **`','` pickup :1805**, `'q'` quaff
:1815, `'Q'` quiver :1820, `'r'` read :1822, **`'g'` is `"rush"` (prefix)
:1845**, `'s'` search :1852, `'x'` swap :1890, `'T'` takeoff :1892, `'A'`
takeoffall :1894, `'t'` throw :1907, `'X'` twoweapon :1919, `'<'` up
:1923, `'.'` wait :1936, `'W'` wear :1938, `'w'` wield :1944, `'z'` zap
:2010; `'#'` is the extended-command prefix `doextcmd()` (:455, :1675).

Wearing says `You("are now wearing %s%s.")` (`src/do_wear.c` 96), so the
port's `"You are now wearing the leather cloak."` is C's line, not a
rendering.

## What was wrong (and was fixed)

1. **`len(tiles.CMAP_TILES) == 74  # core.glyph MAXPCHARS`** -- the number
   is the port's Cmap enum (`S_stone`..`S_trapped_chest`, cmap A + the altar
   symbol + cmap B); **C's `MAXPCHARS` is 88**, because the four beams
   (74-77) and cmap C (78-87, `S_digbeam`..`S_goodpos`) follow.  A port
   constant wearing C's name: the assertion stays, the comment now says
   whose 74 it is.
2. `map_all_unexplored, winmap.c 1176` -> **`win/X11/winmap.c` 1172-1205**
   (there is no `src/winmap.c`; the function starts at 1177).
3. `winmap.c 1570-1571` -> **`win/X11/winmap.c` 1570-1571** (lines right,
   path wrong); the docstring now also spells out the two formulas.
4. `cmd.c 4116` for the strange-direction refusal -> **4116-4119** (the
   message is at 4117, the `return 0` at 4119).
5. *"the rows whose art kept an obsolete name (Cerberus after the hell
   hound, the beholder after the shocking sphere)"* -- the mechanism is not
   an obsolete name: those two `MON` rows exist in `monsters.h` but are
   compiled out (`#ifdef CHARON` with CHARON undefined; `#if 0 /* not yet
   implemented */`).  Same conclusion, and now it explains why the pair is
   spare.  (The AUTHORS' names are *not* stale -- the art is fine.)
6. Three tests attributed a **port model** to C and were relabelled, with
   the C rule quoted in the docstring instead:
   * `monster_tiles(-1)` / `monster_tiles(NUMMONS)` -> the invisible tile
     (C: `glyph_to_mon` gives the `NUMMONS` fencepost row, which has no
     art either);
   * `mon_to_tile` with `mdata = None` (C has no such monster -- it needs
     `mon->data`);
   * `obj_to_tile` giving one tile per *class* (C's `obj_to_glyph` is
     per-otyp with statue/corpse/generic cases; the class tile is only the
     generic fallback).
7. *"C: doclose reads the orthogonal steps (getdir's k / h / l / j), so a
   door question offers no diagonal"* -- **false**: C's `getdir` takes all
   eight directions (and up/down) and `doclose` then answers "You see no
   door there."  The four-key question is the port's narrowing, now
   labelled.
8. The key-map parametrize was presented as if it were C's map.  `'g'` ->
   `PickupCommand` is **not** C (`,` is pickup, `'g'` is the rush prefix)
   and the arrow keys are the front-end's; the docstring now lists which
   rows really are C's letters and calls the rest the port's own choice.
9. `"#pray"` was listed among "mistyped" keys -- `'#'` is C's
   extended-command prefix, so it is an unimplemented command, not a typo.
   Noted in the docstring (assertion unchanged).
10. `test_the_question_keys_are_the_console_s_item_commands` said
    "even though 'c' is the cast key there"; C's cast key is `'Z'`
    (cmd.c 1695) and `'c'` is close (1701) -- reworded.
11. `test_zapping_something_that_is_not_a_wand_is_c_house_refusal` now
    names the helper it means (`silly_thing()`, invent.c 2071-2073 /
    decl.c 43) and `test_the_wear_key_asks_which_item` now cites where the
    question text is built (invent.c 1919 + 1931-1934).
12. `test_the_hands_entry_is_how_the_lone_w_unwields` / `test_a_throw_asks...`
    / `test_a_strange_direction...` had right-but-thin citations; they now
    carry the extra fact that makes them true (wield.c 378/537 +
    invent.c 1955-1958; cmd.c 4213-4217; cmd.c 4116-4119).
13. **One new assertion** (the rule was only half-pinned): the spare-pair
    *count*.  `INVISIBLE_TILE == 2*NUMMONS + 2*len(MON_EXTRA_PAIRS)` holds
    for any list length; the art itself says 789 = 2*394 + 1, so
    394 - 383 rows = exactly **11** spare pairs --
    `assert len(tile_data.MON_EXTRA_PAIRS) == 11`.

## Deliberately NOT changed

* **Every numeric tile assertion is right** and was left exactly as it was:
  16/40/1515, 789/483/243, `OBJECT_BASE` 789, `OTHER_BASE` 1272, the four
  `tile_rect` values (1272 -> (32, 31)), `CLASS_TILES[0/WEAPON/VENOM]` and
  `len == 18`, the cmap rows (0/1/19/22/25/35/38/63/77), the two nothing
  markers (197/198), the monster pairs (144/145, 256/257, 532/533, 52/53,
  56/57) and `INVISIBLE_TILE` 788.
* The whole **server half** (frame JSON shape, HTTP status codes, the page
  and its assets, the `--mklev` / `--port` / `--depth` flags, `Game` turn
  bookkeeping).  None of it has a C counterpart, and `ui/` is absent from
  the snapshot, so a port-state claim cannot be checked here either way.  A
  SCOPE paragraph at the top of the module now says exactly that, and says
  which of its pieces *are* C's (getobj / getdir / the command keys).
* `"g"` -> `PickupCommand`, `"Enter"` -> `WaitCommand`, the arrow keys,
  `"#pray"` -> unbound: port choices, assertions kept, only labelled.
* Message strings were **not** reworded anywhere: "What do you want to
  wear?", "You don't have that object.", "That is a silly thing to zap.",
  "Never mind.", "What a strange direction!", "You are now wearing the
  leather cloak." all match C verbatim.
* `hero["ac"] == 5` and the rest of the status/pack assertions are port
  state (the demo hero's chain mail); not asserted against C here.
* No test was run (static analysis only, and the port's `core/` + `ui/`
  are not in the snapshot).
