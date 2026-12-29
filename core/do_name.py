"""Monster naming and the naming commands: the port of src/do_name.c.

PLAN-EQUIPMENT phase 0 (the ledger truth): this module is the home for
src/do_name.c (57 functions, 1681 lines, per
nethack_index/symbols/do_name.json); the functions themselves land in
phase E (the name machine) and phase F (the naming commands and the
name generators).  Until then every unported function carries a
verified SKIP row below, so the to-do list is greppable instead of
remembered.  PLAN-ITEMS phase 0 set the precedent (core/write.py's
four write-command rows in a docstring-only home).

Already ported, so no row: ``obj_pmname`` lives in core.objnam
(do_name.c 1338-1377, the corpse / statue / figurine name).

Named divergences (no row -- Python has no counterpart):

- the name buffers (nextmbuf 19-27, new_mgivenname 30-47,
  free_mgivenname 50-57, new_oname 60-77, free_oname 80-87,
  safe_oname 94-100): strings are immutable and a personal name is a
  plain field on the monster / item; the fixed-buffer dance has no
  Python counterpart.

The 22 private ``_monnam`` / ``_mon_nam`` helpers in 13 modules are
replaced by the x_monnam family in phase E; the naming commands
(``NameCommand``) and the name generators land in phase F.

SKIP rows (span verified against nethack_index/symbols/do_name.json):

SKIP: do_name.c 104-128 -- needs name-command -- the getlin question for a personal name (phase F; the TEXT question is PLAN-ITEMS phase P)
SKIP: do_name.c 132-152 -- needs name-command -- sets Monster.mgivenname (phase F)
SKIP: do_name.c 157-195 -- needs name-command -- the already-named refusal ladder (phase F)
SKIP: do_name.c 198-282 -- needs name-command -- the #name monster arm (phase F)
SKIP: do_name.c 289-369 -- needs name-command -- the #name object arm (phase F)
SKIP: do_name.c 371-426 -- needs name-command -- the object naming half (phase F)
SKIP: do_name.c 428-463 -- needs name-command -- the callable-otyp gate (phase F)
SKIP: do_name.c 466-476 -- needs name-command -- the name-ok predicate (phase F)
SKIP: do_name.c 479-495 -- needs name-command -- the call-ok predicate (phase F)
SKIP: do_name.c 498-601 -- needs name-command -- the #name / #call entry (phase F)
SKIP: do_name.c 604-633 -- needs name-command -- the xname call half (phase F)
SKIP: do_name.c 635-676 -- needs name-command -- the call half (phase F)
SKIP: do_name.c 678-757 -- needs name-command -- the floor-object naming half (phase F)
SKIP: do_name.c 771-776 -- needs namegen -- the ghost-name generator (phase F)
SKIP: do_name.c 826-1032 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1034-1039 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1041-1046 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1053-1060 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1062-1069 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1073-1080 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1082-1089 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1091-1098 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1100-1107 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1109-1116 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1119-1123 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1127-1131 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1134-1147 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1150-1157 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1159-1167 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1169-1174 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1176-1183 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1187-1204 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1208-1234 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1238-1267 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1271-1303 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1306-1318 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1320-1326 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1330-1335 -- needs mon-nam -- the x_monnam family (phase E)
SKIP: do_name.c 1386-1403 -- needs namegen -- the bogus-monster generator (phase F)
SKIP: do_name.c 1406-1429 -- needs namegen -- the random monster-name generator (phase F)
SKIP: do_name.c 1432-1438 -- needs namegen -- the bogon pname predicate (phase F)
SKIP: do_name.c 1441-1457 -- needs namegen -- the rogue-name generator (phase F)
SKIP: do_name.c 1478-1484 -- needs namegen -- the hallucination colour table (phase F)
SKIP: do_name.c 1487-1495 -- needs namegen -- the random colour generator (phase F)
SKIP: do_name.c 1510-1528 -- needs namegen -- the hallucination liquid table (phase F)
SKIP: do_name.c 1543-1553 -- needs namegen -- the coyote-name generator (phase F)
SKIP: do_name.c 1555-1572 -- needs namegen -- the orc-name generator (phase F)
SKIP: do_name.c 1574-1604 -- needs namegen -- the orc christening half (phase F)
SKIP: do_name.c 1628-1641 -- needs namegen -- the novel-title generator (phase F)
SKIP: do_name.c 1644-1679 -- needs namegen -- the novel lookup (phase F)
"""
