"""The save game: the pickle serialiser, and the ledger truth for it.

PLAN-SAVE-RESTORE phase 0 (the ledger truth, comments only): this
module is the home for the save subsystem.  The record and the API
land in phase A -- ``SAVE_VERSION``, ``SaveGame``, ``save_game``,
``restore_game`` and ``SaveRefused`` -- and phase B added the
occupation refusal and the loud refusal of any other unpicklable
state.  This docstring is the one place that says what the save
subsystem is and why the ledger rows that name it close the way
they do.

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
function is re-implemented.  The six ``save-format`` rows are
exactly these, verified against their home modules, and they closed
in the sweep wave (phase D) by deletion:

- ``core/artifact.py`` -- ``artifact.c`` 118-128 (``save_artifacts``)
  and ``artifact.c`` 132-146 (``restore_artifacts``): 2 rows.
- ``core/dungeon.py`` -- ``dungeon.c`` 148-206 / 210-263
  (``save_dungeon`` / ``restore_dungeon``): 1 row.  The row's
  ``ledger_to_dnum`` / ``ledger_to_dlev`` half (1412-1437) was
  re-tokenised to ``visited-levels``, not deleted -- it is a live
  read over ``world.dungeons``, not a serialiser arm.
- ``core/timeout.py`` -- ``timeout.c`` 2667-2728
  (``save_timers`` / ``restore_timers``): 1 row.
- ``core/track.py`` -- ``track.c`` 74-105
  (``save_track`` / ``rest_track``): 1 row.
- ``core/worm.py`` -- ``worm.c`` 527-568
  (``save_worm`` / ``rest_worm``): 1 row.

``save-format`` was the standing token for those six rows; it
retired when its LAST row closed in phase D, leaving
``KNOWN_NEED_TOKENS`` and entering ``LANDED_SYSTEMS`` in
``tools/list_skips.py`` in the same commit.  Phase D landed the
ledger sweep: all six rows closed by deletion (a closure sentence
in each owning module's docstring), the ledger moved 2016 -> 2011
rows / 468 -> 467 tokens, and the one half that did not close --
``ledger_to_dnum`` / ``ledger_to_dlev`` -- re-opened under
``visited-levels`` instead of being deleted.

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

What the record carries: ``SAVE_VERSION``, the ``EDITLEVEL``
analogue that refuses a mismatched blob loudly, and
``SaveGame(version, world, rng)`` -- the save carries the rng, so
a load never re-seeds and the restored game draws exactly as the
original would have.

Phase A landed: the record and the API below this docstring --
``SAVE_VERSION = 1`` (the version tag; ``restore_game`` refuses a
mismatched blob with a ``ValueError`` naming both versions),
``SaveGame(version, world, rng)``, ``save_game`` returning bytes
and ``restore_game`` taking bytes and returning ``(world, rng)``
(no re-seeding), and ``SaveRefused``, defined (and raised by the phase B guard
below).
A pickle of a ``World`` carries the full object graph, but one
prompt-scoped state is scrubbed on the way out: ``World.__getstate__``
(``core/types.py``) saves a clean ``GetposState()`` in place of the
live one, so the ``getvalid`` / ``hilitefunc`` closures a prompt
installs are dropped, never relied on, and the caller's world is not
mutated.  Phase B landed: the save-safety guard in ``save_game`` -- the
occupation refusal (``SaveRefused`` while ``world.occupation is
not None``, naming the task from ``Occupation.text``; a documented,
player-announced divergence, since the front-end prints
``str(exc)`` and writes no file) and a loud ``SaveRefused`` for any
other unpicklable state, instead of a traceback.  The
prompt-scoped callables are already dropped, not relied on, by
``World.__getstate__`` (phase A), not phase B.  Phase C landed the
front-end flags (``main.py``'s ``--save`` / ``--load`` and the web
save routes); phase D closed the six rows above.
"""

from __future__ import annotations

import pickle
from dataclasses import dataclass

from .types import World

SAVE_VERSION = 1
"""The save record's version tag (C's ``EDITLEVEL`` analogue).

``restore_game`` refuses a blob whose record carries any other
version, loudly, rather than loading a half-shaped world."""


class SaveRefused(Exception):
    """A save the port will not make.

    ``save_game`` raises this while ``world.occupation is not
    None`` (the documented, player-announced divergence: C saves a
    running occupation, the port refuses, naming the task from
    ``Occupation.text``) and when any other state on the world
    cannot be pickled -- a loud refusal naming the offending
    state, not a traceback.  The message is the player-facing one
    (the front-end prints ``str(exc)`` and writes no file)."""


@dataclass
class SaveGame:
    """The save record: the version tag, the world and the rng.

    The rng rides with the record so a load never re-seeds -- the
    restored game draws exactly as the original would have.
    ``rng`` is a ``core.rnd.Rng`` (the game stream) or a
    ``random.Random`` (the demo stream); both pickle."""

    version: int
    world: World
    rng: object


def _offending_state(world: World, exc: Exception) -> str:
    """Name the unpicklable state, for a ``cannot save:`` refusal.

    Walk the top-level entries of ``world`` and try to pickle each
    in turn: the first that raises names itself as
    ``f"{name} ({type(value).__name__})"``.  If nothing at the top
    level fails (the culprit is nested deeper), fall back to the
    original exception's text.  The walk only reads the world; it
    mutates nothing."""
    for name, value in vars(world).items():
        try:
            pickle.dumps(value)
        except (TypeError, AttributeError):
            return f"{name} ({type(value).__name__})"
    return str(exc)


def save_game(world: World, rng: object) -> bytes:
    """Serialise ``world`` and ``rng`` into a save blob.

    Pure: returns bytes, writes nothing, reads no clock.  The
    ``World.__getstate__`` scrub drops the prompt-scoped
    ``getpos_state`` callables (see ``core/types.py``); the caller's
    ``world`` is not mutated.  Refuses loudly, before any blob is
    made: while ``world.occupation is not None`` the occupation
    refusal (phase B, a documented, player-announced divergence)
    raises ``SaveRefused`` naming the task, and any other
    unpicklable state converts the pickle's ``TypeError`` /
    ``AttributeError`` into ``SaveRefused`` naming the offending
    state, never letting a plain traceback escape.
    """
    if world.occupation is not None:
        raise SaveRefused(
            f"You cannot save the game while you are {world.occupation.text}."
        )
    try:
        return pickle.dumps(SaveGame(version=SAVE_VERSION, world=world, rng=rng))
    except (TypeError, AttributeError) as exc:
        raise SaveRefused(f"cannot save: {_offending_state(world, exc)}") from exc


def restore_game(blob: bytes) -> tuple[World, object]:
    """Restore a save blob into ``(world, rng)``.

    Refuses a blob whose record version is not ``SAVE_VERSION`` by
    raising ``ValueError`` naming both versions -- never loading a
    half-shaped record.  No re-seeding: the returned rng is the one
    the save carried, at the position the save left it."""
    record = pickle.loads(blob)
    if record.version != SAVE_VERSION:
        raise ValueError(
            f"save version {record.version} is not supported "
            f"(this build saves version {SAVE_VERSION})"
        )
    return record.world, record.rng
