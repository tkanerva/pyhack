"""Floor engravings -- the minimal engraving model.

Port of the create / look-up / delete half of the NetHack 5.0 engraving
system (src/engrave.c), the part the level generators and the shop door
sign need.  C keeps a level-wide linked list (``head_engr``) of
``struct engr`` keyed by (engr_x, engr_y); this port keeps the engraving
on the Tile itself (``Tile.engr``, see core.types.Engraving), so the
list and its walk are replaced by a tile field.

C provenance (the spans, verified against nethack_index/symbols):

  src/engrave.c  engr_at() 231-242, make_engr_at() 408-458,
                 del_engr_at() 461-468 (which calls del_engr() 1666-1685)

Included:

  engr_at(map_, x, y)   -- the engraving at the square, if any
  make_engr_at(...)     -- make (or replace) the engraving at the square
  del_engr_at(map_, x, y) -- remove the engraving at the square (the
                 half the swamp pools run over and the shop door sign
                 and the graves use)
  wipeout_text(...)     -- degrade ``cnt`` characters of a text
  wipe_engr_at(...)     -- erode the engraving at the square (the
                 half ``mon_spell_hits_spot`` drives)

Included (Wave 222): ``wipe_engr_at`` + ``wipeout_text`` (engrave.c
272-291, 121-184) -- the erosion half ``mon_spell_hits_spot`` drives
when a shower of missiles scuffs an engraving; the ``u_wipe_engr``
player-facing wrapper stays named (it is ``can_reach_floor``-gated and
its callers are the movement / kick waves).

Not ported, each named: the three text copies (actual / remembered /
pristine) collapse to one (the hero never re-reads or repairs an
engraving in this wave); the time-based wear (engr_time, the "the
engraving wears away" path) is not ported; the Elbereth special case in
make_engr_at (C: ``guardobjects`` / exercise(A_WIS)) is not ported; the
doengrave() / read_engr_at() player-facing half (the ``-e`` command,
the "You feel a surge of power" path) is not ported.


PLAN-ITEMS phase 0 (the group's to-do list; every span verified
against nethack_index/symbols/engrave.json) -- the player-facing half
of engrave.c (the ``-e`` command and the read half) is not ported:

  SKIP: engrave.c 961-1285 -- needs engrave -- doengrave (the ``-e`` command; no engrave command)
  SKIP: engrave.c 1288-1515 -- needs engrave -- engrave (the engraving prompt + write; no engrave command)
  SKIP: engrave.c 545-931 -- needs engrave -- doengrave_ctx_init / doengrave_sfx_item_WAN / doengrave_sfx_item / doengrave_ctx_verb (the engraving's context + the tool-suffix text; no engrave command)
  SKIP: engrave.c 503-542 -- needs engrave -- u_can_engrave (the engrave gate; no engrave command)
  SKIP: engrave.c 481-500 -- needs engrave -- stylus_ok (the stylus gate; no engrave command)
  SKIP: engrave.c 187-229 -- needs engrave -- can_reach_floor / cant_reach_floor (the floor-reach gate; no engrave command)
  SKIP: engrave.c 318-406 -- needs engrave -- read_engr_at (the ``"`` read half; no engrave command)
  SKIP: engrave.c 251-316 -- needs engrave -- sengr_at / engr_can_be_felt (the felt / remembered reads; no engrave command)
  SKIP: engrave.c 1745-1763 -- needs engrave -- see_engraving / feel_engraving (the display's see / feel halves; no engrave command)
  SKIP: engrave.c 1786-1790 -- needs engrave -- blengr (the blind-engraving display; no engrave command)
  SKIP: engrave.c 51-64 -- needs engrave -- random_engraving (the random engraving text; no engrave command)
  SKIP: engrave.c 264-269 -- needs engrave -- u_wipe_engr (the player's wipe; the throw.py row's machinery)
  SKIP: engrave.c 1688-1703 -- needs engrave -- rloc_engr (the random-square engraving; no engrave command)
  SKIP: engrave.c 1728-1743 -- needs engrave -- disturb_grave (the grave disturbance; no graves)

  NAMED DIVERGENCE (no ledger row): the save / sanity half
  (sanitize_engravings 1519-1527, forget_engravings 1530-1543,
  engraving_sanity_check 1545-1570, save_engravings 1572-1602,
  rest_engravings 1605-1641, engr_stats 1647-1662) -- the pickle save
  (PLAN-STATE phase D) is the serializer; engr_stats is wizard mode.

"""

from __future__ import annotations

from typing import Optional

from .types import Engraving, Map, Tile

# C: engrave.h -- the engraving types (struct engr.engr_type).  These
# are this NetHack's names and values: DUST 1, ENGRAVE 2, BURN 3, MARK 4,
# ENGR_BLOOD 5, HEADSTONE 6, N_ENGRAVE 6 (engrave.h rev 1.22).  The
# E_* spelling is the port's; C spells them DUST / ENGRAVE / BURN / ...
# (a bare DUST would collide with nothing here, but the E_ prefix keeps
# the call sites readable next to the E_-less engrave_type field).
E_DUST = 1  # C: DUST -- a finger, a wand of digging, a tool tip
E_ENGRAVE = 2  # C: ENGRAVE -- a hard tool (the rnd(5) default range)
E_BURN = 3  # C: BURN -- a wand of fire / a lit torch
E_MARK = 4  # C: MARK -- a wand of striking / a weapon point
E_ENGR_BLOOD = 5  # C: ENGR_BLOOD -- written in blood
E_HEADSTONE = 6  # C: HEADSTONE -- a grave's headstone
N_ENGRAVE = 6  # C: N_ENGRAVE -- the count (rnd(N_ENGRAVE - 1) is the
#                     roll C would make for an unknown tool: 1..5)


def engr_at(map_: Map, x: int, y: int) -> Optional[Engraving]:
    """C: engrave.c#engr_at -- the engraving at (x, y), if any.

    C walks the level-wide ``head_engr`` list for a matching
    (engr_x, engr_y); here the key is the Tile, so it is a tile read.
    """
    if not map_.in_bounds((x, y)):
        return None
    return map_.tile_at((x, y)).engr


def make_engr_at(
    map_: Map, x: int, y: int, text: str, engr_type: int = E_DUST
) -> Optional[Engraving]:
    """C: engrave.c#make_engr_at -- make the engraving ``text`` at
    (x, y), replacing any engraving already there.

    C deletes the existing engraving first (``engr_at`` + ``del_engr``)
    and then news a fresh one; here that is a single tile write.  The
    engraving type is stored as given; C rolls ``rnd(N_ENGRAVE - 1)``
    (1..5 -- never HEADSTONE) whenever the caller passes a non-positive
    type, and that roll is a named simplification, so callers pass an
    explicit ``E_*`` value and the default is the plainest one, DUST.
    The Elbereth special case (C: ``guardobjects`` when ``in_mklev``,
    exercise(A_WIS) otherwise) is not ported.
    """
    if not map_.in_bounds((x, y)):
        return None
    tile: Tile = map_.tile_at((x, y))
    engraving = Engraving(text=text, type=engr_type)
    tile.engr = engraving
    return engraving


def del_engr_at(map_: Map, x: int, y: int) -> None:
    """C: engrave.c#del_engr_at -- remove the engraving at (x, y) (the
    half the swamp pools run over and the shop door sign and the graves
    use).  C looks the engraving up and unlinks it; here it is a tile
    write.  A square with no engraving is left alone (C: the ``if (ep)``
    guard)."""
    if not map_.in_bounds((x, y)):
        return
    map_.tile_at((x, y)).engr = None


# C: engrave.c 67-117 -- the rubout substitution table (``rubouts[]``):
# ``(wipefrom, wipeto)`` pairs; when a degraded character matches a
# ``wipefrom`` and the use_rubout roll says so, the character becomes a
# random character of ``wipeto``.  Order is C's; the lookup is a linear
# scan in C's order (the first match wins, as there).
_RUBOUTS = (
    ("A", "^"),
    ("B", "Pb["),
    ("C", "("),
    ("D", "|)["),
    ("E", "|FL[_"),
    ("F", "|-"),
    ("G", "C("),
    ("H", "|-"),
    ("I", "|"),
    ("K", "|<"),
    ("L", "|_"),
    ("M", "|"),
    ("N", "|\\"),
    ("O", "C("),
    ("P", "F"),
    ("Q", "C("),
    ("R", "PF"),
    ("T", "|"),
    ("U", "J"),
    ("V", "/\\"),
    ("W", "V/\\"),
    ("Z", "/"),
    ("b", "|"),
    ("d", "c|"),
    ("e", "c"),
    ("g", "c"),
    ("h", "n"),
    ("j", "i"),
    ("k", "|"),
    ("l", "|"),
    ("m", "nr"),
    ("n", "r"),
    ("o", "c"),
    ("q", "c"),
    ("w", "v"),
    ("y", "v"),
    (":", "."),
    (";", ",:"),
    (",", "."),
    ("=", "-"),
    ("+", "-|"),
    ("*", "+"),
    ("@", "0"),
    ("0", "C("),
    ("1", "|"),
    ("6", "o"),
    ("7", "/"),
    ("8", "3o"),
)


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1 (the port's 0-based convention)."""
    return rng.randint(0, n - 1)


def wipeout_text(text: str, cnt: int, rng=None) -> str:
    """C: engrave.c#wipeout_text (121-184) -- degrade ``cnt`` characters
    of ``text`` (the engraving's ``actual_text`` copy).

    The seeded branch (C's ``seed != 0`` -- ``nxt = seed % lth``, the
    ``seed *= 31; seed %= BUFSZ - 1`` advance, ``use_rubout = seed & 3``)
    is dropped: every port caller passes ``seed = 0`` (the random
    branch), so the port takes the rng instead and the seeded sequence
    is a named divergence (the only seeded caller, ``random_engraving``,
    is not ported).  The ``cnt`` loop draws ``rn2(lth)`` then
    ``rn2(4)`` per pass (C's order), skips spaces (the pass is spent),
    turns unreadable punctuation (``?.,'`-|_``) into a space, and on a
    use_rubout hit substitutes a random character of the matching
    rubout's ``wipeto`` -- otherwise ``?``.  The trailing-space trim
    (C 182-183) is part of the answer.
    """
    chars = list(text)
    if rng is not None and len(chars) and cnt > 0:
        for _ in range(cnt):
            nxt = _rn2(rng, len(chars))
            use_rubout = _rn2(rng, 4)
            ch = chars[nxt]
            if ch == " ":
                continue
            if ch in "?.,'`-|_":
                chars[nxt] = " "
                continue
            if use_rubout:
                for wipefrom, wipeto in _RUBOUTS:
                    if ch == wipefrom:
                        chars[nxt] = wipeto[_rn2(rng, len(wipeto))]
                        break
                else:
                    chars[nxt] = "?"
            else:
                chars[nxt] = "?"
    while chars and chars[-1] == " ":
        chars.pop()
    return "".join(chars)


def wipe_engr_at(
    map_: Map, x: int, y: int, cnt: int, rng, magical: bool = False
) -> None:
    """C: engrave.c#wipe_engr_at (272-291) -- erode the engraving at
    ``(x, y)`` by up to ``cnt`` characters.

    The port's ``Engraving`` has no ``nowipeout`` bit (the minimal
    model drops it), so the C ``!ep->nowipeout`` half of the guard is
    a no-op here; the HEADSTONE indelibility stays.  The BURN gate
    (``ep->engr_type != BURN || is_ice(x, y) || (magical && !rn2(2))``)
    keeps only its ``magical`` half -- the port has no ice terrain
    (``is_ice`` is the standing ``water`` row; C 279's ``is_ice``
    disjunct is dead here).  For non-DUST / non-ENGR_BLOOD engravings
    the effective ``cnt`` is collapsed to 0 or 1 by the
    ``rn2(1 + 50 / (cnt + 1)) ? 0 : 1`` roll (C 281, integer division);
    the erosion itself is ``wipeout_text`` with ``seed = 0``, then the
    leading spaces are stripped (C 285-286) and an emptied engraving
    is deleted.  Out-of-bounds squares are a no-op (the port's
    tile-grid guard, as in ``engr_at``).
    """
    if not map_.in_bounds((x, y)):
        return
    tile: Tile = map_.tile_at((x, y))
    ep = tile.engr
    if ep is None or ep.type == E_HEADSTONE:
        return
    if ep.type == E_BURN and not (magical and not _rn2(rng, 2)):
        return
    eff_cnt = cnt
    if ep.type != E_DUST and ep.type != E_ENGR_BLOOD:
        eff_cnt = 0 if _rn2(rng, 1 + 50 // (cnt + 1)) else 1
    wiped = wipeout_text(ep.text, eff_cnt, rng)
    wiped = wiped.lstrip(" ")
    if wiped:
        ep.text = wiped
    else:
        tile.engr = None
