"""The option system: the skeleton of src/options.c.

C's options.c is ~10k lines: a 238-entry ``allopt`` table
(include/optlist.h) whose ``optfn_*`` handlers each own one option,
plus the ``paranoia`` sub-table, the rc-file / environment parsing
machinery, the interactive option menus and the ``status_hilite``
parser.  This module is the home for the *shared* skeleton those
handlers sit on:

- the boolean option table -- ``_BOOL_OPTIONS`` maps an option name to
  its storage attribute on ``OptionsState`` and to C's ``initval``
  (optlist.h's ``Off`` / ``On``: the ``opt_in`` rows default off, the
  ``opt_out`` rows on -- ``initoptions`` copies ``initval`` into every
  ``addr``, options.c 7186-7189);
- ``set_option`` / ``get_option`` -- C's ``process_option`` do_set /
  get_val pair, reduced to the boolean case (``optfn_boolean``);
- the ``paranoia`` table (options.c 136-181) and
  ``optfn_paranoid_confirmation`` (options.c 2827-3052): the bitmask
  parse -- a bare value resets, ``+`` / ``-`` augment, ``!`` / ``no``
  negate a token, ``none`` / ``all`` are the whole-mask words;
- ``parse_config`` -- one rc ``OPTIONS=...`` line (C's
  ``cnf_line_OPTIONS``, cfgfiles.c 606-613, hands the text to
  ``parseoptions``, options.c 488-692), which writes into the same
  table;
- ``init_options`` (C's ``initoptions``, options.c 7093-7210: the
  ``initval`` copy at 7186-7189 and ``flags.paranoia_bits =
  PARANOID_PRAY | PARANOID_SWIM | PARANOID_TRAP`` at 7194) -- the
  defaults the rc file then augments.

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
  SKIP: options.c 5960-6020 — needs menu — the interactive paranoia menu (handler_paranoid_confirmation; the rc parse is wired)
  SKIP: options.c 488-692 — needs options-table — parseoptions' full dispatcher (the option-name lookup, the alias pass and the per-handler do_set; this wave wires the boolean / paranoia subset)
  SKIP: options.c 7093-7210 — needs options-table — initoptions' remaining defaults (the symbol sets, inv_order, pickup_burden, sortloot)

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
  writes the same field (C's ``autopickup`` row is the one that owns
  ``flags.pickup``, optlist.h 190-192 -- "pickup" is the port's short
  spelling of the same field, not a C option name);
- ``discover`` is NOT an allopt entry in C: ``discover`` is
  ``#define discover flags.explore`` (flag.h 33), set by
  ``set_playmode`` (options.c 10173-10191) and read by u_init.c 1383;
  the port accepts it through the same table because that is how
  ``core.u_init`` reads it (``get_option(world, "discover")``) -- a
  named divergence;
- the option is ``paranoid_confirmation`` in this C (optlist.h 566,
  alias ``prayconfirm``); the port accepts the older 3.6 spelling
  ``paranoid_confirm`` as well as C's own name (the tests and the
  doc/Guidebook text use the short one);
- ``parse_config`` parses one option per line: no comma-separated
  list, no ``set_in_*`` phase restrictions and no duplicate detection
  (all of ``parseoptions``, options.c 488-692).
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


# C's paranoia[] (options.c 136-181), in table order.  The first
# thirteen entries use the (flagmask, argname, argMinLen, synonym,
# synMinLen, explain) shape; the last two are the whole-mask words.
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
    ``no``-prefixed (``nofoo`` == ``!foo``).  C's own test for the
    ``no`` prefix is mis-parenthesised (``lowc(op[2] != 'n'
    && lowc(op[2]) != '\0')``, options.c 2980-2981, which reads a
    *character* as a boolean); the port writes what C meant -- a third
    character exists and is not ``n``, so ``none`` / ``nope`` keep
    their shape.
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
            and token[2].lower() != "n"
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
    pickup_thrown: bool = True  # optlist.h 589: opt_out, On
    pickup_stolen: bool = True  # optlist.h 586: opt_out, On
    mention_walls: bool = False  # optlist.h 440: opt_in, Off
    mention_decor: bool = False  # optlist.h 434: opt_in, Off
    lit_corridor: bool = False  # optlist.h 423: opt_in, Off
    mention_map: bool = False  # optlist.h 437: opt_in, Off
    cmdassist: bool = True  # iflags.cmdassist, optlist.h 239-240: On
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
    "pickup_thrown": ("pickup_thrown", True),  # opt_out, On
    "pickup_stolen": ("pickup_stolen", True),  # opt_out, On
    "mention_walls": ("mention_walls", False),  # opt_in, Off
    "mention_decor": ("mention_decor", False),  # opt_in, Off
    "lit_corridor": ("lit_corridor", False),  # opt_in, Off
    "mention_map": ("mention_map", False),  # opt_in, Off
    "cmdassist": ("cmdassist", True),  # optlist.h 239-240: opt_out, On
}


def _options_state(world: World) -> OptionsState:
    """The world's option state, created lazily on first use (with the
    ``optlist.h`` defaults until ``init_options`` runs)."""
    state = world.options
    if state is None:
        state = OptionsState()
        world.options = state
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
    world.options = state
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


def _split_value(text: str) -> Tuple[str, str, str]:
    """C: ``length_without_val`` / ``string_for_opt`` (options.c
    6753-6784, 6679-6715) -- an option string may carry its value
    after a ``:`` or an ``=`` ("might have a colon or equals sign and
    arbitrary value appended").  Returns ``(name, separator, value)``
    with separator "" when there is no value at all."""
    for i, char in enumerate(text):
        if char in ":=":
            tail = i + 1
            return text[:i], char, text[tail:]
    return text, "", ""


# C's option name is ``paranoid_confirmation`` (optlist.h 566, alias
# ``prayconfirm``); the 3.6 spelling ``paranoid_confirm`` is accepted
# too (the module docstring's named divergence).
_PARANOIA_NAMES = ("paranoid_confirm", "paranoid_confirmation")


def parse_config(world: World, line: str) -> List[str]:
    """C: one rc ``OPTIONS=...`` line -- ``cnf_line_OPTIONS``
    (cfgfiles.c 606-613), which hands the text to ``parseoptions``
    (options.c 488-692).  The subset wired here: ``OPTIONS=name`` and
    ``OPTIONS=!name`` for a boolean, ``OPTIONS=name:value`` for
    ``paranoid_confirmation`` (its value goes through
    ``parse_paranoia``).  A value may follow a ``:`` or an ``=``, as
    in C (``_split_value``).  Returns the config errors (C's
    ``config_error_add`` strings); an empty list is a clean parse.
    Unknown names are errors, not silences."""
    errors: List[str] = []
    text = line.strip()
    pfx = len("OPTIONS=")
    if text[:pfx].upper() != "OPTIONS=":
        return errors
    rest = text[pfx:]
    if not rest:
        return errors
    negated = rest.startswith("!")
    if negated:
        rest = rest[1:]
    name, sep, value = _split_value(rest)
    if name in _PARANOIA_NAMES:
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
