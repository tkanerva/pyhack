# Session log -- `tests/test_prompts.py`

Static verification against the C ground truth (`../NetHack`).  No port
sources were available (`core/` holds `types.py` only, `ui/` is absent), so
nothing was executed; every claim below comes from the C tree.

## Ground truth read

| Subject | C site |
| --- | --- |
| `getobj()` | `src/invent.c` 1752-2089 |
| `getobj_hands_txt()` | `src/invent.c` 1719-1736 |
| `silly_thing()` | `src/invent.c` 2093-2131 |
| `display_pickinv()` "Not carrying anything." | `src/invent.c` 3097ff (pinned in `test_invent.py:750`) |
| `getdir()` | `src/cmd.c` 3966-4127 |
| `sdir[]` / dirchar binding | `src/cmd.c` 3354-3357, 3471-3478 |
| `DIR_DOWN`/`DIR_UP` use of `dirchars` | `src/cmd.c` 3977-3978 |
| `quitchars[]` | `src/decl.c` 96 (`" \r\n\033"`) |
| per-command `getobj` calls | wield.c 378 / 537, do_wear.c 1850 / 2448, do.c 35, dothrow.c 371, potion.c 571, read.c 359, eat.c 3717, zap.c 2652 |
| `getobj` callbacks | wield_ok 336-348, ready_ok 298-332, equip_ok 3403-3447 (wear_ok 3465), throw_ok 316-348, zap_ok 2630-2637, drink_ok 502-521 |
| `doclose` | `src/lock.c` 956-975 |
| `dozap` | `src/zap.c` 2639-2697 |
| `throw_obj` | `src/dothrow.c` 86-102, 133-137 |
| `doquiver_core` | `src/wield.c` 508-551 |
| `docast` (`Z`, spell list, not getobj) | `src/spell.c` 818-829 |
| `doddrop` (`D`, ggetobj menu, not getobj) | `src/do.c` 936 |

## The rules that mattered

1. **`getobj` gives up *before* prompting when nothing is suggested.**
   `if (suggested == 0 && !forceprompt && !allownone) { You("don't have
   anything %sto %s.", inaccess ? "else " : "", word); return NULL; }`
   (invent.c 1912-1914).  So over a pack holding only a dagger, `W`
   (wear) answers **"You don't have anything to wear."** and never asks.
   The `" [*]"` / `" [%s or ?*]"` brackets (1930-1935) are only reached
   when `forceprompt` (the caller's `GETOBJ_PROMPT`: drop, throw, read,
   wield, quiver, tip, charge, invoke, name, adjust, dip, stash, write
   with, grease) or `allownone` (the hands entry, either SUGGEST or
   DOWNPLAY) kept the question open.
2. **The hands entry is a callback answer, not a command property.**
   `(*obj_ok)((struct obj *) 0)`: SUGGEST (wield_ok 338, ready_ok 301
   only while `uquiver`) puts `'-'` at the head of the letter buffer
   (1832-1837); DOWNPLAY (ready_ok when nothing is readied) puts it in
   `altlets` and still sets `allownone` (1838-1845, 1885-1892); EXCLUDE
   (wear_ok / throw_ok / zap_ok / drink_ok) makes `'-'` a `mime_action`
   no-op (1955-1958).
3. **The callback has the last word inside `getobj`**, after the retry
   loop: `if (obj_ok(otmp) == GETOBJ_EXCLUDE) { silly_thing(word, otmp);
   return NULL; }` (2071-2074).  Only the two retry lines re-ask: "You
   don't have that object." (2058-2062) and "You don't have that many!
   You have only %ld." (2063-2068).
4. **`getdir` prints no letter list.**  `yn_function((s && *s != '^') ?
   s : "In what direction?", NULL, ...)` (3996-3997); a key that is not
   a movement gives `pline("What a strange direction!")` and `return 0`
   (4103-4119), and a *quit* key gives the same `return 0` silently.
   `sdir[] = "hykulnjb><"` (3354): `'>'` is `DIR_DOWN`, `'<'` is
   `DIR_UP` -- i.e. **down first** in the array, unlike the port's
   "< up, > down" listing.
5. **What a failed direction costs is the caller's decision.**  doclose
   returns `ECMD_CANCEL` (lock.c 974-975), throw_obj cancels (dothrow.c
   98-102), but dozap prints `"%s glows and fades."` and still returns
   `ECMD_TIME` (zap.c 2667-2669, 2696).  `dozap` also only asks a
   direction when `objects[otyp].oc_dir != NODIR` (2658, 2667).
6. **`Z` and `D` are not `getobj` commands.**  `Z` = #cast ->
   `getspell()` (spell.c 820-829); `D` = #droptype -> `ggetobj()` /
   askchain (do.c 936).  `A` (#takeoffall) is ggetobj too.
7. **`doquiver_core` refuses on an empty pack before `getobj`**: "You
   have nothing to ready for firing." (wield.c 527-532); its hands answer
   prints "You now have no ammunition readied." / "You already have no
   ammunition readied!" for `ECMD_OK` (542-551).

## Changes made to the file

* `test_the_item_commands_each_ask_getobj` -- key list `"wWtTdqrezZQD"`
  -> `"wWtTdqrezQ"` (`Z`/`D` are getspell/ggetobj); docstring now lists
  every call site with its `word` ("drink", not "quaff"; "ready", not
  "quiver") and says why `Z`/`D` are excluded.
* `test_the_door_asks_getdir_alone` -- docstring: named what each of the
  other keys is, and added that `#` does prompt, but for an extended
  command name (neither getobj nor getdir).
* `test_nothing_suggested_falls_back_to_the_whole_pack` -- docstring
  rewritten: the fallback is the **port's**; C refuses at invent.c
  1912-1914, and it is the same port-wide rendering as
  `test_web.py:480` / `test_console.py:727-733`.  Assertions kept.
* `test_the_hands_entry_comes_first_for_wield_and_quiver` -- docstring
  now gives the exact per-callback NULL answers, `HANDS_SYM` = `'-'`
  (hack.h 577), `getobj_hands_txt`'s real labels ("your bare hands
  (wielded)", "empty quiver (nothing readied)"), and an inline comment
  that C *downplays* `'-'` for quiver while nothing is readied.
* `test_a_direction_prompt_is_the_vi_set_in_compass_order` -- docstring:
  `sdir[]`'s real order and `'>'`=down / `'<'`=up, that C's prompt has
  no letter list at all, that `<`/`>` are not throw-only, and that the
  compass ordering is the port's.
* `test_a_door_prompt_offers_the_four_orthogonal_steps` -- docstring:
  restricting doclose to four keys is a port narrowing; C's `getdir`
  takes any key and then looks at one square.
* `test_reply_ends_the_question_on_a_refusal_that_does_not_ask_again` --
  citation 4116 -> 4103-4119, added the quitchar exception and the
  `obj_ok` single check at 2071-2074.
* `test_reply_hands_back_the_second_question` -- added the `need_dir`
  (`oc_dir != NODIR`) gate and the fact that dozap's cancelled direction
  still costs a turn.
* `test_reply_cancels_on_esc` -- `quitchars[]` is `" \r\n\033"` (space
  and return quit too); `getdir` is silent on a quit key and the caller
  prints Never_mind / "glows and fades" / nothing.
* `test_reply_reads_the_direction_keys` -- `'>'` is DIR_DOWN, plus
  throw_obj's only forbidden answer (`u.dx == u.dy == u.dz == 0`,
  dothrow.c 133-137).
* `test_interview_returns_none_on_esc_and_on_a_giving_up_question` --
  docstring: `None` is ECMD_CANCEL only for the object question; C's
  dozap spends the turn on a failed direction.
* `test_interview_answers_the_hands_entry` -- the quiver case now uses
  `_world(_dagger())`: C refuses on an empty pack before `getobj`
  (wield.c 527-532), so the old empty world asked a question C never
  asks.  Docstring spells out both quiver lines and `ECMD_OK`.
* `test_an_item_question_over_an_empty_pack_is_not_asked` -- docstring:
  C's empty-pack answer depends on the command (wear refuses, drop/throw/
  read ask via `GETOBJ_PROMPT`, wield asks for `'-'`); "Not carrying
  anything." is `display_pickinv`'s line, not `getobj`'s.  Section header
  renamed to "the port's empty-pack rule (C's varies)".  Assertions kept
  as the port-wide convention.
* `test_each_command_suggests_only_its_own_class` -- docstring: only
  GETOBJ_SUGGEST letters go in the brackets, and the last assertion is a
  port convention (in C the `obj_ok` check inside `getobj` answers with
  `silly_thing`, so no command object is ever built).
* Module docstring: added the paragraph naming the two port decisions
  (no GETOBJ_* classification, one empty-pack answer).

No assertion was changed except the world used in
`test_interview_answers_the_hands_entry` (`_world()` -> `_world(_dagger())`),
which only makes the case reachable in C.

## Not fixed here (outside this file, flagged for a later pass)

* `tests/test_console.py:663-669` says "C: getobj on an empty pack says
  'Not carrying anything.'" -- C says "You don't have anything to
  wear."; "Not carrying anything." is `display_pickinv`'s line
  (`test_invent.py:750`).  Port-wide convention, so only the docstring is
  wrong.
* `HANDOFF.md` used to cite `getobj_hands_txt` as invent.c 1718-1750; the
  function body is 1719-1736.
