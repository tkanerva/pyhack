"""Writing: the ``W`` / #write command (port of src/write.c).

PLAN-ITEMS phase 0 claims this home; the port itself lands with
PLAN-ITEMS phase G (`dowrite`, write.c 73-385).  No code yet --
the module exists so the ledger's `write-command` rows have a
verified site (the ledger's own rule: one row per deferred branch,
anchored at its home).

C provenance (verified against nethack_index/symbols/write.json):

  src/write.c  cost() 13-57, write_ok() 60-70, dowrite() 73-385,
               new_book_description() 394-418

  SKIP: write.c 13-57 -- needs write-command -- cost (the scroll / spellbook base price; no write command)
  SKIP: write.c 60-70 -- needs write-command -- write_ok (the getobj callback; no write command)
  SKIP: write.c 73-385 -- needs write-command -- dowrite (the whole command: the gates, the getlin prompt, the name match loop, the success roll, the mksobj + marker-spe tail; no write command)
  SKIP: write.c 394-418 -- needs write-command -- new_book_description (the new spellbook's description; no write command)
"""
