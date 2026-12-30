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

Wave F2 landed the command half: doengrave (961-1285) + the engrave
  occupation (1288-1515) + the ctx helpers (545-931: doengrave_ctx_init
  / doengrave_sfx_item_WAN / doengrave_sfx_item / doengrave_ctx_verb),
  wired as ``EngraveCommand`` (the ``E`` key in both front-ends).  The
  ``engrave`` ledger token retires with this wave (its last 3 rows
  closed).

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
  (needs the rumors / engrave text files; wave H1b-2c-iii's ``zap_map``'s WAN_POLYMORPH arm carries the ``namegen`` row); ``disturb_grave`` (1728-1743)
  is a named divergence (no grave ``disturbed`` field; the ghoul
  spawn + exercise(A_WIS) half is unported).

"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generator, List, Optional

from .display import newsym
from .events import DiscoveryEvent, Event, MessageEvent
from .experience import more_experienced
from .hacklib import is_blind, is_hallucinating, mungspaces
from .hacklib_inflection import upstart, vtense
from .invent import HANDS_SYM, doname, type_name_known, useup
from .mondata import (
    AT_HUGS,
    attacktype,
    cantwield,
    ceiling_hider,
    is_animal,
    is_demon,
    is_vampire,
    is_whirly,
    sticks,
)
from .monst_defs import BodyPart, MZ_HUGE
from .objects import ObjClass, ObjType, Prop, Skill, W_WEP, object_type
from .objects_defs import W_ARMH
from .props import has_property
from .rules import process_events
from .types import (
    Engraving,
    Item,
    Map,
    Monster,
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
from .weapon import P_BASIC, bimanual, dry_a_towel, is_blade, is_wet_towel
from .worn import is_boots, which_armor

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

BUFSZ = 256  # C: global.h:397 -- the getlin buffer size (the engrave /
# doengrave room guards count against BUFSZ - 1)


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
    a no-op here.  C (engrave.c 275) protects ONLY ``engr_type ==
    HEADSTONE`` -- a MARK or ENGRAVE square IS erodible (the port had
    this wrong until wave H1b-2c-iii).  The BURN gate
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
    # C 275 protects ONLY HEADSTONE; MARK / ENGRAVE squares erode.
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


# ------------------------------------------------------------
# PLAN-ITEMS phase F wave F2 -- the engrave command
# (engrave.c 545-931 the ctx helpers, 961-1285 doengrave,
#  1288-1515 the engrave occupation)
# ------------------------------------------------------------


@dataclass
class _DoengraveCtx:
    """C: struct _doengrave_ctx (engrave.c 9-40) -- the doengrave
    context, reduced to the port's shapes.

    C's four char buffers (``buf`` / ``ebuf`` / ``fbuf`` / ``qbuf``)
    collapse to plain ``str`` fields (the port's no-buffers rule);
    ``writer`` / ``everb`` / ``eloc`` stay the C strings they are.
    The occupation's own state (``svc.context.engraving``) lives in
    the ``_engrave_occupation`` generator's frame (the C struct's
    twin), not here."""

    dengr: bool = False  # C: wipe out the current engraving
    doblind: bool = False  # C: the engraving blinds the hero
    doknown: bool = False  # C: identify the stylus
    eow: bool = False  # C: overwrite oep
    ptext: bool = True  # C: prompt for the engrave text
    teleengr: bool = False  # C: move the old engraving
    zapwand: bool = False  # C: remove a wand charge
    disprefresh: bool = False  # C: the display needs a refresh
    adding: bool = False  # C: adding to an existing engraving
    hero_told_it_vanished: bool = False
    time: bool = False  # C: de->ret == ECMD_TIME (the turn spent)
    type: int = E_DUST  # C: de->type (the engraving type)
    otype: int = 0  # C: de->oetype (the current engraving's type)
    jello: bool = False  # C: engraving in slime
    frosted: bool = False  # C: engraving on ice
    len: int = 0  # C: de->len (the non-space char count)
    buf: str = ""  # C: de->buf (the final / poly engraving text)
    post_engr_text: str = ""  # C: de->post_engr_text
    writer: str = ""  # C: de->writer (the tool's name)
    everb: str = ""  # C: de->everb (the present-tense verb)
    eloc: str = ""  # C: de->eloc (where the engraving is)
    otmp: Optional[Item] = None  # C: de->otmp (the stylus)
    oep: Optional[Engraving] = None  # C: de->oep (the current engraving)


def _fingertip(world: World, hero: Monster) -> str:
    """C: body_part(FINGERTIP) -- the hero's fingertip name
    (mbodypart, polyself.c 1971-2140)."""
    from .mondata import mbodypart  # local import: mondata reads no cycle

    mdat = hero.mdata
    if mdat is None:
        return "fingertip"
    return mbodypart(mdat, BodyPart.FINGERTIP)


def _hand_name(world: World, hero: Monster) -> str:
    """C: body_part(HAND) -- the hero's hand name."""
    from .mondata import mbodypart  # local import: mondata reads no cycle

    mdat = hero.mdata
    if mdat is None:
        return "hand"
    return mbodypart(mdat, BodyPart.HAND)


def _mon_nam(mon: Optional[Monster]) -> str:
    """C: mon_nam(m) -- "the <name>" (the steed._mon_nam shape)."""
    # house note: the private import is the cycle-breaker precedent
    # (steed -> mondata, not the other way); keep the private import.
    from .steed import _mon_nam as _nam  # local import: cycle breaker

    if mon is None:
        return "it"
    return _nam(mon)


def _yname(hero: Monster, item: Item) -> str:
    """C: yname (objnam.c 2388-2404) -- "your <name>" (the possessive
    name; C's shk_your over cxname).  The port's divergence: the
    ``doname`` stand-in carries the stack count (C's cxname does not)
    -- documented, not a bug."""
    return "your " + doname(hero, item)


def _yname2(hero: Monster, item: Item) -> str:
    """C: Yname2 -- yname with the first letter capitalised (the
    sentence subject: "Your dagger gets dull.")."""
    return upstart(_yname(hero, item))


def _yobjnam2(hero: Monster, item: Item, verb: str) -> str:
    """C: Yobjnam2(obj, verb) -- the capitalised possessive name with
    the verb conjugated ("Your towel gets")."""
    name = _yname(hero, item)
    return f"{upstart(name)} {vtense(name, verb)}"


def _ctx_init(world: World, hero_id: str, de: _DoengraveCtx) -> None:
    """C: doengrave_ctx_init (src/engrave.c 545-581) -- zero the
    context, read the engraving under the hero's feet, and set the
    demon / vampire blood type and the jello / frosted flags."""
    hero = world.actors[hero_id]
    ep = engr_at(world.map, hero.pos[0], hero.pos[1])
    de.oep = ep
    if ep is not None:
        de.otype = ep.type
    mdat = hero.mdata
    if mdat is not None and (is_demon(mdat) or is_vampire(mdat)):
        de.type = E_ENGR_BLOOD
    stuck = you(hero).ustuck
    if you(hero).uswallow and stuck is not None:
        holder = world.actors.get(stuck)
        hdat = holder.mdata if holder is not None else None
        de.jello = not (hdat is not None and (is_animal(hdat) or is_whirly(hdat)))
    de.frosted = is_ice(world.map.tile_at(hero.pos).typ)


def _wan_vanish(world: World, de: _DoengraveCtx) -> None:
    """C 668-678: the CANCELLATION / MAKE_INVISIBLE vanish arm (the
    WAN_COLD fall-through's target) -- the "vanishes!" line and the
    ``dengr`` flag."""
    from .throw import surface  # local import: throw is the owner

    if de.oep is not None and de.oep.type != E_HEADSTONE:
        if not is_blind(world.hero):
            de.post_engr_text = (
                f"The engraving on the {surface(world, world.hero.pos)} vanishes!"
            )
            de.hero_told_it_vanished = True
        de.dengr = True


def _sfx_item_wan(world: World, de: _DoengraveCtx) -> None:
    """C: doengrave_sfx_item_WAN (src/engrave.c 583-744) -- the wand
    arms of the tool-suffix ladder: the post-engraving text and the
    flags (``type`` / ``ptext`` / ``dengr`` / ``teleengr`` /
    ``doblind`` / ``doknown``).

    Two named skips inside: the NODIR wands' ``zapnodir(otmp)`` call
    (the NODIR sfx itself is unported) and the WAN_POLYMORPH arm's
    random-engraving text (``random_engraving`` / ``blengr`` /
    ``xcrypt`` need the engrave / rumors text files, which the port
    does not carry)."""
    from .throw import surface  # local import: throw is the owner

    hero = world.hero
    pos = hero.pos
    otmp = de.otmp
    if otmp is None:
        return
    otyp = int(otmp.otyp)
    blind = is_blind(hero)
    deaf = hero.deaf
    tile = world.map.tile_at(pos)
    if otyp == int(ObjType.WAN_STRIKING):
        de.post_engr_text = "The wand unsuccessfully fights your attempt to write!"
    elif otyp == int(ObjType.WAN_SLOW_MONSTER):
        if not blind:
            de.post_engr_text = f"The bugs on the {surface(world, pos)} slow down!"
    elif otyp == int(ObjType.WAN_SPEED_MONSTER):
        if not blind:
            de.post_engr_text = f"The bugs on the {surface(world, pos)} speed up!"
    elif otyp == int(ObjType.WAN_MAGIC_MISSILE):
        de.ptext = True
        if not blind:
            de.post_engr_text = f"The {surface(world, pos)} is riddled by bullet holes!"
    elif otyp in (int(ObjType.WAN_SLEEP), int(ObjType.WAN_DEATH)):
        if not blind:
            de.post_engr_text = f"The bugs on the {surface(world, pos)} stop moving!"
    elif otyp == int(ObjType.WAN_COLD):
        if not blind:
            de.post_engr_text = "A few ice cubes drop from the wand."
        if de.oep is not None and de.oep.type == E_BURN:
            # C 664-666: the FALLTHROUGH into the vanish arm
            _wan_vanish(world, de)
    elif otyp in (int(ObjType.WAN_CANCELLATION), int(ObjType.WAN_MAKE_INVISIBLE)):
        _wan_vanish(world, de)
    elif otyp == int(ObjType.WAN_TELEPORTATION):
        if de.oep is not None and de.oep.type != E_HEADSTONE:
            if not blind:
                de.post_engr_text = (
                    f"The engraving on the {surface(world, pos)} vanishes!"
                )
                de.hero_told_it_vanished = True
            de.teleengr = True
    elif otyp == int(ObjType.WAN_DIGGING):
        de.ptext = True
        de.type = E_ENGRAVE
        if not type_name_known(world, otyp):
            de.doknown = True
        if blind and not deaf:
            de.post_engr_text = "You hear drilling!"
        elif blind:
            de.post_engr_text = "You feel tremors."
        elif tile.typ == TerrainType.GRAVE:
            de.post_engr_text = "Chips fly out from the headstone."
        elif de.frosted:
            de.post_engr_text = "Ice chips fly up from the ice surface!"
        elif tile.typ == TerrainType.DRAWBRIDGE_DOWN:
            de.post_engr_text = "Splinters fly up from the bridge."
        else:
            de.post_engr_text = "Gravel flies up from the floor."
    elif otyp == int(ObjType.WAN_FIRE):
        de.ptext = True
        de.type = E_BURN
        if not type_name_known(world, otyp):
            de.doknown = True
        de.post_engr_text = (
            "You feel the wand heat up." if blind else "Flames fly from the wand."
        )
    elif otyp == int(ObjType.WAN_LIGHTNING):
        de.ptext = True
        de.type = E_BURN
        if not type_name_known(world, otyp):
            de.doknown = True
        if not blind:
            de.post_engr_text = "Lightning arcs from the wand."
            de.doblind = True
        else:
            de.post_engr_text = (
                "You hear crackling!" if not deaf else "Your hair stands up!"
            )
    # the NODIR wands (the zapnodir sfx) and WAN_POLYMORPH are the
    # named skips above; WAN_NOTHING / UNDEAD_TURNING / OPENING /
    # LOCKING / PROBING and the default arm are C's ``break``.


def _zappable(wand: Item, rng) -> tuple[List[Event], bool]:
    """C: zappable (src/zap.c 2527-2536) -- can the hero wrench one
    last charge out of the wand?  A cancelled wand (``spe < 0``) or
    a wrest roll (``rn2(WAND_WREST_CHANCE)``, 121 -- C refuses on a
    NONZERO roll, so only a 0 wrestles) refuses (no event); on the
    last charge the wrest line prints here (C 2532)
    before the charge is spent (``wand->spe--``).  Returns
    ``(events, ok)`` -- the _sfx_item house shape."""
    if wand.spe < 0 or (wand.spe == 0 and _rn2(rng, 121)):
        return [], False
    events: List[Event] = []
    if wand.spe == 0:
        events.append(MessageEvent("You wrest one last charge from the worn-out wand."))
    wand.spe -= 1
    return events, True


def _sfx_item(world: World, hero_id: str, de: _DoengraveCtx, rng) -> tuple:
    """C: doengrave_sfx_item (src/engrave.c 746-898) -- the tool-suffix
    ladder: the per-class effects (the gem / ring hardness, the boots,
    the too-large / too-silly refusals, the wand charge + sfx, the
    blade / marker / towel arms).  Returns ``(events, ok)`` -- C's
    boolean (FALSE = the command exits early; ``de.time`` carries the
    ECMD_TIME).

    ``check_unpaid`` (799) is the standing shop-billing skip; the
    ``flags.verbose`` gate on the identification lines (695 / 718 /
    729) reads TRUE (the port has no options system -- the demo's
    default)."""
    from .scrolls import wand_explode  # local import: scrolls -> mklev -> mkroom
    from .throw import surface  # local import: throw is the owner

    hero = world.actors[hero_id]
    otmp = de.otmp
    if otmp is None:
        return [], True
    otyp = int(otmp.otyp)
    oclass = int(otmp.oclass)
    blind = is_blind(hero)
    pos = hero.pos
    events: List[Event] = []
    if oclass == int(ObjClass.GEM) or oclass == int(ObjClass.RING):
        # C 757-765: the hard gems / rings carve (oc_tough)
        if object_type(otyp).tough:
            de.type = E_ENGRAVE
        return events, True
    if oclass == int(ObjClass.ARMOR):
        if is_boots(otmp):
            # C 766-770: boots write in DUST (the default type)
            return events, True
    if oclass in (int(ObjClass.ARMOR), int(ObjClass.BALL), int(ObjClass.ROCK)):
        # C 771-778: the too-large arm (the ARMOR fall-through + BALL / ROCK)
        events.append(MessageEvent("You can't engrave with such a large object!"))
        de.ptext = False
        return events, True
    if oclass in (int(ObjClass.FOOD), int(ObjClass.SCROLL), int(ObjClass.SPBOOK)):
        # C 780-786: the too-silly arm
        events.append(
            MessageEvent(
                f"{_yname2(hero, otmp)} would get "
                f"{'all frosty' if de.frosted else 'too dirty'}."
            )
        )
        de.ptext = False
        return events, True
    if oclass == int(ObjClass.WAND):
        # C 797-823: the charge + the sfx ladder
        zap_events, zappable_ok = _zappable(otmp, rng)
        if zappable_ok:
            events += zap_events  # C 798: the wrest line prints first
            if otmp.cursed and not _rn2(rng, 100):
                # C 800-804: the cursed backfire
                events += wand_explode(world, hero, otmp, 0, rng)
                de.time = True
                return events, False
            de.zapwand = True
            if not can_reach_floor(world, True):
                de.ptext = False
            _sfx_item_wan(world, de)
        else:
            # C 809-822: the failed wrest
            de.ptext = False
            if can_reach_floor(world, True):
                if otmp.spe < 0:
                    de.zapwand = True
                else:
                    events.append(MessageEvent("The wand is too worn out to engrave."))
        return events, True
    if oclass == int(ObjClass.WEAPON):
        # C 825-840: the blade arm (the artifact fire brand is the
        # standing artifact skip; the welded / too-dull refusals are C's)
        from . import wield  # local import: wield reads no cycle

        if is_blade(otmp):
            if wield.welded(world, hero, otmp):
                events.append(
                    MessageEvent(
                        f"{_yname2(hero, otmp)} can only scratch the "
                        f"{surface(world, pos)}."
                    )
                )
            elif otmp.spe <= -3:
                events.append(
                    MessageEvent(f"{_yname2(hero, otmp)} too dull for engraving.")
                )
            else:
                de.type = E_ENGRAVE
        return events, True
    if oclass == int(ObjClass.TOOL):
        blindfold = which_armor(world, hero, W_ARMH)
        if blindfold is not None and blindfold is otmp:
            # C 843-848: the worn blindfold refusal (ECMD_FAIL)
            events.append(
                MessageEvent(
                    "That is a bit difficult to engrave with, don't you think?"
                )
            )
            return events, False
        if otyp == int(ObjType.MAGIC_MARKER):
            # C 850-855
            if otmp.spe <= 0:
                events.append(MessageEvent("Your marker has dried out."))
            else:
                de.type = E_MARK
            return events, True
        if otyp == int(ObjType.TOWEL):
            # C 856-878: the towel arm
            de.ptext = False
            if de.oep is not None:
                if de.oep.type in (E_DUST, E_ENGR_BLOOD, E_MARK):
                    if is_wet_towel(otmp):
                        dry_a_towel(otmp, -1, True)
                    if not blind:
                        events.append(MessageEvent("You wipe out the message here."))
                    else:
                        events.append(
                            MessageEvent(
                                f"{_yobjnam2(hero, otmp, 'get')} "
                                f"{'frosty' if de.frosted else 'dusty'}."
                            )
                        )
                    # C 870: unconditional -- the !Blind test above
                    # selects only the message, not the wipe
                    de.dengr = True
                else:
                    events.append(
                        MessageEvent(
                            f"{_yname2(hero, otmp)} can't wipe out this engraving."
                        )
                    )
            else:
                events.append(
                    MessageEvent(
                        f"{_yobjnam2(hero, otmp, 'get')} "
                        f"{'frosty' if de.frosted else 'dusty'}."
                    )
                )
            return events, True
        return events, True
    # AMULET / CHAIN / POTION / COIN / RANDOM (the fingers) / the
    # default arm: C's ``break``.  VENOM / ILLOBJ are unreachable
    # through getobj (stylus_ok refuses them); C's lines stay unported.
    return events, True


def _ctx_verb(de: _DoengraveCtx) -> None:
    """C: doengrave_ctx_verb (src/engrave.c 900-931) -- the
    present-tense verb (``everb``) and location (``eloc``) pair for
    the engraving type."""
    if de.type == E_DUST:
        de.everb = "add to the writing in" if de.adding else "write in"
        de.eloc = "frost" if de.frosted else "dust"
    elif de.type == E_HEADSTONE:
        de.everb = "add to the epitaph on" if de.adding else "engrave on"
    elif de.type == E_ENGRAVE:
        de.everb = "add to the engraving in" if de.adding else "engrave in"
    elif de.type == E_BURN:
        if de.adding:
            de.everb = (
                "add to the text melted into"
                if de.frosted
                else "add to the text burned into"
            )
        else:
            de.everb = "melt into" if de.frosted else "burn into"
    elif de.type == E_MARK:
        de.everb = "add to the graffiti on" if de.adding else "scribble on"
    elif de.type == E_ENGR_BLOOD:
        de.everb = "add to the scrawl on" if de.adding else "scrawl on"
    else:
        de.everb = "add to the weird writing on" if de.adding else "write strangely on"


def _engrave_type_for(world: World, hero_id: str, de: _DoengraveCtx) -> int:
    """The type the stylus ladder sets (C's ``doengrave_sfx_item``):
    the pure preview the prompt helpers read.  It runs the SAME
    deterministic arms as the command (no draws -- the type ladder is
    draw-free), so the prompt and the command cannot disagree.

    Sync hazard: this re-derives _sfx_item's type-setting arms (and
    _prompt_type re-derives its ptext arms) -- a future arm change in
    _sfx_item must be mirrored here, or the prompt drifts."""
    otmp = de.otmp
    if otmp is None:
        return de.type
    otyp = int(otmp.otyp)
    oclass = int(otmp.oclass)
    if oclass == int(ObjClass.GEM) or oclass == int(ObjClass.RING):
        return E_ENGRAVE if object_type(otyp).tough else de.type
    if oclass == int(ObjClass.ARMOR):
        return E_DUST if is_boots(otmp) else de.type
    if oclass == int(ObjClass.WAND):
        if otyp == int(ObjType.WAN_DIGGING):
            return E_ENGRAVE
        if otyp in (int(ObjType.WAN_FIRE), int(ObjType.WAN_LIGHTNING)):
            return E_BURN
        return de.type
    if oclass == int(ObjClass.WEAPON):
        return E_ENGRAVE if is_blade(otmp) else de.type
    if oclass == int(ObjClass.TOOL) and otyp == int(ObjType.MAGIC_MARKER):
        return E_MARK if otmp.spe > 0 else de.type
    return de.type


def _prompt_type(world: World, hero_id: str, de: _DoengraveCtx) -> bool:
    """The ``ptext`` half of the sfx ladder, previewed for the prompt
    helpers (the type half rides ``_engrave_type_for``): False when C
    would not prompt (the too-large / too-silly / towel / worn-out /
    dried-marker arms).  Draw-free (the wrest lottery is NOT previewed
    -- the command re-runs it for real)."""
    otmp = de.otmp
    if otmp is None:
        return True
    otyp = int(otmp.otyp)
    oclass = int(otmp.oclass)
    if oclass == int(ObjClass.ARMOR) and not is_boots(otmp):
        return False
    if oclass in (int(ObjClass.BALL), int(ObjClass.ROCK)):
        return False
    if oclass in (int(ObjClass.FOOD), int(ObjClass.SCROLL), int(ObjClass.SPBOOK)):
        return False
    if oclass == int(ObjClass.WAND):
        # a cancelled wand does not prompt (C 809-822); the charged
        # and the last-charge wands do (the type arms keep ptext TRUE)
        return otmp.spe >= 0
    if oclass == int(ObjClass.TOOL) and otyp == int(ObjType.TOWEL):
        return False
    if oclass == int(ObjClass.TOOL) and otyp == int(ObjType.MAGIC_MARKER):
        return otmp.spe > 0
    return True


def _preview_ctx(world: World, hero_id: str, stylus_id: Optional[str]) -> _DoengraveCtx:
    """The context the two pure prompt helpers read: the ctx_init half
    (the engraving underfoot, the blood / jello / frost flags) plus
    the stylus.  Draw-free and world-mutating-free.  ``stylus_id`` is
    C's getobj answer: None / an unknown id leaves ``otmp`` None (the
    command would cancel); ``HANDS_SYM`` is C's ``hands_obj`` (the
    bare finger -- no item, but the prompt ladder still runs)."""
    de = _DoengraveCtx()
    if stylus_id is not None and stylus_id != HANDS_SYM:
        otmp = world.items.get(stylus_id)
        if otmp is not None and otmp.carrier == hero_id:
            de.otmp = otmp
    _ctx_init(world, hero_id, de)
    return de


def engrave_prompt(
    world: World, hero_id: str, stylus_id: Optional[str]
) -> Optional[str]:
    """C's getlin query (engrave.c 1209-1211): "What do you want to
    %s the %s here?" -- the pure gate the front-ends ask with (the
    ``write_prompt`` precedent).  None when C would not prompt (the
    ``ptext`` ladder refuses: the too-large / too-silly / towel /
    worn-out-wand / dried-marker arms), so the command runs without a
    text question."""
    de = _preview_ctx(world, hero_id, stylus_id)
    if stylus_id is None:
        # C's getobj cancel: no prompt at all
        return None
    if de.otmp is None and not _prompt_type(world, hero_id, de):
        return None
    de.type = _engrave_type_for(world, hero_id, de)
    de.adding = de.oep is not None and not de.eow
    # C 1192: eloc is the surface() for every type; ctx_verb overrides
    # it only for DUST (frost / dust)
    from .throw import surface  # local import: throw is the owner

    de.eloc = surface(world, world.actors[hero_id].pos)
    _ctx_verb(de)
    return f"What do you want to {de.everb} the {de.eloc} here?"


def engrave_add_question(
    world: World, hero_id: str, stylus_id: Optional[str]
) -> Optional[str]:
    """C's yn_function query (engrave.c 1142-1143): "Do you want to add
    to the current engraving?" -- the pure gate the front-ends ask
    with.  None when C would not ask (no engraving underfoot, a
    different type, a HEADSTONE -- C's no-choice arm -- or a blind
    hero; C's guard at 1136-1141)."""
    hero = world.actors[hero_id]
    de = _preview_ctx(world, hero_id, stylus_id)
    if stylus_id is None:
        return None
    if de.oep is None:
        return None
    if de.oep.type == E_HEADSTONE:
        # C 1136-1138: no choice, only append -- C does not ask
        return None
    if not _prompt_type(world, hero_id, de):
        return None
    de.type = _engrave_type_for(world, hero_id, de)
    if de.type == de.oep.type and (
        not is_blind(hero) or de.oep.type in (E_BURN, E_ENGRAVE)
    ):
        return "Do you want to add to the current engraving?"
    return None


def _engrave_occupation(
    world: World,
    hero_id: str,
    stylus_id: Optional[str],
    text: str,
    engr_type: int,
    pos: Pos,
) -> Generator[List[Event], None, List[Event]]:
    """C: engrave (src/engrave.c 1288-1515) -- the multi-turn
    engraving occupation, one round per ``send`` (the core.occupation
    generator protocol).

    The C body, in order: the teleport / lost-stylus guards, the
    ``dulling_wep`` / ``marker`` classification, the rate (10 chars,
    1 for the slow methods, ``min(10, spe * 2)`` for the marker), the
    end-of-action character count, the stylus wear (the -1 per 2
    characters dulling, the marker's ink cost), the finish-verb
    ladder, the existing-engraving append, the ``make_engr_at`` write,
    and the completion tails ("You finish ...", "You are only able to
    write ...", "You cannot write any more.").

    Named skips: C's ``splitobj`` stack-split arm (1367-1373) -- the
    port's stylus is one item, never split (the documented minimal
    model); the ``impossible()`` sanity arms (1336-1340, 1396-1398)
    are no-ops (the port's ladder cannot reach them); the ``prinv`` /
    ``update_inventory`` feedback (1410-1415) is silent (the port's
    renderer repaints the frame)."""
    from .occupation import OccupationStopped

    hero = world.actors[hero_id]
    stylus = world.items.get(stylus_id) if stylus_id is not None else None
    if stylus is not None and stylus.carrier != hero_id:
        stylus = None
    carving = engr_type in (E_ENGRAVE, E_HEADSTONE)
    dulling_wep = (
        carving
        and stylus is not None
        and int(stylus.oclass) == int(ObjClass.WEAPON)
        and (int(stylus.otyp) != int(ObjType.ATHAME) or stylus.cursed)
    )
    marker = (
        stylus is not None
        and int(stylus.otyp) == int(ObjType.MAGIC_MARKER)
        and engr_type == E_MARK
    )
    actionct = 0
    nextc = 0  # C: svc.context.engraving.nextc -- the write cursor
    ev: List[Event] = []
    try:
        while True:
            yield ev
            ev = []
            # C 1308-1312: the teleport guard
            if hero.pos != pos:
                ev.append(MessageEvent("You are unable to continue engraving."))
                return ev
            # C 1313-1326: the lost-stylus guard (the bare finger has
            # no stylus; a carried stylus that left the pack ends it)
            if stylus_id is not None and stylus_id != HANDS_SYM and stylus is None:
                ev.append(MessageEvent("You are unable to continue engraving."))
                return ev
            firsttime = actionct == 0
            actionct += 1
            # C 1342-1351: the rate
            rate = 10
            if (
                carving
                and stylus is not None
                and (
                    dulling_wep
                    or int(stylus.oclass) in (int(ObjClass.RING), int(ObjClass.GEM))
                )
            ):
                rate = 1
            elif marker and stylus is not None:
                rate = min(rate, stylus.spe * 2)
            # C 1353-1359: the end-of-action character (rate non-space
            # chars; spaces are free).  C's endc walks from nextc; the
            # port's cursor advances across actions (the C
            # svc.context.engraving.nextc pointer).
            i = rate
            end = nextc
            while end < len(text) and i > 0:
                if text[end] != " ":
                    i -= 1
                end += 1
            truncate = False
            # C 1361-1431: the stylus wear
            if dulling_wep and stylus is not None:
                if firsttime:
                    ev.append(MessageEvent(f"{_yname2(hero, stylus)} gets dull."))
                if actionct % 2 == 1:
                    if stylus.spe <= -3:
                        truncate = True
                    elif end < len(text) or actionct == 1:
                        stylus.spe -= 1
            elif marker and stylus is not None:
                ink_cost = max(rate // 2, 1)
                if stylus.spe < ink_cost:
                    ink_cost = stylus.spe
                    truncate = True
                stylus.spe -= ink_cost
                if stylus.spe == 0:
                    ev.append(MessageEvent("Your marker dries out."))
                    truncate = True
            # C 1433-1454: the finish verb
            if engr_type == E_DUST:
                finishverb = (
                    "writing in the frost"
                    if is_ice(world.map.tile_at(pos).typ)
                    else "writing in the dust"
                )
            elif engr_type in (E_HEADSTONE, E_ENGRAVE):
                finishverb = "engraving"
            elif engr_type == E_BURN:
                finishverb = (
                    "melting your message into the ice"
                    if is_ice(world.map.tile_at(pos).typ)
                    else "burning your message into the floor"
                )
            elif engr_type == E_MARK:
                finishverb = "defacing the dungeon"
            elif engr_type == E_ENGR_BLOOD:
                finishverb = "scrawling"
            else:
                finishverb = "your weird engraving"
            # C 1456-1489: the append + the write
            existing = engr_at(world.map, pos[0], pos[1])
            buf = existing.text if existing is not None else ""
            space_left = BUFSZ - len(buf) - 1  # C 1463: BUFSZ - strlen(buf) - 1
            if end > space_left:
                ev.append(MessageEvent("You run out of room to write."))
                end = space_left
                truncate = True
            if truncate and end < len(text):
                # C 1472-1474: the truncation line shows the text up
                # to endc (C's *endc = '\0' before the print)
                ev.append(MessageEvent(f'You are only able to write "{text[:end]}".'))
            else:
                truncate = False
            # C 1481-1482: strncat appends only the NEW characters
            # (nextc..endc), not the whole prefix
            buf = buf + text[nextc:end]
            make_engr_at(world.map, pos[0], pos[1], buf, engr_type)
            # C 1491-1514: the busy / done split (C's nextc = endc)
            if end < len(text):
                nextc = end
                continue  # C: return 1 -- still busy
            # finished
            if truncate:
                ev.append(MessageEvent("You cannot write any more."))
            elif not firsttime:
                ev.append(MessageEvent(f"You finish {finishverb}."))
            return ev
    except OccupationStopped:
        # C's stop_occupation: the half-engraved text stays (the
        # engraving was written character by character); no cleanup
        # events.
        return []


def _getlin_cancel(events: List[Event], de: _DoengraveCtx, hero: Monster) -> None:
    """C: engrave.c 1221-1232 -- the ONE getlin-cancel tail (the
    ``len == 0 || ESC`` check): the zapwand "glow, then fade" line
    when the wand charge was spent (blind heroes get no line), else
    ``Never_mind``; the turn is spent (ECMD_TIME).  The three
    doengrave guards (the raw cancel, the mungspaces-empty, the
    non-space-count-zero) all share this tail."""
    if de.zapwand and de.otmp is not None:
        if not is_blind(hero):
            name = doname(hero, de.otmp)
            events.append(
                MessageEvent(
                    f"The {name} {vtense(name, 'glow')}, "
                    f"then {vtense(name, 'fade')}."
                )
            )
    else:
        events.append(MessageEvent("Never mind."))
    de.time = True


def doengrave(
    world: World,
    hero_id: str,
    stylus_id: Optional[str],
    text: Optional[str],
    rng,
    confirm: Optional[bool] = True,
) -> tuple:
    """C: doengrave (src/engrave.c 961-1285) -- the ``E`` command.

    ``stylus_id`` is C's getobj("write with", stylus_ok) answer: None
    is C's ECMD_CANCEL (no turn), ``invent.HANDS_SYM`` ("-") is C's
    ``hands_obj`` (the bare finger), anything else a carried item.
    ``text`` is C's getlin answer (None / "" = C's getlin cancel,
    ECMD_TIME -- a turn, no line).  ``confirm`` answers C's "Do you
    want to add to the current engraving?" yn_function (1142-1148):
    True is 'y' (append / the default), False is 'n' (overwrite /
    wipe), None is C's 'q' (Never mind, ECMD_OK -- no turn).

    Returns ``(events, spent)`` -- the doapply house shape (``spent``
    is C's ECMD_TIME).  The engraving itself runs as the
    ``_engrave_occupation`` generator (C's ``set_occupation(engrave,
    "engraving", 0)``); the command turn does the setup and the
    prompt's work only, as in C.

    Named skips inside (the module docstring carries the spans):
    ``altar_wrath`` (1022), ``disturb_grave`` (1034), ``learnwand``
    (1061 -- the discovery rides the DiscoveryEvent), ``rloc_engr``
    (1066 -- the teleport-warded engraving move), the ``check_unpaid``
    (799) and ``zapnodir`` (598) halves, and the occupation's
    ``splitobj`` stack split (1370)."""
    from .occupation import start_occupation
    from .throw import surface  # local import: throw is the owner

    hero = world.actors[hero_id]
    # C 970-971: the u_can_engrave gate (ECMD_FAIL, no turn)
    refusal = u_can_engrave(world)
    if refusal is not None:
        return [refusal], False
    de = _DoengraveCtx()
    _ctx_init(world, hero_id, de)
    # C 983-987: the getobj answer (None = ECMD_CANCEL, no turn)
    if stylus_id is None:
        return [], False
    hands = stylus_id == HANDS_SYM
    if hands:
        otmp: Optional[Item] = None
    else:
        otmp = world.items.get(stylus_id)
        if otmp is None or otmp.carrier != hero_id:
            # C: getobj only answers with a carried object or the hands
            return [], False
    de.otmp = otmp
    # C 989-994: the writer string (the finger's "your fingertip")
    if otmp is None:
        de.writer = "your " + _fingertip(world, hero)
    else:
        de.writer = _yname(hero, otmp)
    # C 999-1002: the tied-up-hands refusal (ECMD_OK, no turn)
    uwep = which_armor(world, hero, W_WEP)
    if (
        not freehand(world)
        and otmp is not None
        and otmp is not uwep
        and not otmp.owornmask
    ):
        return (
            [
                MessageEvent(
                    f"You have no free {_hand_name(world, hero)} to write with!"
                )
            ],
            False,
        )
    # C 1004-1008: the jello arm (ECMD_OK, no turn)
    if de.jello:
        stuck = you(hero).ustuck
        holder = world.actors.get(stuck) if stuck is not None else None
        return (
            [
                MessageEvent(f"You tickle {_mon_nam(holder)} with {de.writer}."),
                MessageEvent("Your message dissolves..."),
            ],
            False,
        )
    # C 1009-1018: the can_reach_floor gate
    initial_msg_given = False
    events: List[Event] = []
    if not can_reach_floor(world, True):
        if otmp is None or int(otmp.oclass) != int(ObjClass.WAND):
            return [cant_reach_floor(world, hero.pos, False, True, False)], False
        events.append(
            MessageEvent(
                "You gesture, with your wand, towards the "
                f"{surface(world, hero.pos)} below you."
            )
        )
        initial_msg_given = True
    # C 1019-1024: the altar arm (ECMD_OK, no turn; altar_wrath is the
    # standing named skip)
    tile = world.map.tile_at(hero.pos)
    if tile.typ == TerrainType.ALTAR:
        if not initial_msg_given:
            events.append(
                MessageEvent(f"You make a motion towards the altar with {de.writer}.")
            )
        # SKIP: engrave.c 1022 -- needs prayer -- altar_wrath
        return events, False
    # C 1025-1037: the grave arm (ECMD_OK, no turn; disturb_grave is
    # the standing named divergence)
    if tile.typ == TerrainType.GRAVE:
        if hands:
            events.append(
                MessageEvent(
                    "You would only make a small smudge on the "
                    f"{surface(world, hero.pos)}."
                )
            )
            return events, False
        # SKIP: engrave.c 1030-1036 -- needs grave -- disturb_grave
        return events, False
    # C 1040-1041: the tool-suffix ladder
    sfx_events, ok = _sfx_item(world, hero_id, de, rng)
    events += sfx_events
    if not ok:
        return events, de.time
    # C 1043-1053: the grave type arm (a headstone, or a non-carved
    # text that cannot be wiped)
    if tile.typ == TerrainType.GRAVE:
        if de.type == E_ENGRAVE or de.type == 0:
            de.type = E_HEADSTONE
        else:
            de.type = E_DUST
            de.dengr = False
            de.teleengr = False
            de.buf = ""
    # C 1060-1064: the identification arm (learnwand is the standing
    # named skip; the discovery rides the DiscoveryEvent)
    if de.doknown and otmp is not None:
        process_events(
            world,
            [
                DiscoveryEvent(
                    otyp=int(otmp.otyp),
                    item_id=otmp.id,
                    mark_known=True,
                    mark_encountered=True,
                )
            ],
            rng,
        )
        if type_name_known(world, int(otmp.otyp)):
            more_experienced(world, 0, 10)
    # C 1065-1079: the teleengr arm (rloc_engr is the standing named
    # skip; the old engraving is simply cleared)
    if de.teleengr:
        del_engr_at(world.map, hero.pos[0], hero.pos[1])
        de.oep = None
        de.disprefresh = True
    # C 1080-1092: the dengr arm
    if de.dengr:
        del_engr_at(world.map, hero.pos[0], hero.pos[1])
        de.oep = None
        de.disprefresh = True
    # C 1094-1108: the buf arm (the poly / random text made here)
    if de.buf:
        make_engr_at(world.map, hero.pos[0], hero.pos[1], de.buf, de.type)
        if not is_blind(hero):
            events.append(MessageEvent(f'The engraving now reads: "{de.buf}".'))
            de.disprefresh = True
        de.ptext = False
    # C 1109-1119: the wand-to-dust arm
    if de.zapwand and de.otmp is not None and de.otmp.spe < 0:
        from .objnam import The, xname

        events.append(
            MessageEvent(
                f"{The(xname(world, de.otmp))} "
                f'{"" if is_blind(hero) else "glows violently, then "}turns to dust.'
            )
        )
        if tile.typ != TerrainType.GRAVE:
            events.append(
                MessageEvent(
                    "You are not going to get anywhere trying to write in the "
                    f"{'frost' if de.frosted else 'dust'} with your dust."
                )
            )
        useup(world, hero_id, de.otmp)
        de.otmp = None
        de.ptext = False
    # C 1121-1127: the early exit for the implements that do not prompt
    if not de.ptext:
        if (
            de.otmp is not None
            and int(de.otmp.oclass) == int(ObjClass.WAND)
            and not can_reach_floor(world, True)
        ):
            events.append(cant_reach_floor(world, hero.pos, False, True, True))
        de.time = True
        return events, True
    # C 1132-1190: the add / overwrite ladder over the current engraving
    if de.oep is not None:
        c = "n"
        if de.type == E_HEADSTONE:
            c = "y"
        elif de.type == de.oep.type and (
            not is_blind(hero) or de.oep.type in (E_BURN, E_ENGRAVE)
        ):
            # C 1142-1148: the yn_function (the front-end asked it)
            if confirm is None:
                # C's 'q': Never mind (ECMD_OK, no turn)
                return events + [MessageEvent("Never mind.")], False
            c = "y" if confirm else "n"
        if c == "n" or is_blind(hero):
            if de.oep.type in (E_DUST, E_ENGR_BLOOD, E_MARK):
                if not is_blind(hero):
                    events.append(
                        MessageEvent(
                            "You wipe out the message that was "
                            + (
                                "written in the frost"
                                if de.oep.type == E_DUST and de.frosted
                                else (
                                    "written in the dust"
                                    if de.oep.type == E_DUST
                                    else (
                                        "scrawled in blood"
                                        if de.oep.type == E_ENGR_BLOOD
                                        else "written"
                                    )
                                )
                            )
                            + " here."
                        )
                    )
                    del_engr_at(world.map, hero.pos[0], hero.pos[1])
                    de.oep = None
                    de.disprefresh = True
                else:
                    # C 1167-1168: defer the deletion until the
                    # engraving is known to happen
                    de.eow = True
            elif de.type in (E_DUST, E_MARK, E_ENGR_BLOOD):
                events.append(
                    MessageEvent(
                        "You cannot wipe out the message that is "
                        + (
                            "melted into"
                            if de.oep.type == E_BURN and de.frosted
                            else (
                                "burned into"
                                if de.oep.type == E_BURN
                                else "engraved in"
                            )
                        )
                        + f" the {surface(world, hero.pos)} here."
                    )
                )
                de.time = True
                return events, True
            elif de.type != de.oep.type or c == "n":
                if not is_blind(hero) or can_reach_floor(world, True):
                    events.append(
                        MessageEvent("You will overwrite the current message.")
                    )
                de.eow = True
        elif len(de.oep.text) >= BUFSZ - 1:
            # C 1184-1189: the append room check -- the `else` of the
            # `c == 'n' || Blind` block (a 'y' append over a
            # BUFSZ - 1-or-longer engraving has no room)
            events.append(MessageEvent("There is no room to add anything else here."))
            de.time = True
            return events, True
    # C 1192-1206: the verb + the "You ... the ... with ..." line
    de.eloc = surface(world, hero.pos)
    de.adding = de.oep is not None and not de.eow
    _ctx_verb(de)
    if not hands and de.otmp is not None:
        prefix = "1 of " if de.type == E_ENGRAVE and de.otmp.quan > 1 else ""
        events.append(
            MessageEvent(
                f"You {de.everb} the {de.eloc} with {prefix}{doname(hero, de.otmp)}."
            )
        )
    else:
        events.append(
            MessageEvent(
                f"You {de.everb} the {de.eloc} with your {_fingertip(world, hero)}."
            )
        )
    # C 1209-1232: the getlin answer (the front-end asked it; None / ""
    # is C's getlin cancel, ECMD_TIME)
    if text is None or not text.strip():
        _getlin_cancel(events, de, hero)
        return events, True
    ebuf = mungspaces(text)
    if not ebuf:
        _getlin_cancel(events, de, hero)
        return events, True
    # C 1216-1232: the length check (an all-space line is C's len == 0)
    de.len = sum(1 for ch in ebuf if ch != " ")
    if de.len == 0:
        _getlin_cancel(events, de, hero)
        return events, True
    # C 1235-1238: the literate conduct (C's `!u.uconduct.literate++`
    # split: the == 0 test logs, then the counter increments)
    if de.len != 1 or ("x" not in ebuf and "X" not in ebuf):
        if you(hero).uconduct.literate == 0:
            world.conduct_log.append(f'became literate by engraving "{ebuf}"')
        you(hero).uconduct.literate += 1
    # C 1242-1250: the mix-up lottery (the draws are C's order)
    chars = list(ebuf)
    for idx, ch in enumerate(chars):
        if ch == " ":
            continue
        mixed = False
        if (de.type == E_DUST or de.type == E_ENGR_BLOOD) and not _rn2(rng, 25):
            mixed = True
        elif is_blind(hero) and not _rn2(rng, 11):
            mixed = True
        elif hero.confused > 0 and not _rn2(rng, 7):
            mixed = True
        elif hero.stunned > 0 and not _rn2(rng, 4):
            mixed = True
        elif is_hallucinating(hero) and not _rn2(rng, 2):
            mixed = True
        if mixed:
            chars[idx] = chr(32 + rng.randint(1, 94))
    ebuf = "".join(chars)
    # C 1253-1257: the eow overwrite
    if de.eow:
        del_engr_at(world.map, hero.pos[0], hero.pos[1])
        de.oep = None
        de.disprefresh = True
    # C 1259-1266: the occupation (the engraving runs from here)
    start_occupation(
        world,
        _engrave_occupation(world, hero_id, stylus_id, ebuf, de.type, hero.pos),
        "engraving",
    )
    # C 1268-1269: the post-engraving text
    if de.post_engr_text:
        events.append(MessageEvent(de.post_engr_text))
    # C 1270-1275: the blindness tail (flashburn owns the same line +
    # the resists_blnd gate; a local import breaks the zap -> engrave
    # cycle)
    if de.doblind:
        from .zap import flashburn  # local import: zap imports engrave

        events += flashburn(world, rng.randint(1, 50))
    # C 1279-1285: the exit
    if de.disprefresh:
        newsym(world, hero.pos)
    de.time = True
    return events, True
