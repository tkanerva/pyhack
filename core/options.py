"""The option system: the skeleton of src/options.c.

C's options.c is ~9500 lines: a 238-entry ``allopt`` table
(include/optlist.h) whose ``optfn_*`` handlers each own one option,
plus the ``paranoia`` sub-table, the rc-file / environment parsing
machinery, the interactive option menus and the ``status_hilite``
parser.  This module is the home for the *shared* skeleton those
handlers sit on:

- the boolean option table -- ``Option`` rows for the options this
  wave wires, each carrying C's ``opt_in`` / ``opt_out`` default
  (optlist.h's ``Off`` / ``On`` second field), its storage field on
  ``World`` and its C handler's ``do_set`` behaviour;
- ``set_option`` / ``get_option`` -- C's ``process_option`` do_set /
  get_val pair (options.c 2965-3028 is the paranoia handler's form,
  3316-3342 the pickup_types form);
- the ``paranoia`` table (options.c 149-182) and
  ``paranoid_confirm`` (options.c 2888-3028): the bitmask parse --
  a bare value resets, ``+`` / ``-`` augment, ``!`` / ``no`` negate
  a token, ``none`` / ``all`` are the whole-mask words;
- ``parse_config`` -- the rc line ``OPTIONS=name:value`` /
  ``OPTIONS=!name`` subset (options.c 10181's ``discover`` read and
  the tut-1 nhlua.c 1879 ``nh.parse_config`` lines), which writes
  into the same table;
- ``init_options`` (options.c 7188: ``flags.paranoia_bits =
  PARANOID_PRAY | PARANOID_SWIM | PARANOID_TRAP``) -- the defaults
  the rc file then augments.

The state lives on ``World``: ``world.options`` is an
``OptionsState`` (the ``flags.*`` / ``iflags.*`` / ``paranoia_bits``
triad, reduced to the fields wired so far).  The rest of C's
``flags`` / ``iflags`` / ``opt.*`` / ``iflags.status_hilites`` --
``autopickup`` / ``pickup_types`` stay on ``World`` directly, as
they already do, until a field-by-field migration wave moves them
into ``options`` (the two spellings are kept in step by
``init_options`` / ``set_option``).

Ledger rows for what this skeleton still defers:

  SKIP: options.c 60-90 — needs options-table — the full allopt table (optlist.h's 238 entries; this wave wires the boolean subset the read-sites use)
  SKIP: options.c 3327-3402 — needs options-table — optfn_pickup_types' value parse (the class-glyph string: the port keeps pickup_types on World, written directly)
  SKIP: options.c 5960-6020 — needs menu — the interactive paranoia menu (do_paranoia_menu; the rc parse is wired)
  SKIP: options.c 10080-10250 — needs options-table — parse_config's full dispatcher (the option-name lookup + the per-handler do_set; this wave wires the boolean / paranoia / discover subset)
  SKIP: options.c 7188-7240 — needs options-table — init_options' remaining defaults (the symbol sets, inv_order, pickup_burden, sortloot)

Simplifications (documented, not bugs):

- only the ``opt_in`` / ``opt_out`` *boolean* subset is wired; the
  string / choice / count / range handlers (``NHOPTO`` / ``NHOPTC`` /
  ``NHOPTR`` / ``NHOPTN``) stay named skips until a read-site needs
  one;
- the interactive ``m O`` option menu and the ``#option`` command
  are not ported -- ``set_option`` / ``parse_config`` are the
  programmatic surface, driven by tests and by the future newgame
  rc read;
- ``pickup_types`` / ``autopickup`` stay ``World`` fields (the
  pickup wave's existing contract); ``set_option("pickup", ...)``
  writes ``world.autopickup`` and ``set_option("autopickup", ...)``
  writes the same field (C's ``optfn_autopickup`` sets
  ``flags.pickup``; the two names are aliases in C).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .types import World

# The PARANOID_* bit values (include/flag.h 83-95).
PARANOID_CONFIRM = 0x0001
PARANOID_QUIT = 0x0002
PARANOID_DIE = 0x0004
PARANOID_BONES = 0x0008
PARANOID_HIT = 0x0010
PARANOID_PRAY = 0x0020
PARANOID_REMOVE = 0x0040
PARANOID_BREAKWAND = 0x0080
PARANOID_WERECHANGE = 0x0100
PARANOID_EATING = 0x0200
PARANOID_SWIM = 0x0400
PARANOID_TRAP = 0x0800
PARANOID_AUTOALL = 0x1000

# The default paranoia mask (options.c 7188: init_options sets
# PARANOID_PRAY | PARANOID_SWIM | PARANOID_TRAP before the rc file
# is read).
DEFAULT_PARANOIA_BITS = PARANOID_PRAY | PARANOID_SWIM | PARANOID_TRAP


@dataclass(frozen=True)
class ParanoiaEntry:
    """One row of C's ``paranoia[]`` table (options.c 149-182):
    ``(flagmask, argname, argMinLen, synonym, synMinLen, description)``.
    The ``none`` / ``all`` rows carry flagmask 0 / ~0 and are
    handled specially (C 3002-3006)."""

    flagmask: int
    argname: str
    arg_min_len: int
    synonym: Optional[str] = None
    syn_min_len: int = 0


# C's paranoia[] (options.c 149-182), in table order.  The first
# eight entries use the (flagmask, argname, argMinLen, synonym,
# synMinLen) shape; the last two are the whole-mask words.
PARANOIA: Tuple[ParanoiaEntry, ...] = (
    ParanoiaEntry(PARANOID_CONFIRM, "Confirm", 1, "Paranoia", 2),
    ParanoiaEntry(PARANOID_QUIT, "quit", 1, "explore", 2),
    ParanoiaEntry(PARANOID_DIE, "die", 1, "death", 2),
    ParanoiaEntry(PARANOID_BONES, "bones", 1),
    ParanoiaEntry(PARANOID_HIT, "attack", 1, "hit", 1),
    ParanoiaEntry(PARANOID_BREAKWAND, "wand-break", 2, "break-wand", 2),
    ParanoiaEntry(PARANOID_EATING, "eat", 1, "continue", 4),
    ParanoiaEntry(PARANOID_WERECHANGE, "Were-change", 2),
    ParanoiaEntry(PARANOID_PRAY, "pray", 1),
    ParanoiaEntry(PARANOID_TRAP, "trap", 1, "move-trap", 1),
    ParanoiaEntry(PARANOID_AUTOALL, "Autoall", 2, "autoselect-all", 2),
    ParanoiaEntry(PARANOID_SWIM, "swim", 1),
    ParanoiaEntry(PARANOID_REMOVE, "Remove", 1, "Takeoff", 1),
    ParanoiaEntry(0, "none", 4),
    ParanoiaEntry(-1, "all", 3),
)


def match_optname(user_string: str, optn_name: str, min_length: int) -> bool:
    """C: match_optname (options.c 6774-6784) -- a user-supplied
    option string is a proper leading substring of ``optn_name``,
    case-insensitively, at least ``min_length`` characters long.
    ``val_allowed`` is False here: the paranoia parse splits the
    value off before matching (C 2990-2991)."""
    return len(user_string) >= min_length and optn_name.lower().startswith(
        user_string.lower()
    )


def parse_paranoia(value: str, current_bits: int) -> Tuple[int, Optional[str]]:
    """C: the ``paranoid_confirm`` handler (options.c 2953-3028).

    A bare value resets all bits first, then sets the named ones;
    a leading ``+`` keeps the existing bits and sets, ``-`` keeps
    and clears.  Each space-separated token may be ``!``-negated or
    ``no``-prefixed (``nofoo`` == ``!foo``; the ``no`` prefix is
    only taken when the third character is neither ``n`` nor the
    end of the token, so ``none`` / ``nope`` keep their shape).
    ``none`` clears all (a no-op under ``+`` / ``-``), ``all`` sets
    all bits.

    Returns ``(new_bits, error)`` -- ``error`` is the unknown-token
    name, or None on success (C's ``config_error_add``)."""
    if not value:
        return current_bits, None
    plus_or_minus = False
    negated = False
    if value[0] in "+-":
        plus_or_minus = True
        negated = value[0] == "-"
        rest = value[1:]
        if rest.startswith(" "):
            rest = rest[1:]
        value = rest
    else:
        current_bits = 0
    bits = current_bits
    for token in value.split():
        tok_negated = negated
        if token.startswith("!"):
            tok_negated = True
            token = token[1:].lstrip()
        elif (
            len(token) >= 3
            and token[0].lower() == "n"
            and token[1].lower() == "o"
            and token[2].lower() not in ("n",)
        ):
            tok_negated = True
            token = token[2:]
        matched = False
        for entry in PARANOIA:
            if match_optname(token, entry.argname, entry.arg_min_len) or (
                entry.synonym is not None
                and match_optname(token, entry.synonym, entry.syn_min_len)
            ):
                matched = True
                if entry.flagmask == 0:
                    # "none": clear all, unless augmenting (+ / -)
                    if not plus_or_minus:
                        bits = 0
                elif tok_negated:
                    bits &= ~entry.flagmask
                else:
                    bits |= entry.flagmask
                break
        if not matched:
            return bits, token
    return bits, None


@dataclass
class OptionsState:
    """The ``flags`` / ``iflags`` / ``paranoia_bits`` state the port
    wires so far (C: include/flag.h's ``flags`` struct and
    ``iflags``).  ``autoquiver`` and ``fireassist`` live here;
    ``autopickup`` / ``pickup`` are ``World`` fields (the pickup
    wave's contract), and ``discover`` (flags.explore, flag.h 32)
    is the wizard-mode flag the u_init.c 1383 kit reads."""

    autoquiver: bool = False  # optlist.h 196: opt_in, Off
    fireassist: bool = True  # optlist.h 315: opt_out, On
    discover: bool = False  # flags.explore (flag.h 32); off by default
    pickup_thrown: bool = False  # optlist.h 589: opt_out, Off
    pickup_stolen: bool = False  # optlist.h 586: opt_out, Off
    mention_walls: bool = False  # optlist.h 440: opt_in, Off
    mention_decor: bool = False  # optlist.h 434: opt_in, Off
    lit_corridor: bool = False  # optlist.h 423: opt_in, Off
    mention_map: bool = False  # optlist.h 437: opt_in, Off
    paranoia_bits: int = DEFAULT_PARANOIA_BITS


# The boolean option table: name -> (storage attribute on
# OptionsState, default).  C's NHOPTB rows (optlist.h) name the
# storage field; the port's field is the attribute name.
_BOOL_OPTIONS: Dict[str, Tuple[str, bool]] = {
    "autoquiver": ("autoquiver", False),  # opt_in, Off
    "fireassist": ("fireassist", True),  # opt_out, On
    "discover": ("discover", False),  # flags.explore
    "autopickup": ("autopickup", False),  # opt_in, Off -- World field
    "pickup": ("autopickup", False),  # alias of autopickup
    "pickup_thrown": ("pickup_thrown", False),  # opt_out, Off
    "pickup_stolen": ("pickup_stolen", False),  # opt_out, Off
    "mention_walls": ("mention_walls", False),  # opt_in, Off
    "mention_decor": ("mention_decor", False),  # opt_in, Off
    "lit_corridor": ("lit_corridor", False),  # opt_in, Off
    "mention_map": ("mention_map", False),  # opt_in, Off
}


def _options_state(world: World) -> OptionsState:
    """The world's option state, created lazily on first use."""
    state = getattr(world, "options", None)
    if state is None:
        state = OptionsState()
        world.options = state  # type: ignore[attr-defined]
    return state


def init_options(world: World) -> OptionsState:
    """C: init_options (options.c 7188-7240) -- the defaults before
    the rc file is read: ``paranoia_bits = PARANOID_PRAY |
    PARANOID_SWIM | PARANOID_TRAP``, the boolean defaults from
    optlist.h (``autopickup`` off, ``autoquiver`` off,
    ``fireassist`` on, ``discover`` off).  The symbol-set /
    inv_order / pickup_burden / sortloot defaults stay named skips
    (the module docstring)."""
    state = OptionsState()
    world.options = state  # type: ignore[attr-defined]
    world.autopickup = False  # C: autopickup opt_in, Off (optlist.h 190)
    return state


def get_option(world: World, name: str) -> Optional[bool]:
    """C: process_option's ``get_val`` -- the boolean value of a
    wired option, or None for an unwired name."""
    entry = _BOOL_OPTIONS.get(name)
    if entry is None:
        return None
    attr, _default = entry
    if attr == "autopickup":
        return world.autopickup
    return getattr(_options_state(world), attr, None)


def set_option(world: World, name: str, value: bool = True) -> bool:
    """C: process_option's ``do_set`` for a boolean option: ``name``
    sets it, ``!name`` (``value=False``) clears it.  Returns True
    when the option is wired (an unknown name is a no-op, C's
    config_error path)."""
    entry = _BOOL_OPTIONS.get(name)
    if entry is None:
        return False
    attr, _default = entry
    if attr == "autopickup":
        world.autopickup = value
    else:
        setattr(_options_state(world), attr, value)
    return True


def paranoid(world: World, flagmask: int) -> bool:
    """The ``Paranoid*`` macros (flag.h 556-584): a paranoia bit
    test against the world's ``paranoia_bits``."""
    return (_options_state(world).paranoia_bits & flagmask) != 0


def paranoid_autoall(world: World) -> bool:
    """C: ParanoidAutoAll (flag.h 584) -- the pickup.c 527-529
    disjunct: with no menu filter active, 'A' is accepted when
    this bit is set."""
    return paranoid(world, PARANOID_AUTOALL)


def parse_config(world: World, line: str) -> List[str]:
    """C: parse_config (options.c 10080-10250) -- one rc line:
    ``OPTIONS=name:value``, ``OPTIONS=!name`` or ``OPTIONS=name``
    (the bare form sets a boolean).  The ``paranoid_confirm``
    handler takes its value through ``parse_paranoia``; booleans
    take the ``!`` prefix as negation.  Returns the config errors
    (C's ``config_error_add`` strings); an empty list is a clean
    parse.  Unknown names are errors, not silences."""
    errors: List[str] = []
    text = line.strip()
    if not text.upper().startswith("OPTIONS="):
        return errors
    n = len("OPTIONS=")
    rest = text[n:]
    if not rest:
        return errors
    negated = rest.startswith("!")
    if negated:
        rest = rest[1:]
    name, sep, value = rest.partition(":")
    if sep and "=" in value:
        n, _eq, v = rest.partition("=")
        name, value = n, v
    if name == "paranoid_confirm":
        if negated:
            if value:
                errors.append("!%s does not accept a value" % name)
            else:
                _options_state(world).paranoia_bits = 0
        elif not value:
            errors.append("%s requires a value; use 'none' to cancel all" % name)
        else:
            bits, unknown = parse_paranoia(value, _options_state(world).paranoia_bits)
            _options_state(world).paranoia_bits = bits
            if unknown is not None:
                errors.append("Unknown %s parameter '%s'" % (name, unknown))
        return errors
    if name in _BOOL_OPTIONS:
        if sep:
            errors.append("%s does not accept a value" % name)
        else:
            set_option(world, name, not negated)
        return errors
    errors.append("Unknown option '%s'" % name)
    return errors
