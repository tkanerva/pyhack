"""The kick command (C: src/dokick.c, PLAN-KICK.md phase A).

`#kick` is C's answer to the locked door: `mklev.dosdoor` makes 1
secret door in 5 `D_LOCKED` (and every shop's door locked),
`cvt_sdoor_to_door` keeps the lock, and `core.doors.open_door`
answers "This door is locked." with no way past it -- so a found-but-
locked door sealed the room it guarded.  Kicking breaks it: C's
`kick_door` rolls `rnl(35) < (STR + DEX + CON) / 3` and either crashes
the door open (D_BROKEN), shatters it (STR > 18), or springs a trapped
one; and `kick_nondoor`'s SDOOR arm uncovers a secret door with the
same roll, which is how a *locked* secret door finally gets dealt with
(kick it again -- now a DOOR square -- to break it).

C provenance:

  src/dokick.c  dokick()             the '#kick' command
  src/dokick.c  kick_monster()       the monster half (reduced, below)
  src/dokick.c  kickdmg()            the kick's damage
  src/dokick.c  kick_door()          the door half (whole)
  src/dokick.c  kick_nondoor()       the terrain half (the arms the
                                     port's levels can hold)
  src/dokick.c  kick_dumb() / kick_ouch()   the two refusals-in-pain
  src/dokick.c  really_kick_object() the object half (reduced, below)

  src/dokick.c  ghitm()              the gold-catch helper (whole):
                                     the three gates + the catch arm
                                     + the verbalize ladder (the
                                     shopkeeper / priest / guard /
                                     mercenary arms).  It lives here
                                     because C's does; the throw's
                                     `throw_gold` reaches it through
                                     a LOCAL import (this module
                                     imports `throw` at module
                                     level, the reverse would cycle).

Included (the whole of the command's shape, in C's order):

  - the no-kick refusals a hero can actually meet (nolimbs / slithy /
    verysmall -- false for the human hero, kept so a polymorphed one
    would answer C's lines);
  - the monster branch: the ENCUMBRANCE-CLUMSY computation (Wave 95,
    dokick.c 225-248: over 70% of the capacity the "clumsy kick does
    no damage." lottery and the clumsy coin-flips, C's table), then
    "You kick the X.", the block roll (C's `!rn2(clumsy ? 3 : 4) &&
    (clumsy || !bigmonst) && ... && mmove >= 12` condition over the
    port's fields) with "%s blocks your %skick.", and `kickdmg`'s
    `rnd((STR + DEX + CON) / 15)` (+5 boots, HALVED when clumsy) -- a
    DamageEvent intent like every other producer;
  - the door branch, whole: the D_ISOPEN / D_BROKEN / D_NODOOR ->
    kick_dumb gate, the `rnl(35) < avrg_attrib` roll, the trapped
    door (D_NODOOR + the door-trap line), the STR > 18 shatter, the
    D_BROKEN crash-open, and the "Thwack!!" / "Whammm!!" miss;
  - kick_nondoor's arms: SDOOR (the uncover, with C's locked /
    trapped wording), SCORR, the altar and fountain lines, iron bars,
    the staircase / stone-wall arms, and the kick_dumb fallback;
  - kick_dumb / kick_ouch, including C's draw positions (see below);
  - the object branch, reduced: the pit refusal (with `find_trap`),
    the boulder -> ouch, the range (`STR / 2 - owt / 40`), "Thump!"
    and the hurt-foot follow-up, the one-off `splitobj`, the
    `bhit(KICKED_WEAPON)` flight (the walker's reserved call type),
    the `thitmonst` hand-off, and the throw landing chain
    (flooreffects -> place_object -> stackobj).

STUBs / named skips (each with its C span; none is silent):

  - the no_kick guards that need state the port does not have: the
    steed query, `Wounded_legs`, `near_capacity() > SLT_ENCUMBER`
    (no encumbrance -- PLAN-INVENT D), `S_LIZARD`, `u.uinwater`,
    `u.utrap` and the boulder-on-your-square check (dokick.c 940-985).
    C's ECMD_FAIL (no turn for a refused kick) has no port
    counterpart either; every refusal here is unreachable for the
    human hero, and the house rule spends the turn on them.
  - `u.uswallow` (dokick.c 998-1012) and the pit-side kick
    (1013-1016): nothing swallows the hero, and the port's `stuck`
    counter does not record *which* trap held him, so C's
    TT_PIT-vs-TT_WEB switch has no state to read.
  - the Levitation arms (the kick_ouch-on-levitation, the bracing
    check, the wild-miss-vs-verysmall, the recoil hurtle): no
    levitation intrinsic yet.
  - `martial()` everywhere (kicking boots' skill bonus, the reel
    back, the +rnd(3) range): no martial-arts skill; the port's
    `martial()` is C's false.
  - `kick_monster`'s `setmangry` (anger bookkeeping -- the same
    named skip as the throw wave's), the hidden-monster reveal
    (`mundetected` / `M_AP_TYPE`), the `Upolyd && AT_KICK` attack
    loop (no polymorph), the encumbrance clumsy computation
    (`inv_weight()` vs `weight_cap()`), `Fumbling`, the bulky-armour
    clumsy check, `seemimic` / `check_caitiff` / `abuse_dog` /
    `monflee` (no mimic, no alignment record -- the pet state itself
    landed with Wave 68), the
    `exercise(A_DEX)` calls (no attribute exercise -- PLAN-
    EXPERIENCE), `passive()` counterattacks, and the evasion half
    of the block check (`maybe_mnexto`): the port's monsters do not
    move on a kick (no `mmove()`), so C's "jumps aside" branch
    resolves as its own no-free-square case -- the kick lands.
    The Fumbling / bulky-armour clumsy arms of dokick.c 250-254 stay
    named (no Fumbling state, no `oc_bulky` read -- the Wave-95
    encumbrance clumsy computation itself is LANDED).
  - `kickdmg`'s shade immunity, `special_dmgval` (no artifacts),
    the kicking boots' `spe` bonus IS kept (the boots row exists),
    `u.udaminc` (no increase-damage rings).
  - `really_kick_object`'s statue-trap arm, the Fumbling miss, the
    barefoot-corpse petrification, the gold scatter CALL SITE (the
    `isgold ? ghitm(...) : thitmonst(...)` arm of dokick.c 747 -- no
    generated floor holds a coin today, and the kick path's gold is
    the same `ghitm` the throw reads; the helper itself is ported
    below and reached through `throw.throw_gold`'s hand-off), the
    box-break-open, `hero_breaks`
    (no breakage -- the throw wave's phase F), the ice / greased
    slide, the Mjollnir immovability, the shopkeeper catch and the
    whole `costly` / billing half (shop goods keep their bill), the
    "comes loose" branch for an object on a blocked square (the
    port's generators never place one there), `snuff_candle`,
    `impact_disturbs_zombies`, and the in-flight breakage
    (`!gk.kickedobj` -- the port's walker never destroys).
  - `kick_nondoor`'s throne / grave / tree / sink arms: their C
    outcomes need systems that are not ported (the luck-looted
    throne and `fall_through`, grave disturbance, tree fruit and
    killer bees, sink puddings and the amorous demon), so a kick at
    one of them resolves as `kick_ouch` -- C's commonest branch
    outcome and the safe one.  The altar arm keeps C's line and
    its 1-in-3 follow-up with `altar_wrath` named (the prayer
    system is not ported -- `core.priest` refuses too); the
    fountain keeps its line and 1-in-3 with the wet-boots half
    named.
  - `wake_nearby(FALSE)` and `u_wipe_engr(2)` (dokick.c 1046-1047):
    no wake-radius helper and kicking does not un-write engravings
    in the port.
  - `feel_location` / `feel_newsym` / `newsym`: the port has no
    felt-vs-seen map (the same named skip as `core.detect`'s).

Simplifications (documented, not bugs):

  - **the rng is duck-typed** (`_rnl` / `_rnd` draw through
    `randint`, exactly as `core.detect._rnl` does): the pinned demo
    cave runs on `random.Random`, which has no `rn2` / `rnd` / `rnl`,
    and `#kick` can run on the demo map (its walls are kickable).
    For `core.rnd.Rng` the draws ARE C's (`randint(0, n - 1)` is
    `rn2(n)`; `randint(1, n)` is `rnd(n)`).
  - **the draws stay at C's call sites even where the outcome is a
    named skip** -- `kick_ouch`'s 1-in-3 wounded-legs roll is drawn
    in C's position although the wound itself has no port state --
    so a seeded kick consumes C's stream and the day `set_wounded_legs`
    lands, only the effect changes.
  - only the hero kicks (monsters need `mmove()`, the same named
    skip as `core.doors`).
  - the pile "top" object is the most recently placed item on the
    square (C walks its `objects[x][y]` chain head-first; the port's
    dict order is the insertion order, so the last is the top).
  - `ACURRSTR` / `ACURR(A_DEX)` / `ACURR(A_CON)` read the hero's
    flat stats, as `core.doors` does (no strength wrapping).
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .bhit import BhitType, bhit, closed_door
from .detect import find_trap
from .drop import flooreffects
from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .hacklib import is_blind
from .invent import addinv, currency, inv_weight, money_cnt, stackobj, weight_cap
from .mklev import cvt_sdoor_to_door
from .mkobj import place_object, splitobj, weight
from .mondata import (
    bigmonst,
    haseyes,
    is_mercenary,
    likes_gold,
    nohands,
    nolimbs,
    slithy,
    thick_skinned,
    verysmall,
)
from .monst_defs import (
    PM_CAPTAIN,
    PM_LIEUTENANT,
    PM_SERGEANT,
    PM_SOLDIER,
    S_EEL,
)
from .objects import OBJECTS, ObjType, W_ARMF
from .rules import current_ability
from .throw import thitmonst
from .types import (
    STAIR_DOWN,
    DamageType,
    DoorMask,
    Item,
    Monster,
    Pos,
    TerrainType,
    Trap,
    TrapType,
    World,
    is_door,
    is_obstructed,
    is_pool,
    is_stwall,
    you,
)
from .vision import recalc_block_point, unblock_point

__all__ = ["dokick", "ghitm", "kick_dumb", "kick_monster", "kick_ouch"]


def _rnl(rng, n: int) -> int:
    """C: rnl(n) for the port's luckless hero -- exactly ``rn2(n)``.

    The duck-typed draw of `core.detect._rnl` (the demo cave's
    ``random.Random`` has no C rng family; ``Rng.randint(0, n - 1)``
    IS ``rn2(n)``), so a generated level draws what C draws.
    """
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C: rnd(n) -- 1..n (``Rng.rnd`` / ``random.Random.randint(1, n)``
    agree; the demo cave can kick too)."""
    return rng.randint(1, n)


def _worn_boots(hero: Monster) -> Optional[Item]:
    """C: ``uarmf`` -- the worn boots (the W_ARMF slot), or None."""
    for item in hero.inventory:
        if item.owornmask & W_ARMF:
            return item
    return None


def _kicking_boots(hero: Monster) -> Optional[Item]:
    """C: ``uarmf && uarmf->otyp == KICKING_BOOTS`` -- the martial()
    half that is really about the boots (the skill itself is out)."""
    boots = _worn_boots(hero)
    if boots is not None and boots.otyp == ObjType.KICKING_BOOTS.value:
        return boots
    return None


def _trap_at(world: World, pos: Pos) -> Optional[Trap]:
    """C: t_at -- the trap on this level at `pos` (the same query
    `core.detect` keeps for the search)."""
    for trap in world.traps.values():
        if trap.pos == pos and trap.lev == world.lev:
            return trap
    return None


def _floor_item_at(world: World, pos: Pos) -> Optional[Item]:
    """C: ``svl.level.objects[x][y]`` -- the top of the floor pile.
    The port's pile is the dict's insertion order, so the most
    recently placed item on the square is the top."""
    top: Optional[Item] = None
    for item in world.items_at(pos):
        if item.carrier is None:
            top = item
    return top


# ============================================================
# The two refusals-in-pain
# ============================================================


def kick_dumb(world: World, rng) -> List[Event]:
    """C: dokick.c#kick_dumb -- kicking at empty space (or an open /
    broken door, or a down ladder).

    C: ``martial() || ACURR(A_DEX) >= 16 || rn2(3)`` -> "You kick at
    empty space.", else "Dumb move!  You strain a muscle." with
    ``set_wounded_legs`` -- the wound is a named skip (no state), but
    the roll stays in C's position so the stream matches.
    """
    hero = world.hero
    # exercise(A_DEX, FALSE): named skip (no attribute exercise)
    if you(hero).udex >= 16 or _rnl(rng, 3):
        return [MessageEvent("You kick at empty space.")]
    # set_wounded_legs: named skip -- the draw above IS C's, the
    # effect is not ported
    return [MessageEvent("Dumb move!  You strain a muscle.")]


def kick_ouch(world: World, rng) -> List[Event]:
    """C: dokick.c#kick_ouch -- kicking something hard: "Ouch!  That
    hurts!" and ``rnd(ACURR(A_CON) > 15 ? 3 : 5)`` self-damage.

    The 1-in-3 ``set_wounded_legs`` roll is drawn in C's position
    although the wound has no port state (the module docstring's
    draw-position rule); `wake_nearto`, the drawbridge and the
    `feel_location` arms are named skips.  The damage is a
    DamageEvent intent -- step runs it through `rules.process_events`
    (the producer pattern), never a direct hp write.
    """
    hero = world.hero
    events: List[Event] = [MessageEvent("Ouch!  That hurts!")]
    # exercise(A_DEX/A_STR): named skips; wake_nearto: named skip
    if not _rnl(rng, 3):
        # set_wounded_legs(RIGHT_SIDE, 5 + rnd(5)): named skip -- the
        # draw stays at C's call site (the module docstring)
        pass
    dmg = _rnd(rng, 3 if you(hero).ucon > 15 else 5)
    events.append(
        DamageEvent(
            target=hero.id,
            amount=dmg,
            damage_type=DamageType.MELEE,
            source="kick",
        )
    )
    # the Levitation hurtle: named skip (no levitation)
    return events


# ============================================================
# The monster half
# ============================================================


def _can_block(mon: Monster, clumsy: bool = False) -> bool:
    """C: kick_monster's block condition after the `!rn2(clumsy ? 3 :
    4)` draw -- ``(clumsy || !bigmonst) && mcansee && !mtrapped && !thick_skinned
    && mlet != S_EEL && haseyes && mcanmove && !mstun && !mconf
    && !msleeping && mmove >= 12`` (dokick.c 268-275).

    the clumsy disjunct (C 257's `clumsy || !bigmonst` -- a clumsy
    hero's kick blocks even a BIG monster) is the `clumsy` parameter
    `kick_monster` computes; `mtrapped` / `mstun` have no port state
    (named), and C's `mcansee` / `mcanmove` read the port's `blind` /
    `stuck` counters -- the closest the flat Monster has.  A flat-stat
    monster (``mdata is None``) has no PerMonst row for C's condition
    to read, so the block check does not run for it (named skip).
    """
    mdata = mon.mdata
    if mdata is None:
        return False
    return (
        clumsy
        or not bigmonst(mdata)
        and mon.blind == 0
        and not thick_skinned(mdata)
        and mdata.mlet != S_EEL
        and haseyes(mdata)
        and mon.stuck == 0
        and mon.confused == 0
        and mon.sleeping <= 0
        and mdata.mmove >= 12
    )


def kickdmg(world: World, mon: Monster, rng, clumsy: bool = False) -> List[Event]:
    """C: dokick.c#kickdmg -- the kick's damage, as a DamageEvent
    intent (the uhitm / mhitu producer pattern; step applies it).

    C: ``dmg = (ACURRSTR + ACURR(A_DEX) + ACURR(A_CON)) / 15`` (+5
    for kicking boots, HALVED when clumsy -- C 45-46's `dmg /= 2`,
    the `clumsy` parameter `kick_monster` computes; the default False
    keeps the world-free direct-call shape), zeroed for a
    thick-skinned monster, rolled ``rnd(dmg)`` only when positive,
    plus the boots' `spe`; the shade / `special_dmgval` /
    `udaminc` / `passive` / martial-reel arms are named skips (the
    module docstring).
    """
    hero = world.hero
    dmg = (you(hero).ustr + you(hero).udex + you(hero).ucon) // 15
    boots = _kicking_boots(hero)
    if boots is not None:
        dmg += 5
    # C 45-46: excessive wt affects dex, so it affects dmg
    if clumsy:
        dmg //= 2
    if mon.mdata is not None and thick_skinned(mon.mdata):
        dmg = 0
    # shade immunity / seemimic / check_caitiff / abuse_dog /
    # monflee: named skips (the module docstring)
    events: List[Event] = []
    if dmg > 0:
        dmg = _rnd(rng, dmg)
        # the martial bonus and exercise(A_DEX): named skips
    if boots is not None:
        dmg += boots.spe  # C: uarmf->spe (blessed / silver boots)
    # u.udaminc: named skip (no increase-damage rings)
    if dmg > 0:
        events.append(
            DamageEvent(
                target=mon.id,
                amount=dmg,
                damage_type=DamageType.MELEE,
                source=hero.id,
            )
        )
    # the martial reel-back and passive() counterattack: named skips
    return events


def _encumbrance_clumsy(world: World, mon: Monster, rng) -> Tuple[bool, List[Event]]:
    """C: dokick.c 225-248 -- the encumbrance clumsy computation
    (Wave 95, SKIP_AUDIT §1 #5).

    C's comment's table, verbatim::

        At this % of carrycap | Chance of no damage | clumsiness
                     [70%-80%) |        1/4        |     1/3
                     [80%-90%) |        1/3        |     1/2
                    [90%-100%) |        1/2        |      1

    C's `i = -inv_weight()` / `j = weight_cap()` read the port's
    invent group (the same negative-below-cap convention).  The band
    gate `i < j * 3 / 10` is C's 70% line; the no-damage lottery is
    `(i < j / 10) ? 2 : (i < j / 5) ? 3 : 4`; the clumsy coin is
    `i < j / 10 ? TRUE : !rn2((i < j / 5) ? 2 : 3)`.

    Returns `(clumsy, events)`: the no-damage line (a C `return` --
    the kick is spent, no damage) rides `events` and the caller stops.
    The `martial()` rescue (`goto doit`) is C's false (the standing
    named skip), so the line stands as C's.
    """
    i = -inv_weight(world.hero)
    j = weight_cap(world.hero)
    if i < (j * 3) // 10:
        # C 237: the no-damage lottery -- a WIN (die 0) spends the
        # kick with C's line and its return; the martial() rescue
        # (`goto doit`, 238-239) is C's false (the standing named
        # skip), so the line stands
        if not _rnl(rng, (2 if i < j // 10 else 3 if i < j // 5 else 4)):
            return False, [MessageEvent("Your clumsy kick does no damage.")]
        # (void) passive(mon, uarmf, FALSE, 1, AT_KICK, FALSE): named
        # skip (the module docstring)
        # C 244-247: the clumsy coin -- the lowest band is ALWAYS
        # clumsy (no die); the others flip
        if i < j // 10:
            return True, []
        return not _rnl(rng, 2 if i < j // 5 else 3), []
    return False, []


def kick_monster(world: World, mon: Monster, rng) -> List[Event]:
    """C: dokick.c#kick_monster, reduced (the named skips are in the
    module docstring): the encumbrance clumsy computation (Wave 95),
    "You kick the X.", the block roll, and the damage.

    C's clumsy computation (225-248) runs BEFORE the "You kick" line
    -- its no-damage return spends the kick with NO line at all -- so
    the port's order is the clumsy block, then the line.  C's block
    draw is the LEFTMOST term of its `if` (``!rn2(clumsy ? 3 : 4) &&
    ...``), so it happens for every kick that reaches the check --
    even one that cannot block.  The evasion half (`maybe_mnexto`) is
    a named skip: the port's monsters do not move on a kick, so C's
    "jumps aside" resolves as its own no-free-square case and the kick
    lands.
    """
    clumsy, events = _encumbrance_clumsy(world, mon, rng)
    if events:
        # C 240-242: "clumsy kick does no damage." -- the kick is
        # spent (no damage line follows)
        return events
    # setmangry / the Levitation wild miss / the hidden reveal / the
    # Upolyd AT_KICK loop / the Fumbling / bulky-armour clumsy arms:
    # named skips
    events.append(MessageEvent(f"You kick the {mon.name}."))
    if mon.mdata is not None:
        # C: the draw is unconditional at this position (leftmost &&);
        # the modulus is clumsy's (C's `rn2(clumsy ? 3 : 4)`)
        if not _rnl(rng, 3 if clumsy else 4) and _can_block(mon, clumsy):
            if not nohands(mon.mdata) and not _rnl(rng, 3):
                # C 262-264: "%s blocks your %skick." with the
                # clumsy-word prefix (C's own string)
                events.append(
                    MessageEvent(
                        f"{mon.name} blocks your "
                        + ("clumsy " if clumsy else "")
                        + "kick."
                    )
                )
                return events
            # maybe_mnexto: named skip -- the kick lands (above)
    events += kickdmg(world, mon, rng, clumsy)
    return events


# ============================================================
# The object half
# ============================================================


def _kick_object(
    world: World, hero: Monster, pos: Pos, dx: int, dy: int, rng
) -> List[Event]:
    """C: dokick.c#really_kick_object, reduced (the named skips are
    in the module docstring): the pit refusal, the boulder ouch, the
    range, "Thump!", the one-off split, the KICKED_WEAPON flight and
    the throw landing chain.

    Returns C's res: True is "the kick did something" (dokick returns
    ECMD_TIME), False is "the hero hurt his foot" (dokick calls
    kick_ouch with the object's name).
    """
    item = _floor_item_at(world, pos)
    assert item is not None  # the caller checked OBJ_AT
    # C: boulders (and the ball / chain, which the port does not
    # have) are not kickable -- res 0, dokick's kick_ouch, and NONE
    # of the messages below (the Norep comes later in C too)
    if item.otyp == ObjType.BOULDER.value:
        return kick_ouch(world, rng)

    trap = _trap_at(world, pos)
    if trap is not None and trap.trap_type in (TrapType.PIT, TrapType.SPIKED_PIT):
        # C: is_pit && !Passes_walls (the WEB arm needs a web, which
        # no generator makes; the STATUE_TRAP arm is named)
        if not trap.seen:
            return find_trap(world, trap) + [
                MessageEvent("You can't kick something that's in a pit!")
            ]
        return [MessageEvent("You can't kick something that's in a pit!")]
    # Fumbling / the barefoot-corpse petrification / the gold
    # scatter: named skips

    # C: the range of ONE item of a stack (the weight is computed
    # with quan pinned to 1, exactly as C does it)
    k_owt = item.owt
    if item.quan > 1:
        save = item.quan
        item.quan = 1
        k_owt = weight(world, item)
        item.quan = save
    kick_range = you(hero).ustr // 2 - k_owt // 40
    # the martial rnd(3), the pool / air-level adjustments (the pool
    # arm is unreachable once the splash check above has run -- it
    # only fires for a hero IN the water), the ice / greased slide
    # and the Mjollnir immovability: named skips

    # C: a destination that is not ZAP_POS, or a closed door, caps
    # the range at 1 (the object cannot move)
    tx, ty = pos[0] + dx, pos[1] + dy
    if (
        not world.map.in_bounds((tx, ty))
        or is_obstructed(world.map.tile_at((tx, ty)).typ)
        or closed_door(world, (tx, ty))
    ):
        kick_range = 1
    # the shopkeeper / costly billing: named skips

    events: List[Event] = [MessageEvent(f"You kick the {item.name}.")]
    # C's IS_OBSTRUCTED(x, y) / closed_door(x, y) "comes loose"
    # branch: named skip -- the port's generators never place an
    # object on a blocked square
    # the box-break-open and hero_breaks arms: named skips (no
    # breakage -- the throw wave's phase F)

    if kick_range < 2:
        # C: "Thump!" and `return (!rn2(3) || martial())` -- a 1-in-3
        # res (done), else res 0 and dokick's kick_ouch
        events.append(MessageEvent("Thump!"))
        if _rnl(rng, 3):
            return events + kick_ouch(world, rng)
        return events

    if item.quan > 1:
        item = splitobj(world, item, 1)  # C: splitobj(obj, 1L)
        # the gold scatter: named skip

    flight = bhit(world, hero.pos, (dx, dy), kick_range, BhitType.KICKED_WEAPON)
    # C: `if (!gk.kickedobj) return 1;` -- the object broke in
    # flight: named skip (the port's walker never destroys)
    if flight.target is not None:
        # C: thitmonst(mon, gk.kickedobj) -- the same hand-off the
        # throw uses (the shopkeeper-catch arm is named)
        hit_events, gone = thitmonst(world, hero, flight.target, item, rng)
        events += hit_events
        if gone:
            return events
    # C: the OBJ_MIGRATING / costly landings: named skips; the
    # landing is the throw chain's (flooreffects -> place_object ->
    # stackobj)
    x, y = flight.pos
    if flooreffects(world, item, x, y, "fall"):
        return events
    place_object(world, item, (x, y), world.lev, rng)
    stackobj(world, item)  # the floor pile may absorb it
    return events


# ============================================================
# The gold catch (C: ghitm, dokick.c 294-407; PLAN-THROW.md
# phase H item 2 -- the throw's hand-off, reached through a local
# import because this module imports throw at module level)
# ============================================================

# C: the mercenary bribe ladder (dokick.c 370-377), PM -> goldreqd
_MERC_GOLDREQD = {
    PM_SOLDIER: 100,
    PM_SERGEANT: 250,
    PM_LIEUTENANT: 500,
    PM_CAPTAIN: 750,
}


def ghitm(world: World, mon: Monster, gold: Item, rng) -> Tuple[bool, List[Event]]:
    """C: ghitm (dokick.c 294-407): a monster that a thrown or kicked
    gold pile hit -- the three gates and the catch arm.  Returns
    C's ``(caught, events)``: the caller must NOT touch ``gold``
    afterwards when caught (``mpickobj`` may have merged it away --
    C nulls its own pointer, "obj has been freed").

    C's arms, in C's order:

    - not a gold-lover (``likes_gold`` / shopkeeper / priest / guard /
      mercenary) -> ``wakeup(mtmp, TRUE)`` -- a FORCED wake, NOT
      tmiss's ``rn2(3)``: the sleep counter clears through the wake
      StatusEvent (C's anger / growl / mavenge bookkeeping is the
      module's named skip), then C's ``miss(xname(gold), mtmp)`` --
      draw-free, "The gold piece misses the goblin."; return FALSE;
    - ``!mcanmove`` (the port's stand-in: ``stuck > 0``): "The gold
      piece harmlessly hits the goblin." when the hero can see the
      monster; return FALSE (the gold keeps flying);
    - the catch: ``value = quan * oc_cost`` (the gold piece's cost is
      1, so the value IS the count); clear sleeping; the 1-in-4
      ``setmangry`` die is SPENT even though anger is a named skip
      (C draws it before the check, ``!isgd && !rn2(4)``); the catch
      line; ``mpickobj`` -- the port's ``addinv`` (the merge walk may
      absorb the pile); then the verbalize ladder.

    The named skips inside the span: the ``isgd`` arm (no guard
    extra / no alignment), C's ``finish_meating`` (no eating), the
    ``SetVoice`` calls (no mname voice), C's ``cansee(mx, my)``
    reading the MONSTER's own square (the port's ``m_can_see`` on the
    monster's own position is C's ``clear_path`` to itself -- True
    while not blind, which is C's answer), the ``mhis`` / ``mher``
    possessive of the shopkeeper line (the port reads
    ``Monster.female`` directly), C's ``u.ulevel`` / ``ACURR(A_CHA)``
    bribe arithmetic (the port reads the hero's level and computed
    charisma), and the ``flags.female`` "lady" / "buddy" pick of the
    mercenary tip line (C's ``flags.female`` is the HERO's, a port
    field that does not exist -- the port always says "buddy").
    """
    events: List[Event] = []
    mdata = mon.mdata
    if mdata is not None and (
        not likes_gold(mdata)
        and not mon.isshk
        and not mon.ispriest
        and not is_mercenary(mdata)
    ):
        # C 299-301 + 404-406: wakeup(mtmp, TRUE) -- the FORCED wake
        # (the anger / growl bookkeeping a named skip), then miss():
        # C's zap.c 3585-3590 is draw-free
        events.append(StatusEvent(target=mon.id, effect="wake", duration=0))
        events.append(MessageEvent(f"The {gold.name} misses the {mon.name}."))
        return False, events
    if mon.stuck > 0:
        # C 302-308: !mcanmove -- too light to do real damage; C's
        # canseemon gate reads the HERO's sight of the monster.  The
        # port's no-vision-gating rule (the mthrowu precedent): a bare
        # test world has no vision matrix, so the gate reduces to the
        # HERO's own blindness -- the line is spoken unless the hero
        # cannot see at all
        if not is_blind(world.hero):
            events.append(
                MessageEvent(f"The {gold.name} harmlessly hits the {mon.name}.")
            )
        return False, events
    # C 309-402: the catch
    was_sleeping = mon.sleeping > 0
    value = gold.quan * int(OBJECTS[gold.otyp].cost)
    mon.sleeping = 0  # C 313: end indeterminate sleep
    # C 316: finish_meating -- named skip (no eating)
    # C 317-318: `if (!mtmp->isgd && !rn2(4)) setmangry(mtmp, TRUE)`
    # -- the die is SPENT even though anger is a named skip (the
    # isgd term is named out with the guard arm)
    _rnl(rng, 4)
    if not is_blind(world.hero):
        # C 320-322: cansee(mtmp->mx, mtmp->my) -- the monster's own
        # square; the port's canseemon stand-in (the hero's sight of
        # the monster) answers C's cansee here
        events.append(
            MessageEvent(
                f"{mon.name} "
                + ("awakens and " if was_sleeping else "")
                + "catches the gold."
            )
        )
    addinv(world, mon.id, gold)  # C 323: mpickobj -- the merge walk
    # may absorb the pile; gold is freed from here on
    if mon.isshk:
        events += _ghitm_shk(world, mon, value)
    elif mon.ispriest:
        events.append(_verbalize(mon, "Thank you for your contribution."))
    elif mdata is not None and is_mercenary(mdata):
        events += _ghitm_merc(world, mon, mdata, value, rng)
    # C 352-365: the isgd arm -- named skip (no guard extra, no
    # alignment); C 325-345 / 346-351: the shk / priest arms above
    return True, events


def _verbalize(mon: Monster, line: str) -> MessageEvent:
    """C's ``verbalize`` -- the monster speaks (the SetVoice calls
    around it are named skips; the no-pet port always has a hero to
    talk to)."""
    return MessageEvent(f'{mon.name} says "{line}"')


def _ghitm_shk(world: World, shkp: Monster, value: int) -> List[Event]:
    """C 325-345: the shopkeeper's half of the catch ladder.

    The robbed amount shrinks by the gift (never below 0) with C's
    two lines -- "The amount covers his recent losses." when the
    robbery is paid off (and ``make_happy_shk``), "The amount
    partially covers his recent losses." otherwise; with nothing
    robbed, a peaceful keeper credits the hero ("You have N zorkmids
    in credit.") and an angry one says "Thanks, scum!".  C's
    ``mhis(mtmp)`` possessive reads the keeper's gender -- the port
    has the field.
    """
    from .shk import make_happy_shk  # local import: cycle (shk -> pickup)

    eshkp = shkp.eshk
    assert eshkp is not None  # isshk implies the MM_ESHK extra
    pronoun = "her" if shkp.female else "his"
    robbed = eshkp.robbed
    if robbed:
        robbed = max(robbed - value, 0)
        events: List[Event] = [
            MessageEvent(
                f"The amount {'partially ' if robbed else ''}covers "
                f"{pronoun} recent losses."
            )
        ]
        eshkp.robbed = robbed
        if not robbed:
            events += make_happy_shk(world, shkp)
        return events
    # C 338-344: nothing robbed -- the credit / scum arms
    if shkp.mpeaceful:
        eshkp.credit += value
        return [
            MessageEvent(
                f"You have {eshkp.credit} " f"{currency(eshkp.credit)} in credit."
            )
        ]
    return [_verbalize(shkp, "Thanks, scum!")]


def _ghitm_merc(world: World, mon: Monster, mdata, value: int, rng) -> List[Event]:
    """C 366-399: the mercenary's half -- the bribe ladder.

    ``goldreqd`` is the rank's price (the four PM rows); when it is
    set and the ``rn2(3)`` gate passes, the price grows by
    ``(hero's gold + ulevel * rn2(5)) / ACURR(A_CHA)`` -- C's two
    hero reads; a gift over the price flips the mercenary peaceful.
    The lines are C's: "That's not enough, coward!" / "I don't take
    bribes from scum like you!" (the unbribable watchman -- no port
    row carries goldreqd 0) / "That should do.  Now beat it!" (the
    first peace) / "Thanks for the tip, buddy." (already peaceful;
    C reads ``flags.female`` -- the HERO's gender field -- for
    "lady"; the port has no such field and always says "buddy").
    """
    was_angry = not mon.mpeaceful
    hero = world.hero
    goldreqd = _MERC_GOLDREQD.get(int(mdata.pmidx), 0)
    if goldreqd and not _rnl(rng, 3):
        goldreqd += (
            money_cnt(hero) + you(hero).ulevel * _rnl(rng, 5)
        ) // current_ability(hero, "cha")
        if value > goldreqd:
            mon.mpeaceful = True
    if not mon.mpeaceful:
        if goldreqd:
            return [_verbalize(mon, "That's not enough, coward!")]
        return [_verbalize(mon, "I don't take bribes from scum like you!")]
    if was_angry:
        return [_verbalize(mon, "That should do.  Now beat it!")]
    return [_verbalize(mon, "Thanks for the tip, buddy.")]


# ============================================================
# The door half
# ============================================================


def _kick_door(world: World, pos: Pos, avrg: int, rng) -> List[Event]:
    """C: dokick.c#kick_door -- the door is known CLOSED or LOCKED
    (the caller gated the rest).

    C: ``rnl(35) < avrg_attrib`` breaks it -- a trapped one is
    destroyed and springs (``b_trapped("door", FOOT)``, the port's
    shorter door-trap line as `core.doors.open_door` uses), STR > 18
    shatters it to pieces (the ``!shopdoor`` guard and the shop
    damage billing are named skips), and anything else CRASHES open
    as D_BROKEN.  The miss is "Thwack!!" / "Whammm!!" on
    ``!rn2(3)`` (no Deaf in the port).  `exercise`, `feel_newsym`
    and the Levitation kick_ouch are named skips.
    """
    tile = world.map.tile_at(pos)
    mask = tile.door_mask
    # C's gate is C's exact equalities: an open / broken / doorless
    # doorway is kick_dumb's business (the caller handles those)
    hero = world.hero
    if _rnl(rng, 35) < avrg:
        events: List[Event] = []
        if mask & DoorMask.TRAPPED:
            # C: verbose-gated "You kick the door." (the port is
            # never quiet), then D_NODOOR and the trap
            events.append(MessageEvent("You kick the door."))
            tile.door_mask = DoorMask(0)  # D_NODOOR: blown away
            events.append(MessageEvent("A trap on the door goes off!"))
        elif you(hero).ustr > 18 and not _rnl(rng, 5):
            # C: the STR > 18 shatter (the !shopdoor guard is a
            # named skip -- shop billing is not ported)
            events.append(MessageEvent("As you kick the door, it shatters to pieces!"))
            tile.door_mask = DoorMask(0)
        else:
            events.append(MessageEvent("As you kick the door, it crashes open!"))
            tile.door_mask = DoorMask.BROKEN
        recalc_block_point(world, pos)  # C: vision
        return events
    # the miss: C's (Deaf || !rn2(3)) ? "Thwack" : "Whammm"
    word = "Thwack" if not _rnl(rng, 3) else "Whammm"
    return [MessageEvent(f"{word}!!")]


# ============================================================
# The terrain half
# ============================================================


def _kick_nondoor(world: World, pos: Pos, avrg: int, rng) -> List[Event]:
    """C: dokick.c#kick_nondoor -- the terrain arms.

    SDOOR / SCORR are the wave's point: the same ``rn2(30) <
    avrg_attrib`` roll as the search's, and C's wording -- a locked
    (or trapped-and-locked) secret door is UNCOVERED, not opened
    ("Your kick uncovers a secret door!"), anything else kicks open.
    The throne / grave / tree / sink arms are named skips resolving
    as kick_ouch (the module docstring); the altar and fountain keep
    their line and 1-in-3 follow-up with their special outcomes
    named; iron bars, the staircase / stone-wall arms and the
    kick_dumb fallback are whole.
    """
    tile = world.map.tile_at(pos)
    if tile.typ == TerrainType.SDOOR:
        if _rnl(rng, 30) < avrg:
            # C: the wording keys off (doormask & (D_LOCKED |
            # D_TRAPPED)) == D_LOCKED -- read BEFORE cvt (which
            # keeps the lock and adds nothing to a locked door)
            locked_only = (
                tile.door_mask & (DoorMask.LOCKED | DoorMask.TRAPPED)
            ) == DoorMask.LOCKED
            cvt_sdoor_to_door(world.map, pos)
            tile = world.map.tile_at(pos)
            if locked_only:
                events: List[Event] = [
                    MessageEvent("Crash!  Your kick uncovers a secret door!")
                ]
            else:
                events = [MessageEvent("Crash!  You kick open a secret door!")]
            # exercise(A_DEX): named skip
            if tile.door_mask & DoorMask.TRAPPED:
                tile.door_mask = DoorMask(0)  # D_NODOOR
                events.append(MessageEvent("A trap on the door goes off!"))
            elif tile.door_mask != DoorMask(0) and not (
                tile.door_mask & DoorMask.LOCKED
            ):
                tile.door_mask = DoorMask.ISOPEN
            if tile.door_mask in (DoorMask.ISOPEN, DoorMask(0)):
                unblock_point(world, pos)  # C: vision
            return events
        return kick_ouch(world, rng)
    if tile.typ == TerrainType.SCORR:
        if _rnl(rng, 30) < avrg:
            tile.typ = TerrainType.CORR
            unblock_point(world, pos)  # C: vision
            # exercise(A_DEX): named skip
            return [MessageEvent("Crash!  You kick open a secret passage!")]
        return kick_ouch(world, rng)
    if tile.typ in (
        TerrainType.THRONE,
        TerrainType.GRAVE,
        TerrainType.TREE,
        TerrainType.SINK,
    ):
        # named skips (the module docstring): C's outcomes need
        # unported systems; kick_ouch is the commonest branch result
        return kick_ouch(world, rng)
    if tile.typ == TerrainType.ALTAR:
        # C: "You kick the altar." + altar_wrath + the 1-in-3 ouch;
        # altar_wrath is named (the prayer system is not ported)
        events = [MessageEvent("You kick the altar.")]
        if not _rnl(rng, 3):
            events += kick_ouch(world, rng)
        return events
    if tile.typ == TerrainType.FOUNTAIN:
        # C: "You kick the fountain." + the 1-in-3 ouch; the wet
        # boots are named
        events = [MessageEvent("You kick the fountain.")]
        if not _rnl(rng, 3):
            events += kick_ouch(world, rng)
        return events
    if tile.typ == TerrainType.IRONBARS:
        return kick_ouch(world, rng)
    if (
        tile.typ == TerrainType.STAIRS
        or tile.typ == TerrainType.LADDER
        or is_stwall(tile.typ)
    ):
        # C: a DOWN ladder is kick_dumb (you can kick the side of a
        # down stairway nowhere); everything else here hurts
        if not is_stwall(tile.typ) and tile.stair_dir == STAIR_DOWN:
            return kick_dumb(world, rng)
        return kick_ouch(world, rng)
    return kick_dumb(world, rng)


# ============================================================
# The command
# ============================================================


def dokick(world: World, mon_id: str, dx: int, dy: int, rng) -> List[Event]:
    """C: dokick.c#dokick -- the '#kick' command, in C's order.

    A producer like `core.throw.dothrow`: the damage comes out as
    DamageEvent intents and step runs the result through
    `rules.process_events` (the uhitm / mhitu pattern).  The direction
    was asked before the command exists (C's getdir -- the front-ends
    bind `#kick` to `ui.prompts`' DIRECTION question), so C's
    ``if (!u.dx && !u.dy) return ECMD_CANCEL`` has no port path: every
    Direction delta is a unit step.

    The branch order is C's: monsters, out-of-bounds, water, objects,
    doors, terrain (dokick.c 1050-1090 -- "The next five tests should
    stay in their present order").
    """
    hero = world.actors[mon_id]
    # --- the no_kick guards (C: dokick.c 940-985) ---
    mdata = hero.mdata
    if mdata is not None:
        if nolimbs(mdata) or slithy(mdata):
            # C: ECMD_FAIL (no turn) -- unreachable for the human
            # hero; the house rule spends the turn (docstring)
            return [MessageEvent("You have no legs to kick with.")]
        if verysmall(mdata):
            return [MessageEvent("You are too small to do any kicking.")]
    # the steed / Wounded_legs / near_capacity / S_LIZARD /
    # u.uinwater / u.utrap / boulder guards: named skips (the module
    # docstring)

    # C: avrg_attrib -- the kicking boots always succeed
    boots = _kicking_boots(hero)
    avrg = (
        99
        if boots is not None
        else (you(hero).ustr + you(hero).udex + you(hero).ucon) // 3
    )

    # the u.uswallow / pit-side / Levitation-brace arms: named skips

    x, y = hero.pos[0] + dx, hero.pos[1] + dy
    pos: Pos = (x, y)

    # C: mtmp = m_at(x, y) -- maybe_kick_monster's attack_checks /
    # overexertion are named skips (no peaceful-decline prompt, no
    # encumbrance faint)
    target = world.monster_at(pos) if world.map.in_bounds(pos) else None
    if target is not None and not target.is_hero:
        # C: wake_nearby(FALSE) / u_wipe_engr(2) run before the
        # !isok test -- both named skips (the module docstring)
        return kick_monster(world, target, rng)

    if not world.map.in_bounds(pos):
        # C: gm.maploc = &gn.nowhere; kick_ouch
        return kick_ouch(world, rng)

    tile = world.map.tile_at(pos)
    if is_pool(tile.typ) or tile.typ == TerrainType.LAVAWALL:
        # C: (is_pool || LAVAWALL) ^ !!u.uinwater -- the hero is
        # never in water, so the xor is the plain test
        liquid = "lava" if tile.typ == TerrainType.LAVAWALL else "water"
        return [MessageEvent(f"You splash some {liquid} around.")]

    if _floor_item_at(world, pos) is not None:
        return _kick_object(world, hero, pos, dx, dy, rng)

    if is_door(tile.typ):
        mask = tile.door_mask
        if mask == DoorMask.ISOPEN or mask == DoorMask.BROKEN or not mask:
            # C: kick_dumb(x, y); uses a turn
            return kick_dumb(world, rng)
        return _kick_door(world, pos, avrg, rng)

    return _kick_nondoor(world, pos, avrg, rng)
