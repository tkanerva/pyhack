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
  - the polymorphed hero's KICK-attack loop (dokick.c 183-223, Wave
    134): when the hero's form carries AT_KICK attacks (`Upolyd &&
    attacktype`), the form's kicks REPLACE the encumbrance half --
    one `find_roll_to_hit` to-hit base drawn once for the whole
    volley, then per kick attack: `rnd(20)`, the hit's "You kick
    X." + the form's dice through `mhitm._mdamagem` (the stoning
    head lives there) and the miss's `missum` "You miss it."
    (`could_seduce`'s arm a named skip); `passive()` stays the
    module's standing named skip.  The loop yields its damage
    batches through `mhitm._apply_now`, so the call CHAIN is
    `step -> process_events(dokick) -> kick_monster generator ->
    run_effects -> _mdamagem -> process_events` (the nested
    generator-protocol shape, PLAN-MHITM-PURE.md §4); `kick_monster`
    returns the plain event list for a non-kick form exactly as
    before, so every existing pin's stream is unchanged.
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

STUBs / named skips -- the ledger (one verified row per deferred
branch; every C span read against the clone, Wave 104):

  - the no_kick guards that need state the port does not have:
    (the "Kick your steed?" query + kick_steed LANDED, Wave 276 --
    dokick.c 1273-1280; the yn answer rides in `KickCommand.confirm`
    because the direction is typed ahead of the prompt)
    SKIP: dokick.c 1281-1283 -- needs wounded-legs -- the Wounded_legs refusal and legs_in_no_shape
    SKIP: dokick.c 1284-1286 -- needs encumber-msg -- near_capacity() > SLT_ENCUMBER (the weight helpers exist, the refusal line does not)
    SKIP: dokick.c 1287-1289 -- needs lizard -- S_LIZARD's "legs cannot kick effectively."
    SKIP: dokick.c 1290-1292 -- needs uinwater -- the slow-motion kick (u.uinwater && !rn2(2))
    SKIP: dokick.c 1293-1308 -- needs utrap-type -- the u.utrap switch (the port's stuck counter omits WHICH trap held him)
    SKIP: dokick.c 1309-1311 -- needs uball -- the sobj_at(BOULDER, u.ux, u.uy) refusal
    SKIP: dokick.c 1314-1318 -- needs ecmd-fail -- ECMD_FAIL (no turn for a refused kick); the house rule spends the turn
  - the pit-side head (the pit arm needs the trap type the stuck counter
    omits; the swallow head LANDED in Wave 251 -- dokick.c 1335-1351):
    SKIP: dokick.c 1352-1356 -- needs utrap-type -- the TT_PIT pit-side kick ("You kick at the side of the pit.")
  - the Levitation arms (no levitation intrinsic yet):
    SKIP: dokick.c 876-877 -- needs levitation -- the kick_dumb recoil hurtle on the air level
    SKIP: dokick.c 904-905 -- needs levitation -- the kick_ouch recoil hurtle (rn1(2, 4))
    SKIP: dokick.c 921-924 -- needs levitation -- the kick_ouch on a levitating kick at a door
    SKIP: dokick.c 977 -- needs levitation -- the SDOOR arm's !Levitation gate (the roll itself is ported)
    SKIP: dokick.c 1003 -- needs levitation -- the SCORR arm's !Levitation gate
    SKIP: dokick.c 1357-1372 -- needs levitation -- the bracing check ("nothing to brace yourself against", ECMD_OK)
    SKIP: dokick.c 1430-1442 -- needs levitation -- the post-kick_monster recoil hurtle (the cwt arithmetic)
  - the martial() family LANDED (Wave 249; the three-term macro is
    `_martial` below): kickdmg's damage bonus / P_MARTIAL_ARTS pick /
    reel-back hop / use_skill, the clumsy no-damage `goto doit`
    rescue, the block draw's rn2(martial() ? 5 : 3) modulus, the
    object's + rnd(3) range, the Thump rescue, kick_dumb's success
    term and kick_door's + ACURR(A_DEX) bonus are all C's now.  The
    comes-loose branch (615-647) and the box arm (650-676) LANDED
    Wave 282 -- the `martial` token is retired: the dexterity roll's
    martial rescue (616), the box-lock break bonus (657) and the
    lid-slam bonus (665) are live, with `container_impact_dmg` and
    `breakchestlock` (the !destroyit arm).  What stays open around
    them:
    SKIP: dokick.c 634-638 -- needs shop-billing -- the costly addtobill / no_charge half of the comes-loose success
    SKIP: dokick.c 642 -- needs zombies -- impact_disturbs_zombies on the comes-loose landing
    SKIP: trap.c 6297 -- needs chest-trap -- the trapped-box trigger (LEG, FALSE) on a kicked box's lock break / lid slam
    SKIP: dokick.c 457-485 -- needs shop-billing -- container_impact_dmg's costly / insider billing tail
  - kick_monster's remaining arms (mimicry, polymorph, clumsy state, passive; the anger of C 152 landed in Wave 144):
    SKIP: dokick.c 154-160 -- needs levitation -- the wild miss on a verysmall non-flyer
    SKIP: dokick.c 170-172 -- needs hidden-monster -- the reveal's map_invisible / newsym display pair
    SKIP: dokick.c 183-223 -- needs polymorph -- the Upolyd && attacktype(AT_KICK) loop
    SKIP: dokick.c 250-251 -- needs fumbling -- the Fumbling clumsy term
    SKIP: dokick.c 253-254 -- needs bulky-armor -- the oc_bulky + ACURR(A_DEX) < rnd(25) clumsy check
    SKIP: dokick.c 258 -- needs mon-state -- the block condition's mcansee and !mtrapped terms (no such fields; _can_block reads blind / stuck)
    SKIP: dokick.c 260 -- needs mon-stun -- the block condition's !mstun term
    SKIP: dokick.c 265 -- needs passive -- the block's passive() counterattack
    SKIP: dokick.c 268-284 -- needs mnexto -- the maybe_mnexto evasion ("... evading your kick."); mmove exists since Wave 61 but no kick path calls it, so C's branch resolves as its own no-free-square case
  - kickdmg's remaining arms (the boots' spe bonus IS kept -- the boots row exists):
    SKIP: dokick.c 53-63 -- needs shade -- the PM_SHADE immunity and its "kick passes harmlessly through" line
    SKIP: dokick.c 56 -- needs artifact-dmgval -- special_dmgval(&gy.youmonst, mon, W_ARMF, 0)
    SKIP: dokick.c 68 -- needs caitiff -- check_caitiff
    SKIP: dokick.c 71-77 -- needs abuse-dog -- abuse_dog and the pet-flee branch (monflee, mflee = 0)
    SKIP: dokick.c 90 -- needs artifact-dmgval -- dmg += specialdmg
    SKIP: dokick.c 93 -- needs udaminc -- u.udaminc (no increase-damage rings)
    SKIP: dokick.c 116 -- needs passive -- the kickdmg passive(mon, uarmf, TRUE, ...) counterattack
    SKIP: dokick.c 117-118 -- needs killed -- killed(mon) on a dead monster
  - maybe_kick_monster (the whole helper):
    SKIP: dokick.c 125-143 -- needs attack-checks -- the forcefight save, attack_checks and overexertion; the port's dokick calls kick_monster directly
  - really_kick_object's remaining arms:
    SKIP: dokick.c 518 -- needs uball -- the uball / uchain terms of the not-kickable head (the BOULDER term is ported)
    SKIP: dokick.c 522 -- needs web -- the trap->ttyp == WEB term (no generator makes a web)
    SKIP: dokick.c 525-528 -- needs hallucination -- the "tizzy" word of the You_cant line (the pit line itself is ported)
    SKIP: dokick.c 531-534 -- needs statue-trap -- activate_statue_trap
    SKIP: dokick.c 537-540 -- needs fumbling -- the Fumbling miss ("Your clumsy kick missed.")
    SKIP: dokick.c 542-555 -- needs petrification -- the barefoot-corpse arm (touch_petrifies, instapetrify, poly_when_stoned)
    SKIP: dokick.c 565 -- needs gold-scatter -- the !isgold term of the stack-weight computation (the port weighs every stack)
    SKIP: dokick.c 581-586 -- needs uinwater -- the pool range halving and the air-level + rnd(3) (the pool arm is unreachable once dokick's splash gate has run)
    SKIP: dokick.c 588-591 -- needs ice-slide -- the ice / greased + rnd(3) and the slide flag
    SKIP: dokick.c 595-596 -- needs artifact-immovable -- the Mjollnir range = 1
    SKIP: dokick.c 607-609 -- needs shop-billing -- find_objowner / costly_spot / costly_adjacent
    SKIP: dokick.c 612-613 -- needs gold-doname -- the isgold ? doname : singular(...) name of "You kick %s."
    SKIP: dokick.c 679-680 -- needs hero-breaks -- hero_breaks on a fragile object
    SKIP: dokick.c 696-709 -- needs gold-scatter -- the gold scatter CALL SITE ("Thwwpingg!", scatter, newsym); no generated floor holds a coin, and the helper ghitm IS ported below
    SKIP: dokick.c 710-713 -- needs gold-scatter -- the >300-coin Thump fallback
    SKIP: dokick.c 717-719 -- needs ice-slide -- the "Whee!  %s slides across the %s" line
    SKIP: dokick.c 739-740 -- needs in-flight-breakage -- !gk.kickedobj (the port's walker never destroys)
    SKIP: dokick.c 743-745 -- needs shopkeeper-catch -- the mon->isshk && OBJ_MINVENT catch
    SKIP: dokick.c 747 -- needs gold-scatter -- the isgold ? ghitm(...) : thitmonst(...) dispatch (the port always takes the thitmonst half)
    SKIP: dokick.c 754-755 -- needs obj-migrating -- the OBJ_MIGRATING early return
    SKIP: dokick.c 757-769 -- needs shop-billing -- the costly landings (costly_gold, stolen_value)
    SKIP: dokick.c 773-784 -- needs shop-billing -- the in-shop subfrombill / contained_gold refund
    SKIP: dokick.c 786 -- needs zombies -- impact_disturbs_zombies
  - kick_nondoor's terrain arms (the throne / grave / tree / sink resolve as kick_ouch -- C's commonest branch outcome):
    SKIP: dokick.c 1016-1064 -- needs throne-loot -- the throne arms (Luck looting, the gold / gems scatter, fall_through)
    SKIP: dokick.c 1066-1068 -- needs levitation -- the altar arm's kick_dumb-on-levitation gate
    SKIP: dokick.c 1071 -- needs prayer -- altar_wrath (the altar line and the 1-in-3 follow-up ARE ported; core.priest refuses too)
    SKIP: dokick.c 1080-1082 -- needs levitation -- the fountain arm's kick_dumb-on-levitation gate
    SKIP: dokick.c 1090-1094 -- needs water-damage -- the wet boots (water_damage(uarmf, "metal boots", TRUE))
    SKIP: dokick.c 1098-1130 -- needs grave -- the grave arms (disturb_grave, the headstone destruction, adjalign)
    SKIP: dokick.c 1135-1195 -- needs tree-fruit -- the tree arms (rnd_treefruit_at, the scatter, the killer-bee swarm)
    SKIP: dokick.c 1196-1243 -- needs sink -- the sink arms (sink_backs_up, the black pudding, the amorous demon)
  - the command's remaining tails:
    SKIP: dokick.c 953-956 -- needs shop-damage -- kick_door's add_damage / pay_for_damage on a shop door
    SKIP: dokick.c 957-958 -- needs watchmen -- kick_door's watchman_thief_arrest patrol sweep
    SKIP: dokick.c 967-968 -- needs watchmen -- kick_door's watchman_door_damage sweep
    SKIP: dokick.c 1385-1386 -- needs wake-nearby -- wake_nearby(FALSE) and u_wipe_engr(2)
    SKIP: dokick.c 1415-1428 -- needs hidden-monster -- the dead / unseen monster glyph bookkeeping (show_glyph, map_invisible, engulfing_u)
    SKIP: dokick.c 1445 -- needs hidden-monster -- unmap_invisible(x, y)
    SKIP: dokick.c 1454-1464 -- needs levitation -- the OBJ_AT gate's Levitation / air / water terms (the object kick itself is ported)
  - the felt-map helpers (the same named skip as core.detect's):
    SKIP: dokick.c 869-870 -- needs feel-map -- kick_dumb's feel_location
    SKIP: dokick.c 890-891 -- needs feel-map -- kick_ouch's feel_location
    SKIP: dokick.c 892-897 -- needs drawbridge -- kick_ouch's "The drawbridge is unaffected." and find_drawbridge
    SKIP: dokick.c 898 -- needs wake-nearby -- kick_ouch's wake_nearto(x, y, 5 * 5)
    SKIP: dokick.c 903 -- needs kickstr -- kickstr / the Maybe_Half_Phys halving of the ouch damage
    SKIP: dokick.c 951 -- needs feel-map -- kick_door's feel_newsym
    SKIP: dokick.c 992 -- needs feel-map -- the SDOOR arm's feel_newsym
    SKIP: dokick.c 1008 -- needs feel-map -- the SCORR arm's feel_newsym
    SKIP: dokick.c 735 -- needs feel-map -- really_kick_object's newsym(x, y) (the port's newsym is seen-only)
    SKIP: dokick.c 788 -- needs feel-map -- really_kick_object's landing newsym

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
  - only the hero kicks: this C clone has NO `monkick` (the
    2026-12-17 whole-clone grep -- the old "the same named skip as
    `core.doors`" claim pointed at a function that does not exist
    here).  The monster-side kick IS ported where C runs it: through
    the AT_KICK attack type -- `mhitu`'s `aatyp == AT_KICK` arms are
    the hero-as-blocked-target, and `mhitm`'s is the mon-vs-mon kick
    damage; the AT_KICK monster rows exist in `monst_data`.
  - the pile "top" object is the most recently placed item on the
    square (C walks its `objects[x][y]` chain head-first; the port's
    dict order is the insertion order, so the last is the top).
  - `ACURRSTR` / `ACURR(A_DEX)` / `ACURR(A_CON)` read the hero's
    flat stats, as `core.doors` does (no strength wrapping).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Generator, List, Optional, Tuple, Union

from .attrib import A_DEX, A_STR, acurr, change_luck, exercise
from .bhit import BhitType, bhit, closed_door
from .detect import find_trap
from .destroy import obj_resists
from .drop import flooreffects
from .events import DamageEvent, Event, MessageEvent, StatusEvent
from .hacklib import is_blind
from .invent import (
    addinv,
    currency,
    inv_weight,
    money_cnt,
    stackobj,
    useup,
    weight_cap,
)
from .mklev import cvt_sdoor_to_door
from .mkobj import is_container, place_object, splitobj, weight
from .mondata import (
    attacktype,
    bigmonst,
    digests,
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
    AT_KICK,
    MapAppearance,
    NATTK,
    PM_CAPTAIN,
    PM_LIEUTENANT,
    PM_SERGEANT,
    PM_SOLDIER,
    S_EEL,
)
from .steed import kick_steed
from .mhitm import M_ATTK_DEF_DIED
from .mondata_data import PM_SHADE
from .monst_data import PM_NAMES
from .weapon import Skill, Skills, abon, use_skill

if TYPE_CHECKING:
    from .monst_defs import Attack
from .objects import OBJECTS, Material, ObjClass, ObjType, W_ARMF
from .rules import current_ability
from .throw import thitmonst
from .worn import find_mac
from .types import (
    GP_AVOID_MONPOS,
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
from .vision import can_see, recalc_block_point, unblock_point

# C's kick_passes_thru (dokick.c 30): the shade arm's wording -- C's
# own string ("kick passes harmlessly through"), used at C 208 and 59.
_KICK_PASSES_THRU = "kick passes harmlessly through"

# C's is_bigfoot (dokick.c 7): the martial() half that is really about
# the sasquatch (the port's PM anchor recipe, role.py's _pm)
_PM_SASQUATCH = PM_NAMES.index("sasquatch")

__all__ = ["dokick", "ghitm", "kick_dumb", "kick_monster", "kick_ouch"]


def _rnl(rng, n: int) -> int:
    """C: rnl(n) for the port's luckless hero -- exactly ``rn2(n)``.

    The duck-typed draw of `core.detect._rnl` (the demo cave's
    ``random.Random`` has no C rng family; ``Rng.randint(0, n - 1)``
    IS ``rn2(n)``), so a generated level draws what C draws.
    """
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C: rnd(n) -- 1..n (the 0-based adapter: ``Rng.rnd`` and
    ``random.Random.randint(1, n)`` agree with it; the demo cave can
    kick too)."""
    return _rnl(rng, n) + 1


def _worn_boots(hero: Monster) -> Optional[Item]:
    """C: ``uarmf`` -- the worn boots (the W_ARMF slot), or None."""
    for item in hero.inventory:
        if item.owornmask & W_ARMF:
            return item
    return None


def _kicking_boots(hero: Monster) -> Optional[Item]:
    """C: ``uarmf && uarmf->otyp == KICKING_BOOTS`` -- the martial()
    half that is really about the boots (Wave 249: the third term of
    `_martial`)."""
    boots = _worn_boots(hero)
    if boots is not None and boots.otyp == ObjType.KICKING_BOOTS.value:
        return boots
    return None


def _martial(world: World) -> bool:
    """C: dokick.c 8-10's `martial()` macro, verbatim: the Samurai /
    Monk unarmed bonus (`uhitm.martial_bonus`, the role read), the
    sasquatch row (`is_bigfoot(gy.youmonst.data)`, C 7) or kicking
    boots (`uarmf->otyp == KICKING_BOOTS`).

    Divergence (documented, no row): C's first term reads
    `gy.youmonst.data`, so a POLYMORPHED sasquatch would count -- the
    port reads the ROLE (`world.hero_role`), which a form change does
    not touch.  C's find_roll_to_hit AT_KICK term (uhitm.c 422) is
    the NARROW `martial_bonus()` only (no boots / bigfoot) --
    `_poly_kick_roll_to_hit` keeps that shape."""
    from .uhitm import martial_bonus  # local import: uhitm imports nothing cyclic

    hero = world.hero
    return (
        martial_bonus(world)
        or (hero.mdata is not None and hero.mdata.pmidx == _PM_SASQUATCH)
        or _kicking_boots(hero) is not None
    )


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

    SKIP: dokick.c 869-870 -- needs feel-map -- the Blind feel_location(x, y)
    SKIP: dokick.c 874 -- needs wounded-legs -- set_wounded_legs(RIGHT_SIDE, 5 + rnd(5)) -- the roll stays drawn at C's position
    SKIP: dokick.c 876-877 -- needs levitation -- the air-level / Levitation hurtle(-u.dx, -u.dy, 1, TRUE) recoil
    """
    hero = world.hero
    events: List[Event] = []
    events += exercise(world, A_DEX, False, rng)  # C: 866
    # SKIP: dokick.c 869-870 -- needs feel-map -- feel_location when Blind
    # SKIP: dokick.c 874 -- needs wounded-legs -- set_wounded_legs
    # C's `||` draws the rn2(3) FIRST (the left disjuncts decide the
    # outcome, not the draw -- the Wave-244 lesson)
    if _martial(world) or you(hero).udex >= 16 or _rnl(rng, 3):
        events.append(MessageEvent("You kick at empty space."))
    else:
        events.append(MessageEvent("Dumb move!  You strain a muscle."))
        events += exercise(world, A_STR, False, rng)  # C: 873
    # SKIP: dokick.c 876-877 -- needs levitation -- the hurtle recoil
    return events


def kick_ouch(world: World, rng) -> List[Event]:
    """C: dokick.c#kick_ouch -- kicking something hard: "Ouch!  That
    hurts!" and ``rnd(ACURR(A_CON) > 15 ? 3 : 5)`` self-damage.

    The 1-in-3 ``set_wounded_legs`` roll is drawn in C's position
    although the wound has no port state (the module docstring's
    draw-position rule).  The damage is a DamageEvent intent -- step
    runs it through `rules.process_events` (the producer pattern),
    never a direct hp write.

    SKIP: dokick.c 890-891 -- needs feel-map -- the Blind feel_location(x, y)
    SKIP: dokick.c 892-897 -- needs drawbridge -- "The drawbridge is unaffected." and find_drawbridge
    SKIP: dokick.c 898 -- needs wake-nearby -- wake_nearto(x, y, 5 * 5)
    SKIP: dokick.c 901 -- needs wounded-legs -- set_wounded_legs(RIGHT_SIDE, 5 + rnd(5)) -- the roll stays drawn at C's position
    SKIP: dokick.c 903 -- needs kickstr -- kickstr and Maybe_Half_Phys of the losehp amount
    SKIP: dokick.c 904-905 -- needs levitation -- the air-level / Levitation hurtle(-u.dx, -u.dy, rn1(2, 4), TRUE) recoil
    """
    hero = world.hero
    events: List[Event] = [MessageEvent("Ouch!  That hurts!")]
    events += exercise(world, A_DEX, False, rng)  # C: 887
    events += exercise(world, A_STR, False, rng)  # C: 888
    # SKIP: dokick.c 890-891 -- needs feel-map -- feel_location when Blind
    # SKIP: dokick.c 892-897 -- needs drawbridge -- the drawbridge line
    # SKIP: dokick.c 898 -- needs wake-nearby -- wake_nearto(x, y, 5 * 5)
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
    # SKIP: dokick.c 904-905 -- needs levitation -- the hurtle recoil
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

    SKIP: dokick.c 258 -- needs mon-state -- the mon->mcansee and !mon->mtrapped terms (no such fields on the flat Monster)
    SKIP: dokick.c 260 -- needs mon-stun -- the !mon->mstun term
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


def kickdmg(
    world: World, mon: Monster, rng, clumsy: bool = False
) -> Generator[List[Event], List[Event], List[Event]]:
    """C: dokick.c#kickdmg -- the kick's damage, as a DamageEvent
    intent (the uhitm / mhitu producer pattern; step applies it).

    Wave 249: a GENERATOR -- the martial reel-back (C 96-114) reads
    the world AFTER the damage lands, so the DamageEvent batch is
    yielded through the caller's `_apply_now` pump first (the
    yield-to-apply protocol, PLAN-MHITM-PURE.md §4).  The non-martial
    hero's stream is unchanged (the yield applies the same batch the
    driver used to collect).

    C: ``dmg = (ACURRSTR + ACURR(A_DEX) + ACURR(A_CON)) / 15`` (+5
    for kicking boots, HALVED when clumsy -- C 45-46's `dmg /= 2`,
    the `clumsy` parameter `kick_monster` computes; the default False
    keeps the world-free direct-call shape), zeroed for a
    thick-skinned monster, rolled ``rnd(dmg)`` only when positive,
    plus the boots' `spe`.

    SKIP: dokick.c 53-63 -- needs shade -- the PM_SHADE immunity and its "kick passes harmlessly through" line
    SKIP: dokick.c 56 -- needs artifact-dmgval -- special_dmgval
    SKIP: dokick.c 68 -- needs caitiff -- check_caitiff
    SKIP: dokick.c 71-77 -- needs abuse-dog -- abuse_dog and the pet-flee branch
    SKIP: dokick.c 90 -- needs artifact-dmgval -- dmg += specialdmg
    SKIP: dokick.c 93 -- needs udaminc -- u.udaminc
    SKIP: dokick.c 116 -- needs passive -- the passive() counterattack

    The martial() family (Wave 249) is LIVE: the rolled value's
    bonus + P_MARTIAL_ARTS pick (82-86), the reel-back hop (96-114)
    and the use_skill tail (121-122).  C's killed(mon) (117-118) is
    the standing kill-bookkeeping skip -- the port's death rides
    `rules.apply_damage`'s hook.
    """
    from .mhitm import _apply_now
    from .monmove import set_apparxy, seemimic
    from .place import goodpos
    from .rules import run_effects
    from .traps import mintrap

    # C 65-66: kicking a disguised monster un-mimics it (Wave 259)
    if mon.m_ap_type:
        seemimic(world, mon)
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
    # SKIP: dokick.c 53-63 -- needs shade -- the PM_SHADE immunity
    # SKIP: dokick.c 68 -- needs caitiff -- check_caitiff
    # SKIP: dokick.c 71-77 -- needs abuse-dog -- abuse_dog / monflee
    events: List[Event] = []
    kick_skill = Skill.P_NONE.value
    martial = _martial(world)
    if dmg > 0:
        # C 81-86: the die FIRST, then the martial bonus rides the
        # ROLLED value (the `if (dmg > 1)` skill pick reads it)
        dmg = _rnd(rng, dmg)
        if martial:
            if dmg > 1:
                # C: P_MARTIAL_ARTS is P_BARE_HANDED_COMBAT (skills.h 69)
                kick_skill = int(Skill.P_BARE_HANDED_COMBAT)
            dmg += _rnl(rng, you(hero).udex // 2 + 1)
        events += exercise(world, A_DEX, True, rng)  # C: 88
    if boots is not None:
        dmg += boots.spe  # C: uarmf->spe (blessed / silver boots)
    # SKIP: dokick.c 93 -- needs udaminc -- u.udaminc
    if dmg > 0:
        events.append(
            DamageEvent(
                target=mon.id,
                amount=dmg,
                damage_type=DamageType.MELEE,
                source=hero.id,
            )
        )
        # C 94-114: the martial reel-back -- a non-big, mobile, free
        # monster reels one square BACK along the kick vector.  The
        # rn2(3) draw is C's leftmost `&&` term: spent even on a
        # dead / big / stuck target.  The hero's direction (C's
        # u.dx / u.dy) has no per-command port field; the kick's
        # vector is the target-relative one (documented divergence,
        # the kick command's one direction home).  The C 104
        # m_in_out_region gate is the standing `region` named skip;
        # C's newsym pair (106/108) is the port's seen-only display
        # no-op (the module's standing convention).
        # C 94: DEADMONSTER(mon) is the FIRST `&&` term -- the batch
        # must be APPLIED before the reel reads mon.alive, and C's
        # rn2(3) (C 96, after the short-circuited dead / big gates)
        # is drawn AFTER the yield, at C's position.
        yield from _apply_now(events)
        if (
            mon.alive
            and martial
            and (mon.mdata is None or not bigmonst(mon.mdata))
            and not _rnl(rng, 3)
            and mon.stuck == 0  # C's mcanmove stand-in (the ghitm rule)
        ):
            mdx = mon.pos[0] - hero.pos[0] + mon.pos[0]
            mdy = mon.pos[1] - hero.pos[1] + mon.pos[1]
            if goodpos(
                world, rng, world.map, world.lev, (mdx, mdy), mon.mdata, GP_AVOID_MONPOS
            ):
                events = [MessageEvent(f"The {mon.name} reels from the blow.")]
                yield from _apply_now(events)
                mon.pos = (mdx, mdy)  # C's remove_monster + place_monster
                set_apparxy(world, mon, rng)  # C 109
                # C 110-111: mintrap(mon, NO_TRAP_FLAGS) -- the port's
                # mintrap has no flag parameter (its NO_TRAP_FLAGS arms
                # are named skips in traps.mintrap's docstring); a trap
                # kill here is C's trapkilled tail (the passive /
                # killed(116-118) named skips below cover the tail)
                _value, trap_events = run_effects(world, mintrap(world, mon, rng), rng)
                events += trap_events
        # SKIP: dokick.c 117-118 -- needs killed -- killed(mon) on a dead monster
    # SKIP: dokick.c 116 -- needs passive -- the counterattack
    # C 121-122: the proficiency exercise (P_MARTIAL_ARTS ==
    # P_BARE_HANDED_COMBAT); a fresh Skills() reads unskilled -- C's
    # `use_skill` no-ops on a restricted slot
    if kick_skill != int(Skill.P_NONE):
        skills = you(hero).skills
        msg = use_skill(skills if skills is not None else Skills(), kick_skill, 1)
        if msg:
            # a FRESH batch: the DamageEvent batch was applied at the
            # reel gate above (C 95's mhp write precedes 96); re-yielding
            # it would double-apply through the driver
            events = [MessageEvent(msg)]
            yield from _apply_now(events)
    return events


def _encumbrance_clumsy(
    world: World, mon: Monster, rng
) -> Tuple[bool, List[Event], bool]:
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

    Returns `(clumsy, events, no_damage)`: the no-damage line (C's
    `return` at 242) rides `events`; `no_damage` tells the caller the
    lottery was SPENT (a win), so it can run C 238-239's
    `if (martial()) goto doit` rescue -- the line stands as C's for a
    non-martial hero (Wave 249: the rescue is LIVE).
    """
    i = -inv_weight(world.hero)
    j = weight_cap(world.hero)
    if i < (j * 3) // 10:
        # C 237: the no-damage lottery -- a WIN (die 0) spends the
        # kick; the caller's martial rescue decides the line
        if not _rnl(rng, (2 if i < j // 10 else 3 if i < j // 5 else 4)):
            return False, [MessageEvent("Your clumsy kick does no damage.")], True
        # SKIP: dokick.c 241 -- needs passive -- passive(mon, uarmf, FALSE, 1, AT_KICK, FALSE)
        # C 244-247: the clumsy coin -- the lowest band is ALWAYS
        # clumsy (no die); the others flip
        if i < j // 10:
            return True, [], False
        return not _rnl(rng, 2 if i < j // 5 else 3), [], False
    return False, [], False


def _poly_kick_roll_to_hit(world: World, mon: Monster) -> int:
    """C: find_roll_to_hit (uhitm.c 364-427), the AT_KICK call from
    kick_monster (dokick.c 187).

    The port's subset, C's order: ``1 + abon() + find_mac(mon)`` --
    abon carries the Upolyd half (poly_lev = the form's mlevel, C's
    `maybe_polyd(mlevel, u.ulevel)`), find_mac is the C function --
    then the monster-state adjustments (mstun / mflee / msleeping /
    !mcanmove, C 386-394, over the port's `stunned` / `mflee` /
    `sleeping` / `stuck` stand-ins), the near_capacity encumbrance
    term (C 407-409), and the u.utrap term (C 410-411; the port's
    `stuck` is the stand-in -- the same field C's utrap and mcanmove
    reads diverge on, recorded below).  The AT_KICK branch's
    `martial_bonus()` term is C's false (the standing martial named
    skip).

    SKIP: uhitm.c 376 -- needs luck -- the sgn(Luck) * ((abs(Luck) + 2) / 3) term (the port has no luck property)
    SKIP: uhitm.c 376 -- needs uhitinc -- the u.uhitinc hit-inc ring term
    SKIP: uhitm.c 383 -- needs caitiff -- check_caitiff (the first-attack knight / samurai adjustment)
    SKIP: uhitm.c 397-402 -- needs role -- the Role_if(PM_MONK) armor / bare-hand terms
    SKIP: uhitm.c 403-405 -- needs orc-vs-elf -- the is_orc && maybe_polyd(is_elf) bonus (the human-form hero is never an elf; a polymorphed one keeps Race_if FALSE in the port)
    SKIP: uhitm.c 410-411 -- needs utrap-type -- the u.utrap term (the port's stuck is mcanmove's stand-in here, not C's utrap)
    """
    hero = world.hero
    fdat = hero.mdata
    assert fdat is not None, "Upolyd hero without a form row"
    # SKIP: uhitm.c 407-409 -- needs encumber-msg -- the near_capacity encumbrance penalty (the helpers exist; the term is the encumber-msg row's family)
    tmp = (
        1
        + abon(
            you(hero).ustr,
            you(hero).udex,
            you(hero).ulevel,
            upolyd=True,
            poly_lev=fdat.mlevel,
        )
        + find_mac(world, mon)
    )
    if mon.stunned:
        tmp += 2
    if mon.mflee:
        tmp += 2
    if mon.sleeping:
        tmp += 2
    if mon.stuck:
        tmp += 4
    return tmp


def _missum(mon: Monster, mattk: "Attack", wouldhavehit: bool) -> List[Event]:
    """C: missum (uhitm.c 5197-5214), reduced.

    The cumbersome-armor line (5203-5204) stands -- no monk form
    reaches it in the port (the role term is a named skip); the
    `could_seduce` friendly-pretend arm is a named skip; `canspotmon
    && flags.verbose` reads as the port's standing canspotmon-
    stands-in-visibility divergence, and the hero is never Blind, so
    the live line is C's "You miss %s."; the `wakeup(mdef, TRUE)`
    tail is the module's standing wake named skip.

    SKIP: uhitm.c 5206-5207 -- needs seduce -- the could_seduce "pretend to be friendly" arm
    SKIP: uhitm.c 5212-5213 -- needs wake -- the wakeup(mdef, TRUE) tail
    """
    events: List[Event] = []
    if wouldhavehit:
        events.append(MessageEvent("Your armor is rather cumbersome..."))
    events.append(MessageEvent(f"You miss the {mon.name}."))
    return events


def _poly_kick_monster(
    world: World, mon: Monster, rng
) -> Generator[List[Event], List[Event], List[Event]]:
    """C: dokick.c 183-223 -- the Upolyd && attacktype(AT_KICK) loop
    (Wave 134; the polymorph wave's phase-E item, PLAN-POLYMORPH §4
    item 10).  A polymorphed hero whose form carries kick attacks
    kicks WITH THE FORM's attacks: the encumbrance / block / kickdmg
    half (C 225-onward) is REPLACED, not added to.

    C's shape, in C's order: the to-hit base is computed ONCE for the
    whole volley (C 187 -- `attk_count` starts 0, so check_caitiff
    would run once; the port's `_poly_kick_roll_to_hit`), then the
    NATTK-slot scan takes only the AT_KICK rows.  Per kick: C's
    `rnd(20)` FIRST (C 202, even when the shade arm ends the volley --
    the draw stays at C's call site), then the shade immunity arm
    (C 205-209: a shade target with no special_dmg -- the artifact-
    dmgval row keeps specialdmg 0 -- prints C's own kick_passes_thru
    string with mon_nam and BREAKS), then either the hit arm
    (C 210-216: "You kick %s." + `damageum`'s dice -- the port routes
    the dice through `mhitm._mdamagem`, which carries the stoning head
    and the death bits; C's demonpet arm 4848-4852 is a named skip --
    no pet) or the miss arm (C 217-219: `missum` with C's
    `tmp + armorpenalty > kickdieroll` wouldhavehit -- the port's
    armorpenalty is always 0, the role row's absent penalty), and
    C's `break` when the defender died (215-216).

    The `passive()` counterattacks (158 / 213 / 219),
    `mon_maybe_unparalyze` (189) and `special_dmgval` (203) stay the
    module's standing named skips -- the passive row covers the whole
    dokick.c family and the paralysis system has not landed.

    This is the kick command's first GENERATOR producer (the
    mhitm._mdamagem reuse needs the yield-to-apply protocol, PLAN-
    MHITM-PURE.md §4); `kick_monster` runs it through
    `mhitm._apply_now` so each kick's damage lands before the next
    kick's hit / death test reads the world.
    """
    from .mhitm import _apply_now, _mdamagem

    hero = world.hero
    fdat = hero.mdata
    assert fdat is not None, "Upolyd hero without a form row"
    tmp = _poly_kick_roll_to_hit(world, mon)
    # SKIP: uhitm.c 189 -- needs paralysis -- mon_maybe_unparalyze(mon)
    events: List[Event] = []
    for uattk in fdat.mattk[:NATTK]:
        if uattk.aatyp != AT_KICK:
            continue
        kickdieroll = _rnd(rng, 20)
        # C 203-204: special_dmgval(&gy.youmonst, mon, W_ARMF, 0) --
        # the artifact-dmgval named skip keeps it 0
        if mon.mdata is not None and mon.mdata.pmidx == PM_SHADE:
            # C 205-209: the shade arm -- C's own kick_passes_thru
            # string (dokick.c 30) with mon_nam; no passive counterattack
            events = [MessageEvent(f"{_KICK_PASSES_THRU} {mon.name}.")]
            yield from _apply_now(events)
            return events
        if tmp > kickdieroll:
            # C 210-216: the hit arm -- the line, then damageum's dice
            events = [MessageEvent(f"You kick the {mon.name}.")]
            yield from _apply_now(events)
            result, _skipdrin = yield from _mdamagem(
                world, hero, mon, uattk, None, kickdieroll, rng, []
            )
            # SKIP: dokick.c 213-214 -- needs passive -- the hit's passive(mon, uarmf, sum != MISS, ...)
            if result & M_ATTK_DEF_DIED:
                if not mon.mtame and can_see(world, mon.pos):
                    # C 4873-4874: the verbose "destroy" arm of a
                    # killed target (C's flags.verbose is always TRUE
                    # in the port); the port's can_see stands in for
                    # canspotmon -- the line is the volley-break's
                    # observable (the Wave-134 masked-mutation lesson)
                    events = [MessageEvent("You destroy it!")]
                    yield from _apply_now(events)
                return events  # C 215-216: the defender died
        else:
            # C 217-219: the miss arm -- missum's wouldhavehit is
            # (tmp + armorpenalty > kickdieroll); the port's
            # armorpenalty is always 0
            events = _missum(mon, uattk, tmp > kickdieroll)
            yield from _apply_now(events)
            # SKIP: dokick.c 219 -- needs passive -- the miss's passive(mon, uarmf, FALSE, 1, AT_KICK, FALSE)
    return events


def kick_monster(
    world: World, mon: Monster, rng
) -> Generator[List[Event], List[Event], List[Event]]:
    """C: dokick.c#kick_monster, reduced (the named skips are in the
    module docstring): the polymorph kick-attack loop when the hero's
    form carries AT_KICK (C 183-223, `_poly_kick_monster` below), else
    the encumbrance clumsy computation (Wave 95), "You kick the X.",
    the block roll, and the damage.

    Wave 249: the plain half is a GENERATOR too -- `kickdmg`'s
    martial reel-back (C 96-114) needs the yield-to-apply protocol
    (the damage must be APPLIED before the reel reads the world), so
    EVERY caller drives `kick_monster` through `run_effects`.  The
    event LIST the driver returns is C's stream in C's order; the
    non-kick path's draws are unchanged.

    The Upolyd branch RETURNS A GENERATOR (the kick command's first:
    the `_mdamagem` reuse needs the yield-to-apply protocol, PLAN-
    MHITM-PURE.md §4) -- `step`'s `process_events` pump runs it
    through `mhitm.run_effects`; the non-kick path stays the plain
    event list every existing pin reads.  C's gate is `Upolyd &&
    attacktype(...)`; the port's stand-in is the form-row AT_KICK
    scan -- a human hero's row has no kick attack, so the branch
    falls out of the row (the Wave-133 can_wear reading).

    C's clumsy computation (225-248) runs BEFORE the "You kick" line
    -- its no-damage return spends the kick with NO line at all -- so
    the port's order is the clumsy block, then the line.  C's block
    draw is the LEFTMOST term of its `if` (``!rn2(clumsy ? 3 : 4) &&
    ...``), so it happens for every kick that reaches the check --
    even one that cannot block.  The evasion half (`maybe_mnexto`,
    C 268-284) is a named skip: `mmove` exists since Wave 61 but no
    kick path calls it, so C's "jumps aside" resolves as its own
    no-free-square case and the kick lands (the 110's row wording --
    the old "the port's monsters do not move on a kick" phrasing read
    as an mmove absence, which is not true).

    SKIP: dokick.c 154-160 -- needs levitation -- the wild miss on a verysmall non-flyer
    SKIP: dokick.c 170-172 -- needs hidden-monster -- the reveal's map_invisible / newsym display pair
    SKIP: dokick.c 241 -- needs passive -- the no-damage return's passive()
    SKIP: dokick.c 250-251 -- needs fumbling -- the Fumbling clumsy term
    SKIP: dokick.c 253-254 -- needs bulky-armor -- the oc_bulky clumsy check
    SKIP: dokick.c 265 -- needs passive -- the block's passive()
    SKIP: dokick.c 268-284 -- needs mnexto -- the evasion half ("... evading your clumsy kick.")
    """
    from .mhitm import _apply_now
    from .monmove import setmangry  # local import: monmove imports this module lazily

    # C 151-152: anger the target EVEN IF a wild miss will occur --
    # before the levitation / reveal heads and before the form loop
    # (Wave 144); C's !svc.context.mon_moving filter is FALSE at every
    # hero-action site, so setmangry's peacefuls_respond tail runs
    anger_events = setmangry(world, mon, via_attack=True, rng=rng)
    yield from _apply_now(anger_events)
    # C 162-175: the reveal head -- a hidden / disguised target is
    # un-hidden even if the kick ends up missing (Wave 259).  C's
    # canspotmon gate reduces to the port's can_see ("something
    # hidden" when unseen); C's map_invisible / newsym pair is the
    # standing display no-op; C's a_monnam has no port home -- the
    # documented reduction is an(mon.name).
    from .hacklib_inflection import an
    from .monmove import seemimic

    if mon.mundetected or (
        mon.m_ap_type and mon.m_ap_type != int(MapAppearance.M_AP_MONSTER)
    ):
        if mon.m_ap_type:
            seemimic(world, mon)
        mon.mundetected = False
        # C's There("is %s here.", canspotmon ? a_monnam : "something
        # hidden") -- the port's a_monnam reduces to an(mon.name)
        what = f"an {mon.name}" if not can_see(world, mon.pos) else an(mon.name)
        anger_events.append(MessageEvent(f"There is {what} here."))
        yield from _apply_now(anger_events)
    hero = world.hero
    fdat = hero.mdata
    # C 183: Upolyd && attacktype(gy.youmonst.data, AT_KICK)
    if fdat is not None and attacktype(fdat, AT_KICK):
        yield from _poly_kick_monster(world, mon, rng)
        return anger_events
    events = list(anger_events)
    clumsy, clumsy_events, no_damage = _encumbrance_clumsy(world, mon, rng)
    if no_damage:
        # C 238-239: `if (martial()) goto doit` -- the rescue SKIPS
        # C 240's line AND the 241 passive AND the 242 return: the
        # kick lands at C's `doit:` label (255) with clumsy FALSE
        if _martial(world):
            events = list(anger_events)
            clumsy = False
        else:
            yield from _apply_now(clumsy_events)
            return events + clumsy_events
    else:
        events += clumsy_events
    # SKIP: dokick.c 154-160 -- needs levitation -- the wild miss
    # C 162-175: the reveal head (Wave 259)
    # SKIP: dokick.c 250-251 -- needs fumbling -- the Fumbling clumsy term
    # SKIP: dokick.c 253-254 -- needs bulky-armor -- the oc_bulky check
    events.append(MessageEvent(f"You kick the {mon.name}."))
    if mon.mdata is not None:
        # C 257-262: ONE draw -- the leftmost `&&` term, unconditional
        # at this position -- over the block condition, then the
        # nohands / rn2(martial() ? 5 : 3) block coin.  The port's
        # mcanmove stand-in (stuck == 0) gates the coin too: C's
        # !mcanmove term (258-261) fails the whole condition before
        # the coin draws.
        if not _rnl(rng, 3 if clumsy else 4) and _can_block(mon, clumsy):
            if (
                mon.stuck == 0
                and not nohands(mon.mdata)
                and not _rnl(rng, 5 if _martial(world) else 3)
            ):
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
            # SKIP: dokick.c 268-284 -- needs mnexto -- the evasion half
            # SKIP: dokick.c 265 -- needs passive -- the block counterattack
    yield from kickdmg(world, mon, rng, clumsy)
    return events


# ============================================================
# The object half
# ============================================================


def _breakchestlock(box: Item) -> None:
    """C: lock.c#breakchestlock(box, FALSE) -- the !destroyit arm:
    the lock breaks, the box is marked broken and its lock state
    known.  (The destroyit arm is #force's, not the kick's.)"""
    box.olocked = False
    box.obroken = True
    box.lknown = True


def _container_impact_dmg(world: World, box: Item, rng) -> List[Event]:
    """C: dokick.c#container_impact_dmg -- a kicked box's contents
    take the impact: glass shatters (1-in-100 `obj_resists` lottery),
    eggs crack (1 in 3), a mirror costs 2 luck, a hero's egg 1.
    Only normal containers (not bags of holding) with contents.

    SKIP: dokick.c 457-485 -- needs shop-billing -- the costly /
    insider billing tail (stolen_value, make_angry_shk, the "owe"
    line) -- a kicked box in a shop is rare; the contents damage
    itself is live."""
    if not is_container(box) or not box.contents:
        return []
    if box.otyp == int(ObjType.BAG_OF_HOLDING):
        return []
    events: List[Event] = []
    wchange = False
    for child_id in list(box.contents):
        child = world.items.get(child_id)
        if child is None:
            continue
        result = None
        if (
            OBJECTS[child.otyp].material == Material.GLASS
            and child.oclass != int(ObjClass.GEM)
            and not obj_resists(world, child, 33, 100, rng)
        ):
            result = "shatter"
        elif child.otyp == int(ObjType.EGG) and not _rnl(rng, 3):
            result = "cracking"
        if result is None:
            continue
        if child.otyp == int(ObjType.MIRROR):
            change_luck(world.hero, -2)
        if child.otyp == int(ObjType.EGG) and child.spe and child.corpsenm >= 0:
            change_luck(world.hero, -1)
        events.append(MessageEvent(f"You hear a muffled {result}."))
        # C 463-468: `if (otmp->quan > 1L) useup(otmp); else {
        # obj_extract_self(otmp); obfree(otmp, 0); }` -- the port's
        # useup takes the lone-item delobj path itself (invent.useup
        # -> useupall -> delobj, which deletes from wherever the item
        # is), so ONE call covers both C arms.
        useup(world, world.hero.id, child)
        box.cknown = False
        wchange = True
    if wchange:
        box.owt = weight(world, box)
    return events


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

    SKIP: dokick.c 518 -- needs uball -- the uball / uchain terms of the not-kickable head
    SKIP: dokick.c 522 -- needs web -- the WEB trap term
    SKIP: dokick.c 525-528 -- needs hallucination -- the "tizzy" word of the pit line
    SKIP: dokick.c 531-534 -- needs statue-trap -- activate_statue_trap
    SKIP: dokick.c 537-540 -- needs fumbling -- the Fumbling miss
    SKIP: dokick.c 542-555 -- needs petrification -- the barefoot-corpse arm
    SKIP: dokick.c 565 -- needs gold-scatter -- the !isgold term of the stack-weight computation
    SKIP: dokick.c 581-586 -- needs uinwater -- the pool / air-level range adjustments
    SKIP: dokick.c 588-591 -- needs ice-slide -- the ice / greased slide
    SKIP: dokick.c 595-596 -- needs artifact-immovable -- Mjollnir
    SKIP: dokick.c 607-609 -- needs shop-billing -- costly / find_objowner
    SKIP: dokick.c 612-613 -- needs gold-doname -- the isgold name of "You kick %s."
    SKIP: dokick.c 679-680 -- needs hero-breaks -- hero_breaks
    SKIP: dokick.c 696-713 -- needs gold-scatter -- the gold scatter and its >300-coin Thump fallback
    SKIP: dokick.c 717-719 -- needs ice-slide -- the "Whee!" slide line
    SKIP: dokick.c 739-740 -- needs in-flight-breakage -- !gk.kickedobj
    SKIP: dokick.c 743-745 -- needs shopkeeper-catch -- the shk catch
    SKIP: dokick.c 747 -- needs gold-scatter -- the isgold ? ghitm : thitmonst dispatch
    SKIP: dokick.c 754-755 -- needs obj-migrating -- the OBJ_MIGRATING return
    SKIP: dokick.c 757-784 -- needs shop-billing -- the costly landings
    SKIP: dokick.c 786 -- needs zombies -- impact_disturbs_zombies
    SKIP: dokick.c 735 -- needs feel-map -- newsym(x, y)
    SKIP: dokick.c 788 -- needs feel-map -- the landing newsym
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
    # SKIP: dokick.c 531-534 -- needs statue-trap -- activate_statue_trap
    # SKIP: dokick.c 537-540 -- needs fumbling -- the Fumbling miss
    # SKIP: dokick.c 542-555 -- needs petrification -- the barefoot corpse
    # SKIP: dokick.c 696-713 -- needs gold-scatter -- the gold scatter

    # C: the range of ONE item of a stack (the weight is computed
    # with quan pinned to 1, exactly as C does it)
    k_owt = item.owt
    if item.quan > 1:
        save = item.quan
        item.quan = 1
        k_owt = weight(world, item)
        item.quan = save
    kick_range = you(hero).ustr // 2 - k_owt // 40
    if _martial(world):
        # C 578-579: the martial hero kicks an object further
        kick_range += _rnd(rng, 3)
    # SKIP: dokick.c 581-586 -- needs uinwater -- the pool / air-level adjustments (the pool arm only fires for a hero IN the water)
    # SKIP: dokick.c 588-591 -- needs ice-slide -- the ice / greased slide
    # SKIP: dokick.c 595-596 -- needs artifact-immovable -- Mjollnir

    # C: a destination that is not ZAP_POS, or a closed door, caps
    # the range at 1 (the object cannot move)
    tx, ty = pos[0] + dx, pos[1] + dy
    if (
        not world.map.in_bounds((tx, ty))
        or is_obstructed(world.map.tile_at((tx, ty)).typ)
        or closed_door(world, (tx, ty))
    ):
        kick_range = 1
    # SKIP: dokick.c 607-609 -- needs shop-billing -- find_objowner / costly

    events: List[Event] = [MessageEvent(f"You kick the {item.name}.")]
    # C 615-647: the blocked-square "comes loose" branch.  The
    # fail test's `!martial() &&` draws the dexterity roll only for a
    # non-martial hero (C's `&&` short-circuit); the return is
    # `(!rn2(3) || martial())` -- res 1 (DONE) on a 0 die or a
    # martial hero, else dokick's kick_ouch.
    if is_obstructed(world.map.tile_at(pos).typ) or closed_door(world, pos):
        if (
            (not _martial(world) and _rnl(rng, 20) > acurr(hero, A_DEX))
            or is_obstructed(world.map.tile_at(hero.pos).typ)
            or closed_door(world, hero.pos)
        ):
            if is_blind(hero):
                events.append(MessageEvent("It doesn't come loose."))
            else:
                events.append(MessageEvent(f"The {item.name} doesn't come loose."))
            if not _rnl(rng, 3) or _martial(world):
                return events
            return events + kick_ouch(world, rng)
        if is_blind(hero):
            events.append(MessageEvent("It comes loose."))
        else:
            events.append(MessageEvent(f"The {item.name} comes loose."))
        item.pos = None  # C: obj_extract_self
        # SKIP: dokick.c 634-638 -- needs shop-billing -- the costly
        # addtobill / no_charge half of the comes-loose success
        if not flooreffects(world, item, hero.pos[0], hero.pos[1], "fall"):
            place_object(world, item, hero.pos, world.lev, rng)
            # SKIP: dokick.c 642 -- needs zombies -- impact_disturbs_zombies
            stackobj(world, item)
        return events
    # C 650-676: a box gets a chance of breaking open.  C captures
    # ``otrp = obj->otrapped`` BEFORE container_impact_dmg and
    # re-reads the flag after (the trap is one-shot); the trigger
    # itself is the trap.c 6297 named skip below, so the port has no
    # use for the captured copy.
    if item.otyp in (int(ObjType.LARGE_BOX), int(ObjType.CHEST)):
        if kick_range < 2:
            events.append(MessageEvent("THUD!"))
        events += _container_impact_dmg(world, item, rng)
        if item.olocked:
            # C 657: `!rn2(5) || (martial() && !rn2(2))` -- the
            # martial bonus draws only when the plain roll misses
            # (and only for a martial hero).
            if not _rnl(rng, 5) or (_martial(world) and not _rnl(rng, 2)):
                events.append(MessageEvent("You break open the lock!"))
                _breakchestlock(item)  # C 659: breakchestlock(box, FALSE)
                # SKIP: trap.c 6297 -- needs chest-trap -- the trapped-box
                # trigger (LEG, FALSE) on the lock break
                return events
        else:
            # C 665: `!rn2(3) || (martial() && !rn2(2))`
            if not _rnl(rng, 3) or (_martial(world) and not _rnl(rng, 2)):
                events.append(MessageEvent("The lid slams open, then falls shut."))
                item.lknown = True
                # SKIP: trap.c 6297 -- needs chest-trap -- the trapped-box
                # trigger (LEG, FALSE) on the lid slam
                return events
        if kick_range < 2:
            return events
        # else fall through to hero_breaks / the flight below
    # SKIP: dokick.c 679-680 -- needs hero-breaks -- hero_breaks

    if kick_range < 2:
        # C 686-689: "Thump!" and `return (!rn2(3) || martial())` --
        # res 1 (DONE) on a 0 die OR a martial hero; res 0 is
        # dokick's kick_ouch.  C's `||` draws the rn2(3) FIRST (the
        # Wave-244 lesson); the martial term rescues a heavy object's
        # kick for a martial hero
        events.append(MessageEvent("Thump!"))
        if not _rnl(rng, 3) or _martial(world):
            return events
        return events + kick_ouch(world, rng)

    if item.quan > 1:
        item = splitobj(world, item, 1)  # C: splitobj(obj, 1L)
        # SKIP: dokick.c 696-713 -- needs gold-scatter -- the gold scatter

    # C 733-735: obj_extract_self + snuff_candle before the bhit
    # walk (the port's place_object extracts at the landing; the
    # snuff's own gate reads the where-state of the un-extracted
    # item -- PLAN-LIGHT phase E2).
    from .apply import snuff_candle as _snuff_candle

    _ev, _snuffed = _snuff_candle(world, item)
    if _snuffed:
        events += _ev
    flight = bhit(world, hero.pos, (dx, dy), kick_range, BhitType.KICKED_WEAPON)
    # C: `if (!gk.kickedobj) return 1;` -- the object broke in flight:
    # SKIP: dokick.c 739-740 -- needs in-flight-breakage -- the walker never destroys
    if flight.target is not None:
        # C: thitmonst(mon, gk.kickedobj) -- the same hand-off the
        # throw uses:
        # SKIP: dokick.c 743-745 -- needs shopkeeper-catch -- the shk catch
        # SKIP: dokick.c 747 -- needs gold-scatter -- the isgold dispatch
        hit_events, gone = thitmonst(world, hero, flight.target, item, rng)
        events += hit_events
        if gone:
            return events
    # C: the OBJ_MIGRATING / costly landings; the landing is the
    # throw chain's (flooreffects -> place_object -> stackobj):
    # SKIP: dokick.c 754-755 -- needs obj-migrating -- the migrating return
    # SKIP: dokick.c 757-784 -- needs shop-billing -- the costly landings
    # SKIP: dokick.c 786 -- needs zombies -- impact_disturbs_zombies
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
      tmiss's ``rn2(3)`` (Wave 144: C 4344-4371 -- the sleep counter
      clears, the anger arm runs, the was_sleeping growl carries the
      port's no-sound line, and C's ghod_hitsu / hot_pursuit priest /
      shk arms are named skips), then C's ``miss(xname(gold), mtmp)``
      -- draw-free, "The gold piece misses the goblin."; return FALSE;
    - ``!mcanmove`` (the port's stand-in: ``stuck > 0``): "The gold
      piece harmlessly hits the goblin." when the hero can see the
      monster; return FALSE (the gold keeps flying);
    - the catch: ``value = quan * oc_cost`` (the gold piece's cost is
      1, so the value IS the count); clear sleeping; the 1-in-4
      ``setmangry`` arm (Wave 144: C draws the die BEFORE the check,
      ``!isgd && !rn2(4)``, and the anger runs through setmangry); the catch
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

    DIVERGENCE (documented, not a row): C 339-344's peaceful keeper
    credits the hero and the angry one says "Thanks, scum!" -- the
    port's ``_ghitm_shk`` reads ``mpeaceful`` for that pick, but its
    PRIEST caller (above) never does, so a non-peaceful priest would
    hear the contribution line where C gives "Thanks, scum!".

    SKIP: dokick.c 299-300 -- needs guard -- the mtmp->isgd term of the gold-lover gate (no guard extra)
    SKIP: dokick.c 305-306 -- needs mon-nam -- pline_The / otense / mon_nam of the harmless-hit line (the port spells the monster out)
    SKIP: dokick.c 316 -- needs eating -- finish_meating
    SKIP: dokick.c 320-322 -- needs monster-sight -- C's cansee(mtmp->mx, mtmp->my) (the port reads the HERO's sight of the monster)
    SKIP: dokick.c 323 -- needs mpickobj -- C's mpickobj (the port uses addinv, the merge walk may absorb the pile)
    SKIP: dokick.c 338 -- needs setvoice -- SetVoice before the keeper's credit line
    SKIP: dokick.c 347 -- needs setvoice -- SetVoice before the priest's thanks
    SKIP: dokick.c 352-365 -- needs guard -- the whole isgd arm (money_cnt, hidden_gold, the four verbalize lines)
    SKIP: dokick.c 387 -- needs setvoice -- SetVoice in the mercenary arm
    SKIP: dokick.c 393 -- needs setvoice -- SetVoice in the mercenary arm
    SKIP: dokick.c 396 -- needs setvoice -- SetVoice in the mercenary arm
    SKIP: dokick.c 397-398 -- needs hero-gender -- flags.female for the "lady" / "buddy" pick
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
        # (C 4344-4371, Wave 144: msleeping clears, the anger arm
        # runs; C's was_sleeping growl carries the same no-sound line;
        # C's ghod_hitsu / hot_pursuit arms are named skips), then
        # miss(): C's zap.c 3585-3590 is draw-free
        from .monmove import setmangry  # local import: monmove imports this lazily

        events.append(StatusEvent(target=mon.id, effect="wake", duration=0))
        if mon.sleeping > 0:
            # C 4362-4363: the growl arm (the port has no sound library
            # -- the setvoice row's stand-in carries the line)
            events.append(MessageEvent(f"the {mon.name} growls!"))
        events += setmangry(world, mon, via_attack=True, rng=rng)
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
    # C 317-318: `if (!mtmp->isgd && !rn2(4)) setmangry(mtmp, TRUE)`
    # -- the die is drawn BEFORE the check (the isgd term is named out
    # with the guard arm):
    # SKIP: dokick.c 316 -- needs eating -- finish_meating
    if _rnl(rng, 4):
        from .monmove import setmangry  # local import: monmove imports this lazily

        events += setmangry(world, mon, via_attack=True, rng=rng)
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
    # C 352-365: the isgd arm; C 325-345 / 346-351: the shk / priest
    # arms above:
    # SKIP: dokick.c 352-365 -- needs guard -- the isgd arm (no guard extra, no alignment)
    # DIVERGENCE (documented, not a row): C 346-351's priest arm picks
    # on mpeaceful -- "Thank you for your contribution." only when
    # peaceful, "Thanks, scum!" when not.  The port speaks the
    # contribution line unconditionally (no alignment record), and C's
    # SetVoice at 347 is already a row above.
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
    ``!rn2(3)`` (no Deaf in the port).

    SKIP: dokick.c 921-924 -- needs levitation -- the kick_ouch on a levitating kick at a door
    SKIP: dokick.c 927 -- needs polymorph -- the Upolyd && is_giant doorbuster term
    SKIP: dokick.c 935 -- needs verbosity -- the flags.verbose gate of "You kick the door." (the port is never quiet)
    SKIP: dokick.c 940 -- needs shop-damage -- the !shopdoor guard of the STR > 18 shatter
    SKIP: dokick.c 951 -- needs feel-map -- feel_newsym
    SKIP: dokick.c 953-956 -- needs shop-damage -- add_damage / pay_for_damage on a shop door
    SKIP: dokick.c 957-958 -- needs watchmen -- watchman_thief_arrest
    SKIP: dokick.c 960-961 -- needs feel-map -- the Blind feel_location on the miss
    SKIP: dokick.c 966 -- needs deafness -- the Deaf term of the "Thwack" / "Whammm" pick (the port always rolls)
    SKIP: dokick.c 967-968 -- needs watchmen -- watchman_door_damage
    """
    tile = world.map.tile_at(pos)
    mask = tile.door_mask
    # C's gate is C's exact equalities: an open / broken / doorless
    # doorway is kick_dumb's business (the caller handles those)
    hero = world.hero
    events: List[Event] = []
    events += exercise(world, A_DEX, True, rng)  # C: 926
    # C 930: the martial bonus rides the rnl(35) comparison
    # (`!martial() ? 0 : ACURR(A_DEX)` -- the EFFECTIVE dexterity,
    # not the base u.udex); the draw stays at C's site
    from .attrib import acurr  # local import: attrib imports no cycle

    if _rnl(rng, 35) < avrg + (acurr(hero, A_DEX) if _martial(world) else 0):
        if mask & DoorMask.TRAPPED:
            # C: verbose-gated "You kick the door." (the port is
            # never quiet), then D_NODOOR and the trap:
            # SKIP: dokick.c 935 -- needs verbosity -- the flags.verbose gate
            # SKIP: dokick.c 939 -- needs b-trapped -- b_trapped("door", FOOT)
            events.append(MessageEvent("You kick the door."))
            events += exercise(world, A_STR, False, rng)  # C: 937
            tile.door_mask = DoorMask(0)  # D_NODOOR: blown away
            events.append(MessageEvent("A trap on the door goes off!"))
        elif you(hero).ustr > 18 and not _rnl(rng, 5):
            # C: the STR > 18 shatter:
            # SKIP: dokick.c 940 -- needs shop-damage -- the !shopdoor guard
            events.append(MessageEvent("As you kick the door, it shatters to pieces!"))
            events += exercise(world, A_STR, True, rng)  # C: 943
            tile.door_mask = DoorMask(0)
        else:
            events.append(MessageEvent("As you kick the door, it crashes open!"))
            events += exercise(world, A_STR, True, rng)  # C: 948
            tile.door_mask = DoorMask.BROKEN
        recalc_block_point(world, pos)  # C: vision
        return events
    # the miss: C's (Deaf || !rn2(3)) ? "Thwack" : "Whammm"
    events += exercise(world, A_STR, True, rng)  # C: 962
    word = "Thwack" if not _rnl(rng, 3) else "Whammm"
    events.append(MessageEvent(f"{word}!!"))
    return events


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

    SKIP: dokick.c 977 -- needs levitation -- the SDOOR arm's !Levitation gate
    SKIP: dokick.c 979 -- needs sound -- Soundeffect(se_crash_door)
    SKIP: dokick.c 988 -- needs b-trapped -- b_trapped("door", FOOT) (the port's door-trap line is shorter)
    SKIP: dokick.c 992 -- needs feel-map -- feel_newsym
    SKIP: dokick.c 1003 -- needs levitation -- the SCORR arm's !Levitation gate
    SKIP: dokick.c 1004 -- needs sound -- Soundeffect(se_crash_door)
    SKIP: dokick.c 1008 -- needs feel-map -- feel_newsym
    SKIP: dokick.c 1016-1064 -- needs throne-loot -- the throne arms (resolve as kick_ouch)
    SKIP: dokick.c 1066-1068 -- needs levitation -- the altar arm's kick_dumb gate
    SKIP: dokick.c 1071 -- needs prayer -- altar_wrath
    SKIP: dokick.c 1080-1082 -- needs levitation -- the fountain arm's kick_dumb gate
    SKIP: dokick.c 1090-1094 -- needs water-damage -- the wet boots
    SKIP: dokick.c 1098-1130 -- needs grave -- the grave arms
    SKIP: dokick.c 1135-1195 -- needs tree-fruit -- the tree arms
    SKIP: dokick.c 1196-1243 -- needs sink -- the sink arms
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
            events += exercise(world, A_DEX, True, rng)  # C: 985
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
            events = [MessageEvent("Crash!  You kick open a secret passage!")]
            events += exercise(world, A_DEX, True, rng)  # C: 1006
            return events
        return kick_ouch(world, rng)
    if tile.typ in (
        TerrainType.THRONE,
        TerrainType.GRAVE,
        TerrainType.TREE,
        TerrainType.SINK,
    ):
        # C's outcomes need unported systems; kick_ouch is the
        # commonest branch result:
        # SKIP: dokick.c 1016-1064 -- needs throne-loot -- the throne arms
        # SKIP: dokick.c 1098-1130 -- needs grave -- the grave arms
        # SKIP: dokick.c 1135-1195 -- needs tree-fruit -- the tree arms
        # SKIP: dokick.c 1196-1243 -- needs sink -- the sink arms
        return kick_ouch(world, rng)
    if tile.typ == TerrainType.ALTAR:
        # C: "You kick the altar." + altar_wrath + the 1-in-3 ouch:
        # SKIP: dokick.c 1071 -- needs prayer -- altar_wrath is not ported
        events = [MessageEvent("You kick the altar.")]
        if not _rnl(rng, 3):
            events += kick_ouch(world, rng)
            return events
        events += exercise(world, A_DEX, True, rng)  # C: 1076
        return events
    if tile.typ == TerrainType.FOUNTAIN:
        # C: "You kick the fountain." + the 1-in-3 ouch:
        # SKIP: dokick.c 1090-1094 -- needs water-damage -- the wet boots
        events = [MessageEvent("You kick the fountain.")]
        if not _rnl(rng, 3):
            events += kick_ouch(world, rng)
            return events
        events += exercise(world, A_DEX, True, rng)  # C: 1095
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


def dokick(
    world: World,
    mon_id: str,
    dx: int,
    dy: int,
    rng,
    confirm: bool = True,
) -> Union[List[Event], Generator[List[Event], List[Event], List[Event]]]:
    """C: dokick.c#dokick -- the '#kick' command, in C's order.

    Wave 249: the MONSTER branch is ALWAYS a generator now (the
    kickdmg martial reel-back needs the yield-to-apply protocol); the
    other branches stay plain event lists.  `step`'s pump already
    handles both shapes.

    A producer like `core.throw.dothrow`: the damage comes out as
    DamageEvent intents and step runs the result through
    `rules.process_events` (the uhitm / mhitu pattern).  The direction
    was asked before the command exists (C's getdir -- the front-ends
    bind `#kick` to `ui.prompts`' DIRECTION question), so C's
    ``if (!u.dx && !u.dy) return ECMD_CANCEL`` has no port path: every
    Direction delta is a unit step.

    The branch order is C's: monsters, out-of-bounds, water, objects,
    doors, terrain (C's own "The next five tests should stay in their
    present order" comment is dokick.c 1395-1406; the module
    docstring's "1050-1090" span was STALE and is corrected here).

    (dokick.c 1273-1280, the mounted "Kick your steed?" query, LANDED
    Wave 276 -- the yn answer rides in `KickCommand.confirm`.)
    SKIP: dokick.c 1281-1283 -- needs wounded-legs -- the Wounded_legs refusal
    SKIP: dokick.c 1284-1286 -- needs encumber-msg -- near_capacity() > SLT_ENCUMBER
    SKIP: dokick.c 1287-1289 -- needs lizard -- the S_LIZARD refusal
    SKIP: dokick.c 1290-1292 -- needs uinwater -- the slow-motion kick
    SKIP: dokick.c 1293-1308 -- needs utrap-type -- the u.utrap switch
    SKIP: dokick.c 1309-1311 -- needs uball -- the boulder-on-your-square refusal
    SKIP: dokick.c 1314-1318 -- needs ecmd-fail -- ECMD_FAIL (no turn for a refused kick)
    SKIP: dokick.c 1352-1356 -- needs utrap-type -- the TT_PIT pit-side kick
    SKIP: dokick.c 1357-1372 -- needs levitation -- the bracing check
    SKIP: dokick.c 125-143 -- needs attack-checks -- maybe_kick_monster
    SKIP: dokick.c 1385-1386 -- needs wake-nearby -- wake_nearby and u_wipe_engr(2)
    SKIP: dokick.c 1415-1428 -- needs hidden-monster -- the glyph bookkeeping after kick_monster
    SKIP: dokick.c 1430-1442 -- needs levitation -- the recoil hurtle
    SKIP: dokick.c 1445 -- needs hidden-monster -- unmap_invisible
    SKIP: dokick.c 1454-1464 -- needs levitation -- the OBJ_AT gate's Levitation / air / water terms
    """
    hero = world.actors[mon_id]
    # --- the no_kick guards (C: dokick.c 1267-1312) ---
    mdata = hero.mdata
    if mdata is not None:
        if nolimbs(mdata) or slithy(mdata):
            # C: ECMD_FAIL (no turn) -- unreachable for the human
            # hero; the house rule spends the turn (docstring)
            return [MessageEvent("You have no legs to kick with.")]
        if verysmall(mdata):
            return [MessageEvent("You are too small to do any kicking.")]
    # C 1273-1280 (Wave 276): the mounted hero's kick targets the
    # STEED -- C's yn_function "Kick your steed?" (default 'y') is the
    # front-end's question while riding; the answer rides in
    # `confirm`.  Yes: "You kick <steed>." then kick_steed (ECMD_TIME).
    # No: C's ECMD_OK -- the direction keystroke is cancelled, no
    # turn, and the port's step spends none (the documented
    # divergence: C's `return ECMD_OK` skips mmove / the clock, the
    # house rule's kick refusals spend it -- a cancelled kick cannot
    # do that, or a stray 'n' would burn the turn).
    steed_id = you(hero).usteed
    if steed_id is not None:
        if confirm:
            # C's mon_nam(u.usteed): "the <name>"
            steed = world.actors[steed_id]
            kick_msg = f"You kick the {steed.name}."
            events: List[Event] = [MessageEvent(kick_msg)]
            events += kick_steed(world, rng)
            return events
        return []
    # SKIP: dokick.c 1281-1283 -- needs wounded-legs -- the Wounded_legs refusal
    # SKIP: dokick.c 1284-1286 -- needs encumber-msg -- near_capacity > SLT_ENCUMBER
    # SKIP: dokick.c 1287-1289 -- needs lizard -- the S_LIZARD refusal
    # SKIP: dokick.c 1290-1292 -- needs uinwater -- the slow-motion kick
    # SKIP: dokick.c 1293-1308 -- needs utrap-type -- the u.utrap switch
    # SKIP: dokick.c 1309-1311 -- needs uball -- the boulder refusal
    # SKIP: dokick.c 1314-1318 -- needs ecmd-fail -- ECMD_FAIL (no turn)

    # C: avrg_attrib -- the kicking boots always succeed (1329-1333)
    boots = _kicking_boots(hero)
    avrg = (
        99
        if boots is not None
        else (you(hero).ustr + you(hero).udex + you(hero).ucon) // 3
    )

    # C 1335-1351: the swallowed hero's kick -- the three-way roll
    # (rn2(3)): case 0 "You can't move your legs!", case 1 the digests
    # burp ("%s burps loudly."), else / fall-through the feeble kick.
    # Wave 251: LIVE (the swallow state landed in Wave 250).
    if you(hero).uswallow:
        stuck = (
            world.actors.get(you(hero).ustuck or "")
            if you(hero).ustuck is not None
            else None
        )
        roll = _rnl(rng, 3)
        if roll == 0:
            return [MessageEvent("You can't move your legs!")]
        if roll == 1 and stuck is not None and stuck.mdata is not None:
            if digests(stuck.mdata):
                return [MessageEvent(f"{stuck.name} burps loudly.")]
        return [MessageEvent("Your feeble kick has no effect.")]
    # SKIP: dokick.c 1352-1356 -- needs utrap-type -- the TT_PIT pit-side kick
    # SKIP: dokick.c 1357-1372 -- needs levitation -- the bracing check

    x, y = hero.pos[0] + dx, hero.pos[1] + dy
    pos: Pos = (x, y)

    # C: mtmp = m_at(x, y), gated by maybe_kick_monster:
    # SKIP: dokick.c 125-143 -- needs attack-checks -- maybe_kick_monster
    target = world.monster_at(pos) if world.map.in_bounds(pos) else None
    if target is not None and not target.is_hero:
        # C: wake_nearby(FALSE) / u_wipe_engr(2) run before the
        # !isok test, and the monster tail carries the glyph
        # bookkeeping and the levitation recoil:
        # SKIP: dokick.c 1385-1386 -- needs wake-nearby -- wake_nearby / u_wipe_engr
        # SKIP: dokick.c 1415-1428 -- needs hidden-monster -- the glyph bookkeeping
        # SKIP: dokick.c 1430-1442 -- needs levitation -- the recoil hurtle
        return kick_monster(world, target, rng)

    if not world.map.in_bounds(pos):
        # C: gm.maploc = &gn.nowhere; kick_ouch
        # SKIP: dokick.c 1445 -- needs hidden-monster -- unmap_invisible(x, y)
        return kick_ouch(world, rng)

    tile = world.map.tile_at(pos)
    if is_pool(tile.typ) or tile.typ == TerrainType.LAVAWALL:
        # C: (is_pool || LAVAWALL) ^ !!u.uinwater -- the hero is
        # never in water, so the xor is the plain test
        liquid = "lava" if tile.typ == TerrainType.LAVAWALL else "water"
        return [MessageEvent(f"You splash some {liquid} around.")]

    if _floor_item_at(world, pos) is not None:
        # SKIP: dokick.c 1454-1464 -- needs levitation -- the OBJ_AT gate's extra terms
        return _kick_object(world, hero, pos, dx, dy, rng)

    if is_door(tile.typ):
        mask = tile.door_mask
        if mask == DoorMask.ISOPEN or mask == DoorMask.BROKEN or not mask:
            # C: kick_dumb(x, y); uses a turn
            return kick_dumb(world, rng)
        return _kick_door(world, pos, avrg, rng)

    return _kick_nondoor(world, pos, avrg, rng)
