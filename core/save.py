"""The save game: the pickle serialiser, and the ledger truth for it.

PLAN-SAVE-RESTORE phase 0 (the ledger truth, comments only): this
module is the home for the save subsystem.  The record and the API
land in phase A -- ``SAVE_VERSION``, ``SaveGame``, ``save_game``,
``restore_game`` and ``SaveRefused`` -- and the occupation refusal
in phase B.  Until then there is no executable code here; this
docstring is the one place that says what the save subsystem is
and why the ledger rows that name it close the way they do.

What C's save is, and that it is not the target.  C's save is a
binary field-by-field serialiser: ``save.c`` (26 functions / 1227
lines) writes the state one field at a time through the
``sfbase.c`` / ``sfstruct.c`` machinery, ``restore.c`` (33 functions
/ 1688 lines) reads it back, and ``revision.c`` uplifts old saves
to the current format while ``dlb.c`` manages the library archive,
all gated by the ``EDITLEVEL`` version stamp.  That layer is
deliberately NOT the target of this port.  The pickle IS the
serialiser: the contract is "save, then restore, and the full
World comes back".  So there will be no ``sfbase`` / ``sfstruct``
/ ``revision`` / ``dlb`` port, no ``EDITLEVEL`` version uplift
and no ``relink_*`` functions -- Python keeps the object graph's
references itself, and ``SAVE_VERSION`` (phase A) is the version
tag that refuses a mismatched blob loudly instead.

The ``save_*`` / ``rest_*`` family closes by deletion, not by
porting.  Because the pickle replaces the whole serialiser, the
functions that walk the state field by field are never ported one
by one.  A ledger row naming that family closes when the save
machinery it names lands -- the pickle save -- not when its C
function is re-implemented.  The six standing ``save-format``
rows are exactly these, verified against their home modules, and
they close in the sweep wave (phase D), not here:

- ``core/artifact.py`` -- ``artifact.c`` 118-128 (``save_artifacts``)
  and ``artifact.c`` 132-146 (``restore_artifacts``): 2 rows.
- ``core/dungeon.py`` -- ``dungeon.c`` 148-263
  (``save_dungeon`` / ``restore_dungeon`` / ``ledger_to_dnum`` /
  ``ledger_to_dlev``): 1 row.
- ``core/timeout.py`` -- ``timeout.c`` 2667-2728
  (``save_timers`` / ``restore_timers``): 1 row.
- ``core/track.py`` -- ``track.c`` 74-105
  (``save_track`` / ``rest_track``): 1 row.
- ``core/worm.py`` -- ``worm.c`` 527-568
  (``save_worm`` / ``rest_worm``): 1 row.

``save-format`` is the standing token for those six rows; it
retires only when its LAST row closes, which is the sweep wave's
job -- not this one.  Until then every row stays where it is.

One documented, player-announced divergence.  C saves a game while
an occupation is running; the port refuses.  ``save_game`` raises
``SaveRefused`` while ``world.occupation is not None``, with a
message naming the task from ``Occupation.text`` in C's own
phrasing: "You cannot save the game while you are <task>."  This
is deliberate -- a live occupation holds a generator frame, which
a pickle cannot carry -- it is written down here, and the player
is told: the front-end prints ``str(exc)`` and writes no file.

The core is I/O-free.  ``save_game`` returns bytes and
``restore_game`` takes bytes: no filesystem, no paths, no clock.
The file, and the ``--save`` / ``--load`` flags and the web route,
belong to the front-ends (phase C).

What the next wave lands: ``SAVE_VERSION``, the ``EDITLEVEL``
analogue that refuses a mismatched blob loudly, and
``SaveGame(version, world, rng)`` -- the save carries the rng, so
a load never re-seeds and the restored game draws exactly as the
original would have.
"""
