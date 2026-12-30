"""The pure half of zap.c's wish family (PLAN-ITEMS phase H3a).

C keeps ``wish_history`` / ``wish_history_idx`` as file statics.  The port
keeps them on ``World`` (the all-state-in-the-World rule).  The functions
below port zap.c 6178-6233 and 6240-6323 without C's window I/O:
``wishcmdassist`` returns the lines a front end should display, and the
history menu exposes C's internal selection values.

H3b-1 has landed the input helpers in core.objnam (objnam.c 3966-4271).
Not landed: ``makewish`` itself (zap.c 6327-6436), because its object
parser still needs postparse1/2/3 and top-level ``readobjnam``
(objnam.c 4273-5434), and its inventory / conduct / livelog / artifact /
corpse / terrain tails need their own systems.  ``item_what`` also remains
a named skip.  The wand of wishing's call site therefore stays deferred.

C's wish history is under ``#ifdef DEBUG``.  ``wish_history_add`` retains
C's wizard gate; ``wish_history_flush`` and the menu mapping do not add a
new gate (C's callers are the wizard-only wish path).
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from . import options
from .types import World, you

MAXWISHTRY = 5  # zap.c 6174
MAX_WISH_HISTORY = 20  # zap.c 6235

_WISH_INFO: Tuple[str, ...] = (
    "Wish details:",
    "",
    'Enter the name of an object, such as "potion of monster detection",',
    '"scroll labeled README", "elven mithril-coat", or "Grimtooth"',
    "(without the quotes).",
    "",
    "For object types which come in stacks, you may specify a plural name",
    'such as "potions of healing", or specify a count, such as "1000 gold',
    'pieces", although that aspect of your wish might not be granted.',
    "",
    "You may also specify various prefix values which might be used to",
    'modify the item, such as "uncursed" or "rustproof" or "+1".',
    "Most modifiers shown when viewing your inventory can be specified.",
    "",
    "You may specify 'nothing' to explicitly decline this wish.",
)
_CARDINALS: Tuple[str, ...] = ("zero", "one", "two", "three", "four", "five")


def wishcmdassist(world: World, triesleft: int) -> List[str]:
    """C: wishcmdassist (zap.c 6178-6233), as displayable text lines.

    ``triesleft`` is C's ``MAXWISHTRY - tries``.  Counts above five use
    C's ``too_many`` word; ``plur`` is empty only for exactly one.
    """
    lines = list(_WISH_INFO)
    if you(world.hero).uconduct.wishes == 0:
        lines.append("Doing so will preserve 'wishless' conduct.")
    lines.append("")
    cardinal = _CARDINALS[triesleft] if 0 <= triesleft < len(_CARDINALS) else "too many"
    more = " more" if triesleft < MAXWISHTRY else ""
    plural = "" if triesleft == 1 else "s"
    lines.append(
        "If you specify an unrecognized object name "
        + cardinal
        + more
        + " time"
        + plural
        + ","
    )
    lines.append("a randomly chosen item will be granted.")
    lines.append("")
    if options.get_option(world, "cmdassist"):
        lines.append("(Suppress this assistance with !cmdassist in your config file.)")
    return lines


def wish_history_add(world: World, buf: str) -> None:
    """C: wish_history_add (zap.c 6240-6269).

    A case-insensitive existing entry that is a prefix of ``buf`` suppresses
    the addition (C compares exactly ``strlen(existing)`` characters).  The
    ring replaces the slot at ``wish_history_idx`` after all 20 slots have
    been examined, then advances the index.
    """
    if not world.wizard:
        return
    for i in range(MAX_WISH_HISTORY):
        idx = (world.wish_history_idx + i) % MAX_WISH_HISTORY
        old = world.wish_history[idx]
        if old is None:
            continue
        if old.lower() == buf[: len(old)].lower():
            return
    idx = (world.wish_history_idx + MAX_WISH_HISTORY) % MAX_WISH_HISTORY
    world.wish_history[idx] = buf
    world.wish_history_idx = (world.wish_history_idx + 1) % MAX_WISH_HISTORY


def wish_history_flush(world: World) -> None:
    """C: wish_history_flush (zap.c 6272-6284): clear all 20 slots."""
    for idx in range(MAX_WISH_HISTORY):
        world.wish_history[idx] = None
    world.wish_history_idx = 0


def wish_history_entries(world: World) -> List[str]:
    """The menu rows in C's order: newest first (zap.c 6302-6309)."""
    entries: List[str] = []
    for i in range(MAX_WISH_HISTORY - 1, -1, -1):
        idx = (world.wish_history_idx + i) % MAX_WISH_HISTORY
        entry = world.wish_history[idx]
        if entry is not None:
            entries.append(entry)
    return entries


def wish_history_menu(world: World, selection: Optional[int]) -> Optional[str]:
    """Return C's selected wish text without modifying the input buffer.

    ``selection`` is the menu item's C ``a_int`` value (1..20), not its
    visible row number: 20 is newest and 1 is oldest.  ``None`` is C's
    no-selection result and leaves the buffer unchanged.
    """
    if selection is None:
        return None
    idx = (world.wish_history_idx + selection - 1) % MAX_WISH_HISTORY
    return world.wish_history[idx]
