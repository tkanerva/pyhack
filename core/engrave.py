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


PLAN-ITEMS phase F (the player-facing half; every span verified
against nethack_index/symbols/engrave.json) -- wave F1 landed the
gates and the small half (can_reach_floor / cant_reach_floor,
sengr_at / u_wipe_engr / engr_can_be_felt, freehand / stylus_ok /
u_can_engrave, read_engr_at re-homed from core.pickup, see_engraving
/ feel_engraving / blengr).  What is still not ported (wave F2, the
``-e`` command):

  SKIP: engrave.c 961-1285 -- needs engrave -- doengrave (the ``-e`` command; no engrave command)
  SKIP: engrave.c 1288-1515 -- needs engrave -- engrave (the engraving prompt + write; no engrave command)
  SKIP: engrave.c 545-931 -- needs engrave -- doengrave_ctx_init / doengrave_sfx_item_WAN / doengrave_sfx_item / doengrave_ctx_verb (the engraving's context + the tool-suffix text; no engrave command)

  NAMED DIVERGENCE (no ledger row): the save / sanity half
  (sanitize_engravings 1519-1527, forget_engravings 1530-1543,
  engraving_sanity_check 1545-1570, save_engravings 1572-1602,
  rest_engravings 1605-1641, engr_stats 1647-1662) -- the pickle save
  (PLAN-STATE phase D) is the serializer; engr_stats is wizard mode.

  Named divergences of the F1 ports (no ledger row): the minimal
  Engraving model carries no ``eread`` / ``erevealed`` / ``engr_time``
  fields, so ``sengr_at``'s ``engr_time <= svm.moves`` test and
  ``read_engr_at``'s remembered-text bookkeeping (C 399-401) read the
  live text only; ``can_reach_floor``'s ``Is_airlevel`` /
  ``Is_waterlevel`` arms are constant False (the standing port fact,
  as in core.dig / core.invent); the ``uteetering_at_seen_pit`` /
  ``uescaped_shaft`` pit arms (C 210-212) are named skips (no
  teetering machinery); ``random_engraving`` (51-64) stays unported
  (needs the rumors / engrave text files); ``disturb_grave`` (1728-1743)
  is a named divergence (no grave ``disturbed`` field; the ghoul
  spawn + exercise(A_WIS) half is unported).

"""

from __future__ import annotations

from typing import List, Optional

from .display import newsym
from .events import MessageEvent
from .hacklib import is_blind
from .mondata import (
    AT_HUGS,
    attacktype,
    cantwield,
    ceiling_hider,
    is_animal,
    is_whirly,
    sticks,
)
from .monst_defs import MZ_HUGE
from .objects import ObjClass, ObjType, Prop, Skill
from .props import has_property
from .types import (
    Engraving,
    Item,
    Map,
    Pos,
    TerrainType,
    Tile,
    World,
    accessible,
    is_lava,
    is_ice,
    is_pool,
    you,
)
from .weapon import P_BASIC, bimanual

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


# ------------------------------------------------------------
# PLAN-ITEMS phase F wave F1 -- the gates + the small half
# ------------------------------------------------------------


def can_reach_floor(world: World, check_pit: bool = True) -> bool:
    """C: can_reach_floor (src/engrave.c 187-215) -- can the hero reach
    something at ground level?

    The gates, in C's order: the swallowed / hugged hero (``u.uswallow``
    or ``u.ustuck`` held by a creature whose arms pin it -- C's comment
    reads the arms as pinned rather than lifted above the floor);
    Levitation (the ``Is_airlevel`` / ``Is_waterlevel`` disjuncts are
    constant False in the port -- the standing fact, as in core.dig /
    core.invent); an unskilled / restricted rider; a hiding ceiling-hider
    (``u.uundetected && ceiling_hider``); then the TRUE arms -- Flying or
    ``msize >= MZ_HUGE``.  The pit tail (``check_pit``) reads the
    ``uteetering_at_seen_pit`` / ``uescaped_shaft`` gates, which the
    port has no machinery for -- a named skip, so a pit never blocks
    the reach here.  The hero's own row is ``gy.youmonst.data``
    (``mon.mdata``)."""
    hero = world.hero
    # (no local alias: the scanner requires you(hero).field spelled out)
    if you(hero).uswallow:
        return False
    stuck = you(hero).ustuck
    if stuck is not None:
        holder = world.actors.get(stuck)
        mdat = holder.mdata if holder is not None else None
        if mdat is not None and not sticks(mdat) and attacktype(mdat, AT_HUGS):
            return False
    if has_property(world, hero, Prop.LEVITATION):
        return False
    # Restricted / unskilled riders cannot reach the floor (C 202-203)
    if you(hero).usteed is not None:
        skills = you(hero).skills
        if skills is None or skills.skill[int(Skill.P_RIDING)] < P_BASIC:
            return False
    if you(hero).uundetected:
        mdat = hero.mdata
        if mdat is not None and ceiling_hider(mdat):
            return False
    if has_property(world, hero, Prop.FLYING):
        return True
    mdat = hero.mdata
    if mdat is not None and mdat.msize >= MZ_HUGE:
        return True
    # C 210-212: the pit tail -- uteetering_at_seen_pit /
    # uescaped_shaft have no port machinery (named skip); a trap
    # under the hero never blocks the reach here.
    return True


def cant_reach_floor(
    world: World, pos: Pos, up: bool, check_pit: bool, wand_engraving: bool
) -> MessageEvent:
    """C: cant_reach_floor (src/engrave.c 218-229) -- the message the
    caller prints after determining the hero cannot reach: the wand
    arm's "The wand does nothing more, and the tip of the wand" subject,
    the ``up`` ceiling arm, the pit arm (``check_pit`` and the hero can
    reach the floor: "bottom of the pit") or the plain ``surface``."""
    from .throw import ceiling, surface  # local import: throw is the owner

    if wand_engraving:
        who = "The wand does nothing more, and the tip of the wand"
    else:
        who = "You"
    if up:
        where = ceiling(world.map.tile_at(pos).typ)
    elif check_pit and can_reach_floor(world, False):
        where = "bottom of the pit"
    else:
        where = surface(world, pos)
    return MessageEvent(f"{who} can't reach the {where}.")


def sengr_at(map_: Map, text: str, x: int, y: int, strict: bool = False):
    """C: sengr_at (src/engrave.c 251-262) -- the engraving at (x, y)
    whose text matches ``text`` (strict: the whole text, case-folded;
    loose: a substring), skipping HEADSTONEs.

    C's ``engr_time <= svm.moves`` freshness test has no state to read
    (the minimal Engraving carries no engr_time -- the module
    docstring's named divergence), so the port answers the text match
    alone."""
    ep = engr_at(map_, x, y)
    if ep is not None and ep.type != E_HEADSTONE:
        if strict:
            if ep.text.lower() == text.lower():
                return ep
        elif text.lower() in ep.text.lower():
            return ep
    return None


def u_wipe_engr(
    world: World, cnt: int, rng, magical: bool = False
) -> List[MessageEvent]:
    """C: u_wipe_engr (src/engrave.c 264-269) -- the hero wipes up to
    ``cnt`` characters off the engraving underfoot, gated on
    ``can_reach_floor(TRUE)``.  The ``wipe_engr_at`` call is C's
    (``magical`` FALSE); this is the generator form the throw path's
    driver pumps (the dothrow.c 138 site)."""
    if can_reach_floor(world, True):
        wipe_engr_at(world.map, world.hero.pos[0], world.hero.pos[1], cnt, rng, magical)
    return []


def engr_can_be_felt(ep: Engraving) -> bool:
    """C: engr_can_be_felt (src/engrave.c 297-316) -- the engraving type
    ladder: ENGRAVE / HEADSTONE / BURN can be felt; DUST / MARK /
    ENGR_BLOOD (and C's default arm) cannot."""
    return ep.type in (E_ENGRAVE, E_HEADSTONE, E_BURN)


def freehand(world: World) -> bool:
    """C: freehand (src/engrave.c 473-478) -- can the hero engrave
    bare-handed?  No weapon, or the weapon is not welded, or it is not
    two-handed (or the shield hand is empty / not cursed).

    C's ``welded(uwep)`` reads the WIELDED weapon; the port's
    ``wield.welded`` takes the item and tests ``obj == uwep`` itself
    (C: welded, wield.c 1055-1063)."""
    from .worn import which_armor  # local import: worn reads no cycle
    from . import wield  # local import: wield reads no cycle
    from .objects import W_ARMS, W_WEP

    hero = world.hero
    wep = which_armor(world, hero, W_WEP)
    arms = which_armor(world, hero, W_ARMS)
    if wep is None or not wield.welded(world, hero, wep):
        return True
    if bimanual(wep):
        return arms is None or not arms.cursed
    return True


def stylus_ok(item: Optional[Item]) -> int:
    """C: stylus_ok (src/engrave.c 481-500) -- the getobj("engrave
    with") callback: weapons / wands / gems / rings are SUGGEST (the
    C's potential-extension comment aside, they are the reachable
    stylus set), a towel or the magic marker is SUGGEST, everything
    else DOWNPLAY.  None (the empty slot) is C's GETOBJ_SUGGEST.

    The port's collapse (the write.write_ok precedent): the callback
    answers the SUGGEST set; the ranking rides the front-end's getobj
    menu (PLAN-INVENT G)."""
    if item is None:
        return 1  # C: GETOBJ_SUGGEST
    oclass = int(item.oclass)
    if oclass in (
        int(ObjClass.WEAPON),
        int(ObjClass.WAND),
        int(ObjClass.GEM),
        int(ObjClass.RING),
    ):
        return 1
    if oclass == int(ObjClass.TOOL) and int(item.otyp) in (
        int(ObjType.TOWEL),
        int(ObjType.MAGIC_MARKER),
    ):
        return 1
    return -1  # C: GETOBJ_DOWNPLAY


def u_can_engrave(world: World) -> Optional[MessageEvent]:
    """C: u_can_engrave (src/engrave.c 503-542) -- can the hero engrave
    at all, at their location?  Returns the refusal MessageEvent (None
    when yes).

    The gates, in C's order: the swallowed hero (an animal engulfer --
    "What would you write? \"Jonah was here\"?"; a whirly one --
    cant_reach_floor); lava; a pool (C's ``IS_FOUNTAIN`` disjunct is a
    named skip -- the port has no fountain terrain); air / cloud
    (``IS_AIR``); inaccessible terrain; then ``cantwield``.  C's
    ``check_capacity`` tail (539-540) is a named skip -- the capacity
    refusal belongs to the pickup gate (the port's ``calc_capacity``
    has no caller-side message here)."""
    from .throw import surface  # local import: throw is the owner

    hero = world.hero
    # (no local alias: the scanner requires you(hero).field spelled out)
    pos = hero.pos
    typ = world.map.tile_at(pos).typ
    stuck = you(hero).ustuck
    if you(hero).uswallow and stuck is not None:
        holder = world.actors.get(stuck)
        mdat = holder.mdata if holder is not None else None
        if mdat is not None:
            if is_animal(mdat):
                return MessageEvent('What would you write?  "Jonah was here"?')
            if is_whirly(mdat):
                return cant_reach_floor(world, pos, False, False, False)
        # amorphous engulfer: allowed here, the 'jello' result lands
        # in doengrave() (F2)
    if is_lava(typ):
        return MessageEvent(f"You can't write on the {surface(world, pos)}!")
    if is_pool(typ):
        return MessageEvent(f"You can't write on the {surface(world, pos)}!")
    if typ in (TerrainType.AIR, TerrainType.CLOUD):
        # C 524-528: IS_AIR -- cloud vapor or thin air
        return MessageEvent(
            "You can't write in "
            + ("cloud vapor" if typ == TerrainType.CLOUD else "thin air")
            + "!"
        )
    if not accessible(typ):
        return MessageEvent("You can't write here.")
    mdat = hero.mdata
    if mdat is not None and cantwield(mdat):
        return MessageEvent("You can't even hold anything!")
    return None


def read_engr_at(world: World, pos: Pos) -> List[MessageEvent]:
    """C: read_engr_at (src/engrave.c 318-406) -- the engraving under
    the hero's feet, read aloud.  Returns C's lines (the sensing line
    plus the "You read the words: \"...\"." tail) or nothing.

    Re-homed here from core.pickup (wave F1): the pickup move hook
    keeps calling ``pickup.read_engr``, which delegates to this.

    The port's minimal engraving model (one text copy, no wear, no
    eread flag -- the module docstring) means C's remembered / pristine
    bookkeeping (399-401) and the punctuation-skip test (389-396) have
    no state to read; the port always appends the period (C's
    elen < 2 arm, the common case for the demo's signs).  C's
    ``nomul(0)`` run-stop (402-403) is the port's per-turn render."""
    from .throw import surface  # local import: throw is the owner

    tile = world.map.tile_at(pos)
    engr = tile.engr
    if engr is None or not engr.text:
        return []
    blind = is_blind(world.hero)
    events: List[MessageEvent] = []
    if engr.type == E_DUST:
        if not blind:
            events.append(
                MessageEvent(
                    f"Something is written here in the "
                    f"{'frost' if is_ice(tile.typ) else 'dust'}."
                )
            )
    elif engr.type in (E_ENGRAVE, E_HEADSTONE):
        # C 337-343: !Blind ORS can_reach_floor(TRUE) -- a sighted hero
        # always senses; a blind hero only when the floor is reachable
        if not blind or can_reach_floor(world):
            events.append(
                MessageEvent(
                    f"Something is engraved here on the {surface(world, pos)}."
                )
            )
    elif engr.type == E_BURN:
        # C 344-350: the same guard as the E_ENGRAVE arm
        if not blind or can_reach_floor(world):
            events.append(
                MessageEvent(
                    f"Some text has been "
                    f"{'melted' if is_ice(tile.typ) else 'burned'} "
                    f"into the {surface(world, pos)} here."
                )
            )
    elif engr.type == E_MARK:
        if not blind:
            events.append(
                MessageEvent(
                    f"There's some graffiti on the {surface(world, pos)} here."
                )
            )
    elif engr.type == E_ENGR_BLOOD:
        if not blind:
            events.append(MessageEvent("You see a message scrawled in blood here."))
    else:
        # C's impossible() arm (367-369): the port has no engraving
        # types beyond E_HEADSTONE
        events.append(MessageEvent("Something is written here in a very strange way."))
    if events:
        # C 397: the words themselves (C's endpunct rule reduces to
        # the period -- the minimal model keeps no pristine copy)
        events.append(
            MessageEvent(
                f"You {'feel the words' if blind else 'read'}: \"{engr.text}\"."
            )
        )
    return events


def see_engraving(world: World, pos: Pos) -> None:
    """C: see_engraving (src/engrave.c 1745-1749) -- the engraving's
    square is re-displayed (C: newsym(engr_x, engr_y)).  The engraving
    lives on the Tile, so the key is the position."""
    newsym(world, pos)


def feel_engraving(world: World, pos: Pos) -> None:
    """C: feel_engraving (src/engrave.c 1753-1763) -- like
    see_engraving but overrides vision, and only for a felt engraving
    type.  C's ``eread`` / ``erevealed`` writes have no state to read
    (the minimal model); the port maps the engraving into the memory
    (the map_engraving half) and re-displays the square."""
    from .detect import map_engraving  # local import: detect reads no cycle

    engr = engr_at(world.map, pos[0], pos[1])
    if engr is not None and engr_can_be_felt(engr):
        map_engraving(world, pos)
        newsym(world, pos)
