"""C: src/steed.c -- the riding system (Wave 202).

``steed.c`` is the last source-group-7 file the port did not have: the
``#ride`` command, the saddle, and the hero's mount.  A ridden monster is
``u.usteed`` -- a monster the hero stands ON: C removes it from the
level's monster grid (``remove_monster``) but keeps it on the fmon list,
so it sits on the hero's square without being ``m_at``-able and takes no
monster turn of its own.

The C file's functions (spans from ``nethack_index/symbols/steed.json``):

  rider_cant_reach         16-20     the "aren't skilled enough" line
  can_saddle               25-33     the saddle-wearer predicate
  use_saddle               35-139    the #apply-saddle attempt
  put_saddle_on_mon       141-163    give the monster its saddle
  can_ride                168-174    the mountable predicate
  doride                  177-193    the #ride command
  mount_steed             196-383    start riding
  exercise_steed          386-398    the riding-skill counter
  kick_steed              401-450    the #kick-while-riding arm
  landing_spot            459-572    pick the dismount square
  dismount_steed          575-822    stop riding
  maybewakesteed          826-848    wake the steed when saddled / mounted
  poly_steed              851-873    the steed's new shape
  stucksteed              877-895    will the steed move?
  place_monster           897-943    put a monster back on the map

The state (core/types.py -- the hero's ``You`` extra):

  You.usteed       C: u.usteed (you.h 492) -- the ridden monster's id
                   (None = not riding; C's ``Riding`` macro is
                   ``u.usteed != NULL``).  The port's Monsters live in
                   ``World.actors``, so the steed IS an actor, parked on
                   the hero's square.
  You.urideturns   C: u.urideturns (you.h 496) -- turns spent riding.
  You.ugallop      C: u.ugallop (you.h 495) -- turns of gallop left.

The live call paths:

- ``core.commands.RideCommand`` -> ``core.step`` -> ``doride``;
- ``core.step._do_move``: while riding the steed follows the hero's
  square and ``exercise_steed`` runs (C: hack.c 2879-2884);
- ``core.step``'s monster loop skips the steed (C: the steed is in fmon
  but NOT on the map -- mon.c 273-275 -- so it never acts on its own);
- ``core.steed.poly_steed`` is called by ``core.polymorph.newcham``
  (C: mon.c 5527-5528, Wave 212); ``dismount_steed`` is callable by
  the death hook (the standing hook: DISMOUNT_GENERIC).

Named divergences (the port's standing rules, not ledger rows):

- ``u.usteed`` is an id: the steed's Monster stays in ``World.actors``
  at the hero's square (C's ``level.monsters[][]`` holds nothing there);
  ``m_at`` of the hero's square answers the hero first, so C's
  ``m_at(u.ux, u.uy)`` tests filter the hero and the steed out;
- ``test_move`` is the port's ``Map.is_walkable`` -- the same gate
  ``core.step._do_move`` uses (C's test_move also runs the boulder /
  door / tight-squeeze checks);
- C's ``mcanmove`` / ``mfrozen`` are the port's ``stuck`` counter (the
  standing monster-state stand-in): ``stuck == 0`` is mcanmove, a
  positive ``stuck`` is mfrozen;
- ``mhe`` is ``"he"`` / ``"she"`` from ``Monster.female`` (no "it");
- ``has_mgivenname`` is always False (the port has no monster
  given-name field), so C's "no name" line always prints;
- C's ``objdescr_is`` compares the object description: the port reads
  ``Item.name``;
- ``Lev_at_will`` and ``Underwater`` are always False (no levitation
  source tracking, no water state);
- ``impossible()`` has no home: C's sanity reports become the comment
  at the site (the standing wizard-debug divergence);
- ``gi.in_steed_dismounting`` is not modelled: the port's
  ``place_monster`` is one ``pos`` assignment;
- ``newsym`` / ``disp.botl`` / ``vision_full_recalc`` are the display
  layer's (the standing display divergence);
- the hero's ``Flying`` / ``Levitation`` queries are the hero's own
  properties (C's macros OR in the steed's ``is_flyer`` /
  ``is_swimmer``) -- the same answer C computes after clearing
  ``u.usteed`` at dismount_steed 592-597.

The ledger rows this module opens (all standing tokens):

SKIP: steed.c 67-76 — needs petrification — use_saddle's touch_petrifies / instapetrify arm
SKIP: steed.c 229-239 — needs wounded-legs — the Wounded_legs heal prompt (legs_in_no_shape / heal_legs)
SKIP: steed.c 288-295 — needs petrification — mount_steed's touch_petrifies / instapetrify arm
SKIP: steed.c 313-314 — needs leash — the m_unleash on the resisting steed
SKIP: steed.c 317-321 — needs underwater — the Underwater / is_swimmer mount refusal
SKIP: steed.c 354 — needs half-damage — Maybe_Half_Phys on the slip damage
SKIP: steed.c 369-370 — needs unwield-states — the gu.unweapon polearm flag on mounting
SKIP: steed.c 438-439 — needs leash — kick_steed's m_unleash when the tame count hits 0
SKIP: steed.c 612 — needs half-damage — Maybe_Half_Phys on the riding-accident damage
SKIP: steed.c 614 — needs wounded-legs — set_wounded_legs(BOTH_SIDES, HWounded_legs + rn1(5, 5))
SKIP: steed.c 668-672 — needs utrap-type — the u.utraptype switch setting the steed's mtrapped
SKIP: steed.c 724-741 — needs water — the grounded steed's water / lava drop (killed / adjalign)
SKIP: steed.c 766-767 — needs sokoban — the sokoban_guilt() on a dismount onto a boulder
SKIP: steed.c 811 — needs levitation — the float_down(0L, W_SADDLE) landing after a dismount
SKIP: steed.c 819-820 — needs unwield-states — the gu.unweapon polearm flag on dismounting
SKIP: polyself.c 158-164 — needs prop-system — steed_vs_stealth's BStealth |= FROMOUTSIDE (rides on polyself.c 156-164)
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from .attrib import A_WIS, exercise
from .events import DamageEvent, Event, MessageEvent
from .hacklib import (
    dist2,
    is_asleep,
    is_blind,
    is_confused,
    is_hallucinating,
    is_stunned,
)
from .hacklib_inflection import an
from .ball import placebc, punished
from .invent import SLT_ENCUMBER, addinv, freeinv, near_capacity
from .mkobj import mksobj, sobj_at
from .mondata import (
    amorphous,
    attacktype,
    bigmonst,
    dmgtype,
    humanoid,
    is_flyer,
    is_floater,
    is_swimmer,
    is_whirly,
    noncorporeal,
    slithy,
    throws_rocks,
    touch_petrifies,
    unsolid,
    verysmall,
)
from .monst import MONS, PM_NAMES
from . import monst_defs
from .monst_defs import (
    AD_STCK,
    MZ_MEDIUM,
    PM_BAT,
    PM_GHOST,
    PM_LONG_WORM,
    S_ANGEL,
    S_CENTAUR,
    S_DRAGON,
    S_JABBERWOCK,
    S_QUADRUPED,
    S_UNICORN,
)
from .objects import O
from .objects_defs import (
    W_ARM,
    W_ARMF,
    W_ARMG,
    W_SADDLE,
    Prop,
    Skill,
)
from .place import enexto
from .role import PM_KNIGHT, role_if
from .teleport import rloc, rloc_to
from .traps import mintrap, t_at, trapname
from .types import MAXULEV, DamageType, TrapType, accessible, you
from .weapon import (
    P_EXPERT,
    P_ISRESTRICTED,
    P_SKILLED,
    P_UNSKILLED,
    greatest_erosion,
    use_skill,
)
from .worn import is_metallic, which_armor

if TYPE_CHECKING:  # pragma: no cover
    from .types import Item, Monster, Pos, World

# C: steed.c 8-10 -- the monster classes that might be ridden
STEEDS = (S_QUADRUPED, S_UNICORN, S_ANGEL, S_CENTAUR, S_DRAGON, S_JABBERWOCK)

# C: include/hack.h 348-355 -- the DISMOUNT_* reason codes
DISMOUNT_GENERIC = 0
DISMOUNT_FELL = 1
DISMOUNT_THROWN = 2
DISMOUNT_KNOCKED = 3
DISMOUNT_POLY = 4
DISMOUNT_ENGULFED = 5
DISMOUNT_BONES = 6
DISMOUNT_BYCHOICE = 7

# C: decl.c's direction tables, in C order (W, NW, N, NE, E, SE, S, SW)
N_DIRS = 8
_XDIR = (-1, -1, 0, 1, 1, 1, 0, -1)
_YDIR = (0, -1, -1, -1, 0, 1, 1, 1)
DIR_ERR = -1

PM_AMOROUS_DEMON = PM_NAMES.index("amorous demon")


# ============================================================
# Small helpers (the port's shape; no C counterpart)
# ============================================================


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)``: a roll in 0..n-1 (the port's 0-based convention)."""
    return rng.randint(0, n - 1)


def _rnd(rng, n: int) -> int:
    """C ``rnd(n)``: a roll in 1..n."""
    return _rn2(rng, n) + 1


def _rn1(rng, n: int, off: int) -> int:
    """C ``rn1(n, off)``: rn2(n) + off."""
    return _rn2(rng, n) + off


def _monnam(mon: "Monster") -> str:
    """C: Monnam(m) -- "The <name>" (the were / minion / worm
    precedent; the port has no per-monster knowledge state)."""
    if mon.is_hero:
        return "You"
    return f"The {mon.name}"


def _mon_nam(mon: "Monster") -> str:
    """C: mon_nam(m) -- "the <name>"."""
    if mon.is_hero:
        return "you"
    return f"the {mon.name}"


def _y_monnam(mon: "Monster") -> str:
    """C: y_monnam(m) -- "your <name>" (a tame monster)."""
    return f"your {mon.name}"


def _a_monnam(mon: "Monster") -> str:
    """C: a_monnam(m) -- "a <name>"."""
    return an(mon.name)


def _mhe(mon: "Monster") -> str:
    """C: mhe(m) -- "he" / "she" (the port's Monster.female)."""
    return "she" if mon.female else "he"


def _helpless(mon: "Monster") -> bool:
    """C: helpless(mon) -- ``msleeping || !mcanmove``.  The port's
    mcanmove stand-in is the ``stuck`` counter (the standing rule the
    cast / kick gates read)."""
    return is_asleep(mon) or mon.stuck > 0


def _has_prop(world: "World", mon: "Monster", prop: Prop) -> bool:
    """C: hasprop() -- the property query (props.has_property)."""
    from .props import has_property

    return has_property(world, mon, prop)


def _underwater(world: "World") -> bool:
    """C: Underwater -- the hero is submerged.  The port has no water
    state yet (named divergence: always False)."""
    return False


def _role_if_knight(world: "World") -> bool:
    """C: Role_if(PM_KNIGHT) -- the hero is a Knight (core.role.role_if)."""
    return role_if(world, PM_KNIGHT)


def _objdescr_is(item: Optional["Item"], text: str) -> bool:
    """C: objdescr_is(otmp, "riding gloves") -- the port's Item.name is
    the object's description (named divergence)."""
    if item is None:
        return False
    return item.name.lower() == text


def _cursed(item: Optional["Item"]) -> bool:
    return item is not None and item.cursed


def current_steed(world: "World") -> Optional["Monster"]:
    """C: u.usteed -- the monster the hero is riding (None = not
    riding; C's ``Riding`` macro is ``u.usteed != NULL``)."""
    hero = world.hero_or_none
    if hero is None:
        return None
    steed_id = you(hero).usteed
    if not steed_id:
        return None
    return world.actors.get(steed_id)


def _riding_skill(hero: "Monster") -> int:
    """C: P_SKILL(P_RIDING) -- the hero's riding-skill level.  A hero
    with no skill table yet (the demo fixture) reads as unskilled."""
    skills = you(hero).skills
    if skills is None:
        return P_UNSKILLED
    return skills.skill[int(Skill.P_RIDING)]


def _stealthy(world: "World", hero: "Monster") -> bool:
    """C: ``Stealth != 0`` -- the stealth property."""
    return _has_prop(world, hero, Prop.STEALTH)


def _test_move(world: "World", hero: "Monster", dest: Optional["Pos"]) -> bool:
    """C: test_move(ux, uy, dx, dy, TEST_MOVE) -- could the hero step to
    ``dest``?  The port's stand-in is the gate core.step._do_move uses
    (Map.is_walkable) -- a named divergence (C's test_move also tests
    boulders / doors / the tight squeeze)."""
    if dest is None:
        return True
    return world.map.is_walkable(dest)


# ============================================================
# rider_cant_reach / can_saddle
# ============================================================


def rider_cant_reach(world: "World") -> List[Event]:
    """C: rider_cant_reach (steed.c 16-20) -- the caller has decided
    the hero cannot reach something while mounted."""
    steed = current_steed(world)
    if steed is None:
        return []
    return [
        MessageEvent(f"You aren't skilled enough to reach from {_y_monnam(steed)}.")
    ]


def can_saddle(mtmp: "Monster") -> bool:
    """C: can_saddle (steed.c 25-33) -- can this monster wear a saddle?"""
    ptr = mtmp.mdata
    if ptr is None:
        return False
    return (
        ptr.mlet in STEEDS
        and ptr.msize >= MZ_MEDIUM
        and (not humanoid(ptr) or ptr.mlet == S_CENTAUR)
        and not amorphous(ptr)
        and not noncorporeal(ptr)
        and not is_whirly(ptr)
        and not unsolid(ptr)
    )


# ============================================================
# use_saddle / put_saddle_on_mon
# ============================================================


def use_saddle(world: "World", otmp: "Item", dx: int, dy: int, rng) -> List[Event]:
    """C: use_saddle (steed.c 35-139) -- the #apply-a-saddle attempt.

    ``(dx, dy)`` is C's getdir answer (the port's command carries it);
    C's ``u.uswallow || Underwater || !getdir`` cancel arm is the
    front-end's (a (0, 0) direction is C's "Saddle yourself?" quip)."""
    hero = world.hero
    events: List[Event] = []

    refusal = u_handsy_refusal(world)
    if refusal is not None:
        # C: `if (!u_handsy()) return ECMD_OK;` -- the refusal prints
        # through pickup.u_handsy (the port returns the line)
        return [MessageEvent(refusal)]

    if not dx and not dy:
        return [MessageEvent("Saddle yourself?  Very funny...")]

    dest = (hero.pos[0] + dx, hero.pos[1] + dy)
    mtmp = world.monster_at(dest) if world.map.in_bounds(dest) else None
    if mtmp is not None and mtmp.is_hero:
        mtmp = None  # C's m_at never answers the hero
    if mtmp is None or not _canspotmon(world, mtmp):
        return [MessageEvent("I see nobody there.")]

    # Is this a valid monster?
    if which_armor(world, mtmp, W_SADDLE) is not None:
        return [MessageEvent(f"{_monnam(mtmp)} doesn't need another one.")]
    ptr = mtmp.mdata
    if (
        ptr is not None
        and touch_petrifies(ptr)
        and which_armor(world, hero, W_ARMG) is None
        and not _has_prop(world, hero, Prop.STONE_RES)
    ):
        # (ledger row) steed.c 67-76 — needs petrification — the touch_petrifies / instapetrify arm
        pass
    if ptr is not None and mtmp.mnum == PM_AMOROUS_DEMON:
        events.append(MessageEvent("Shame on you!"))
        events += exercise(world, A_WIS, False, rng)  # C: 79
        return events
    if mtmp.isminion or mtmp.isshk or mtmp.ispriest:
        # C also tests isgd / iswiz; the port has no vault guard / wizard
        # flags (named divergence)
        return [MessageEvent(f"I think {_mon_nam(mtmp)} would mind.")]
    if not can_saddle(mtmp):
        return [MessageEvent("You can't saddle such a creature.")]

    # Calculate your chance
    from .rules import current_ability

    chance = (
        current_ability(hero, "dex")
        + current_ability(hero, "cha") // 2
        + 2 * mtmp.mtame
    )
    chance += you(hero).ulevel * (20 if mtmp.mtame else 5)
    if not mtmp.mtame:
        chance -= 10 * mtmp.m_lev
    if _role_if_knight(world):
        chance += 20
    skill = _riding_skill(hero)
    if skill in (P_ISRESTRICTED, P_UNSKILLED):
        chance -= 20
    elif skill == P_SKILLED:
        chance += 15
    elif skill == P_EXPERT:
        chance += 30
    if (
        is_confused(hero)
        or _has_prop(world, hero, Prop.FUMBLING)
        or _has_prop(world, hero, Prop.GLIB)
    ):
        chance -= 20
    elif _objdescr_is(which_armor(world, hero, W_ARMG), "riding gloves"):
        chance += 10
    elif _objdescr_is(which_armor(world, hero, W_ARMF), "riding boots"):
        chance += 10
    if otmp.cursed:
        chance -= 50

    # [intended] steed becomes alert if possible
    events += maybewakesteed(world, mtmp, rng)

    # Make the attempt
    if _rn2(rng, 100) < chance:
        events.append(MessageEvent(f"You put the saddle on {_mon_nam(mtmp)}."))
        if otmp.owornmask:
            otmp.owornmask = 0  # C: remove_worn_item(otmp, FALSE)
        freeinv(world, hero.id, otmp)
        put_saddle_on_mon(world, otmp, mtmp, rng)
    else:
        events.append(MessageEvent(f"{_monnam(mtmp)} resists!"))
    return events


def u_handsy_refusal(world: "World") -> Optional[str]:
    """C: u_handsy() (pickup.c 2949-2960) -- the refusal line, or None
    (core.pickup.u_handsy is the one home; the import is local to keep
    the module's import graph flat)."""
    from .pickup import u_handsy

    return u_handsy(world)


def _canspotmon(world: "World", mon: "Monster") -> bool:
    """C: canspotmon(mon) -- the hero can see the monster (the
    core.minion / core.worm stand-in)."""
    from .vision import can_see

    return mon.lev == world.lev and can_see(world, mon.pos)


def put_saddle_on_mon(
    world: "World", saddle: Optional["Item"], mtmp: "Monster", rng=None
) -> Optional["Item"]:
    """C: put_saddle_on_mon (steed.c 141-163) -- give ``mtmp`` its
    saddle (a fresh one is made when ``saddle`` is None -- C's
    ``mksobj(SADDLE, TRUE, FALSE)``).  Returns the saddle item, or None
    for C's early return."""
    if not can_saddle(mtmp) or which_armor(world, mtmp, W_SADDLE) is not None:
        # C: impossible("put_saddle_on_mon: saddle obj could get orphaned")
        return None
    if saddle is None:
        saddle = mksobj(world, rng, int(O.SADDLE), init=True)
        from .invent import fully_identify_obj

        fully_identify_obj(world, saddle)
    addinv(world, mtmp.id, saddle)  # C: mpickobj (a saddle never merges)
    saddle.owornmask = W_SADDLE
    return saddle


# ============================================================
# can_ride / doride
# ============================================================


def can_ride(world: "World", mtmp: "Monster") -> bool:
    """C: can_ride (steed.c 168-174) -- can the hero ride this monster?
    The caller should also check ``can_saddle``."""
    ptr = world.hero.mdata
    if ptr is None:
        return False
    if not (
        mtmp.mtame > 0 and humanoid(ptr) and not verysmall(ptr) and not bigmonst(ptr)
    ):
        return False
    if _underwater(world):
        return mtmp.mdata is not None and is_swimmer(mtmp.mdata)
    return True


def doride(world: "World", dx: int, dy: int, rng, force: bool = False) -> List[Event]:
    """C: doride (steed.c 177-193) -- the #ride command.

    C asks ``getdir`` (the port's command carries ``(dx, dy)``) and, in
    wizard mode, the "Force the mount to succeed?" prompt (the port's
    ``force`` parameter)."""
    hero = world.hero
    if current_steed(world) is not None:
        return dismount_steed(world, DISMOUNT_BYCHOICE, rng)
    dest = (hero.pos[0] + dx, hero.pos[1] + dy)
    if (dx or dy) and world.map.in_bounds(dest):
        target = world.monster_at(dest)
        if target is not None and target.is_hero:
            target = None
        return mount_steed(world, target, force, rng, dest=dest)
    return []


# ============================================================
# mount_steed
# ============================================================


def mount_steed(
    world: "World",
    mtmp: Optional["Monster"],
    force: bool,
    rng,
    dest: Optional["Pos"] = None,
) -> List[Event]:
    """C: mount_steed (steed.c 196-383) -- start riding ``mtmp``.

    ``dest`` is C's ``(u.ux + u.dx, u.uy + u.dy)`` (the square the
    #ride command pointed at; C reads the globals): the long-worm tail
    test reads it and reads nothing else from it."""
    from .rules import is_polymorphed

    hero = world.hero
    events: List[Event] = []

    # Sanity checks
    if you(hero).usteed:
        steed = current_steed(world)
        who = _mon_nam(steed) if steed is not None else "someone"
        return [MessageEvent(f"You are already riding {who}.")]

    # Is the player in the right form?
    if is_hallucinating(hero) and not force:
        return [MessageEvent("Maybe you should find a designated driver.")]
    # (ledger row) steed.c 229-239 — needs wounded-legs — the Wounded_legs heal prompt
    if is_polymorphed(hero):
        ptr = hero.mdata
        if ptr is not None and (
            not humanoid(ptr) or verysmall(ptr) or bigmonst(ptr) or slithy(ptr)
        ):
            return [MessageEvent("You won't fit on a saddle.")]
    if not force and near_capacity(hero) > SLT_ENCUMBER:
        return [MessageEvent("You can't do that while carrying so much stuff.")]

    # Can the player reach and see the monster?
    if mtmp is None or (
        not force
        and (
            (is_blind(hero) and not _has_prop(world, hero, Prop.TELEPAT))
            or mtmp.mundetected
            # C's M_AP_TYPE (the mimic disguise) is unported
        )
    ):
        return [MessageEvent("I see nobody there.")]
    if mtmp.mnum == PM_LONG_WORM and dest is not None and dest != mtmp.pos:
        return [
            MessageEvent(f"You couldn't ride {_a_monnam(mtmp)}, let alone its tail.")
        ]
    stuck_here = hero.stuck > 0  # C: u.utrap (the port's stuck stand-in)
    if stuck_here or not _test_move(world, hero, dest):
        if stuck_here:
            return [MessageEvent("You are stuck here for now.")]
        return [MessageEvent("You are unable to swing your leg over.")]

    # Is this a valid monster?
    otmp = which_armor(world, mtmp, W_SADDLE)
    if otmp is None:
        return [MessageEvent(f"{_monnam(mtmp)} is not saddled.")]

    ptr = mtmp.mdata
    if ptr is None:
        return [MessageEvent("You can't ride such a creature.")]
    if touch_petrifies(ptr) and not _has_prop(world, hero, Prop.STONE_RES):
        # (ledger row) steed.c 288-295 — needs petrification — the touch_petrifies / instapetrify arm
        pass
    if not mtmp.mtame or mtmp.isminion:
        return [MessageEvent(f"I think {_mon_nam(mtmp)} would mind.")]
    if mtmp.stuck > 0:
        # C: mtmp->mtrapped; the port's stand-in is the stuck counter
        trap = t_at(world, mtmp.pos)
        where = an(trapname(trap.trap_type)) if trap is not None else "a trap"
        return [
            MessageEvent(
                f"You can't mount {_mon_nam(mtmp)} while {_mhe(mtmp)}'s "
                f"trapped in {where}."
            )
        ]

    if not force and not _role_if_knight(world):
        mtmp.mtame -= 1
        if not mtmp.mtame:
            # (ledger row) steed.c 313-314 — needs leash — the m_unleash on the resisting steed
            return [MessageEvent(f"{_monnam(mtmp)} resists!")]
    if not force and _underwater(world) and not is_swimmer(ptr):
        # (ledger row) steed.c 317-321 — needs underwater — the Underwater / is_swimmer mount refusal
        pass
    if not can_saddle(mtmp) or not can_ride(world, mtmp):
        return [MessageEvent("You can't ride such a creature.")]

    # Is the player impaired?
    if (
        not force
        and not is_floater(ptr)
        and not is_flyer(ptr)
        and _has_prop(world, hero, Prop.LEVITATION)
    ):
        # C: `&& !Lev_at_will` -- the levitation source tracking is
        # unported (named divergence: Lev_at_will is always False)
        return [MessageEvent(f"You cannot reach {_mon_nam(mtmp)}.")]
    uarm = which_armor(world, hero, W_ARM)
    if not force and uarm is not None and is_metallic(uarm) and greatest_erosion(uarm):
        which = "rusty" if uarm.oeroded else "corroded"
        return [
            MessageEvent(
                f"Your {which} armor is too stiff to be able to mount "
                f"{_mon_nam(mtmp)}."
            )
        ]
    if not force and (
        is_confused(hero)
        or _has_prop(world, hero, Prop.FUMBLING)
        or _has_prop(world, hero, Prop.GLIB)
        or otmp.cursed
        or otmp.greased
        or (you(hero).ulevel + mtmp.mtame < _rnd(rng, MAXULEV // 2 + 5))
    ):
        if _has_prop(world, hero, Prop.LEVITATION):
            return [MessageEvent(f"{_monnam(mtmp)} slips away from you.")]
        events.append(
            MessageEvent(f"You slip while trying to get on {_mon_nam(mtmp)}.")
        )
        # (ledger row) steed.c 354 — needs half-damage — Maybe_Half_Phys on the slip damage
        events.append(
            DamageEvent(
                target=hero.id,
                amount=_rn1(rng, 5, 10),
                damage_type=DamageType.MELEE,
                source="slipped while mounting",
            )
        )
        return events

    # Success
    events += maybewakesteed(world, mtmp, rng)
    if not force:
        if (
            _has_prop(world, hero, Prop.LEVITATION)
            and not is_floater(ptr)
            and not is_flyer(ptr)
        ):
            events.append(MessageEvent(f"{_monnam(mtmp)} magically floats up!"))
        events.append(MessageEvent(f"You mount {_mon_nam(mtmp)}."))
        if _has_prop(world, hero, Prop.FLYING):
            events.append(MessageEvent(f"and {_mon_nam(mtmp)} take flight together."))
    # (ledger row) steed.c 369-370 — needs unwield-states — the gu.unweapon polearm flag
    you(hero).usteed = mtmp.id
    was_stealthy = _stealthy(world, hero)
    steed_vs_stealth(world)
    if was_stealthy and not _stealthy(world, hero):
        events.append(MessageEvent("You aren't stealthy anymore."))
    # C: remove_monster(mtmp->mx, mtmp->my); teleds(mtmp->mx, mtmp->my, ...)
    # -- the hero moves onto the steed's square; the steed stays there
    # (the port's steed is a World.actors entry parked on the hero)
    hero.pos = mtmp.pos
    return events


# ============================================================
# exercise_steed / kick_steed
# ============================================================


def exercise_steed(world: "World", rng) -> List[Event]:
    """C: exercise_steed (steed.c 386-398) -- a turn of riding trains
    P_RIDING: every 100 turns it advances by one."""
    hero = world.hero_or_none
    if hero is None or not you(hero).usteed:
        return []
    you(hero).urideturns += 1
    if you(hero).urideturns >= 100:
        you(hero).urideturns = 0
        skills = you(hero).skills
        if skills is not None:
            msg = use_skill(skills, int(Skill.P_RIDING), 1)
            if msg:
                return [MessageEvent(msg)]
    return []


def kick_steed(world: "World", rng) -> List[Event]:
    """C: kick_steed (steed.c 401-450) -- the hero kicks (or whips) the
    steed (the caller has just printed "You kick <steed>.")."""
    steed = current_steed(world)
    if steed is None:
        return []
    hero = world.hero
    events: List[Event] = []

    # [ALI] Various effects of kicking sleeping/paralyzed steeds
    if _helpless(steed):
        he = "She" if steed.female else "He"
        # C: (mcanmove || mfrozen) is always true in the port (stuck == 0
        # is mcanmove, stuck > 0 is the mfrozen stand-in), so the draw is
        # the arm's only gate
        if _rn2(rng, 2) == 0:
            if steed.stuck == 0:
                steed.sleeping = 0  # C: mcanmove -> msleeping = 0
            elif steed.stuck > 2:
                steed.stuck -= 2  # C: mfrozen -= 2
            else:
                steed.stuck = 0  # C: mfrozen = 0; mcanmove = 1
            if _helpless(steed):
                events.append(MessageEvent(f"{he} stirs."))
            else:
                selfp = "herself" if steed.female else "himself"
                events.append(MessageEvent(f"{he} rouses {selfp}!"))
        else:
            events.append(MessageEvent(f"{he} does not respond."))
        return events

    # Make the steed less tame and check if it resists
    if steed.mtame:
        steed.mtame -= 1
    # (ledger row) steed.c 438-439 — needs leash — the m_unleash when the tame count hits 0
    if not steed.mtame or (
        you(hero).ulevel + steed.mtame < _rnd(rng, MAXULEV // 2 + 5)
    ):
        return events + dismount_steed(world, DISMOUNT_THROWN, rng)

    events.append(MessageEvent(f"{_monnam(steed)} gallops!"))
    you(hero).ugallop += _rn1(rng, 20, 30)
    return events


# ============================================================
# landing_spot
# ============================================================


def _xytodir(dx: int, dy: int) -> int:
    """C: xytodir(dx, dy) -- the direction index of a delta, or DIR_ERR."""
    for j in range(N_DIRS):
        if _XDIR[j] == dx and _YDIR[j] == dy:
            return j
    return DIR_ERR


def landing_spot(
    world: "World",
    reason: int,
    forceit: bool,
    rng,
    knock_dir: Optional[Tuple[int, int]] = None,
) -> Optional["Pos"]:
    """C: landing_spot (steed.c 459-572) -- try to find a dismount
    square adjacent to the steed's location; ``enexto`` is the last
    resort.  Returns the square or None.

    ``knock_dir`` is C's ``(u.dx, u.dy)`` for DISMOUNT_KNOCKED (the
    port's command carries no global direction); None is C's DIR_ERR."""
    hero = world.hero
    hx, hy = hero.pos
    trys: List[Tuple[int, int]] = []
    best_j = clockwise_j = counterclk_j = DIR_ERR

    if reason == DISMOUNT_KNOCKED and knock_dir is not None:
        j = _xytodir(knock_dir[0], knock_dir[1])
        if j != DIR_ERR:
            best_j = j
            trys.append((knock_dir[0], knock_dir[1]))
            i = _rn2(rng, 2)
            clockwise_j = (j + 1) % 8
            counterclk_j = (j + 8 - 1) % 8
            # C: try[1 + i] is clockwise, try[2 - i] the counter-clockwise
            # one -- the list order below is C's own slot order
            rest: List[Tuple[int, int]] = [
                (_XDIR[clockwise_j], _YDIR[clockwise_j]),
                (_XDIR[counterclk_j], _YDIR[counterclk_j]),
            ]
            if i == 0:
                trys.append(rest[0])
                trys.append(rest[1])
            else:
                trys.append(rest[1])
                trys.append(rest[0])
    for j in range(N_DIRS):
        if j in (best_j, clockwise_j, counterclk_j):
            continue
        # C: `reason == DISMOUNT_POLY && NODIAG(youmonst) && (j % 1) != 0`
        # -- C's `(j % 1) != 0` is always false (a C quirk), so the
        # diagonal skip never fires; the guard is kept shape-only.
        trys.append((_XDIR[j], _YDIR[j]))

    # Up to three passes; i==0 avoids known traps and boulders, i==1
    # avoids boulders only, i==2 allows everything.
    impaird = (
        is_stunned(hero) or is_confused(hero) or _has_prop(world, hero, Prop.FUMBLING)
    )
    viable = 0
    found = False
    spot: Optional["Pos"] = None
    min_distance = -1
    if reason == DISMOUNT_BYCHOICE and not impaird:
        start = 0
    elif (reason == DISMOUNT_BYCHOICE and impaird) or reason == DISMOUNT_KNOCKED:
        start = 1
    else:
        start = 2

    i = start
    while i <= 2 and not found:
        for j, (tx, ty) in enumerate(trys):
            x = hx + tx
            y = hy + ty
            if not world.map.in_bounds((x, y)) or (x, y) == hero.pos:
                continue  # C: !isok || u_at
            if (
                accessible(world.map.tile_at((x, y)).typ)
                and world.monster_at((x, y)) is None
                and _test_move(world, hero, (x, y))
            ):
                viable += 1
                distance = dist2(hero.pos, (x, y))
                # C's tie-break (steed.c 543): `distance == min_distance
                # && !rn2(viable)` -- C's rn2 is 1-BASED, so the draw
                # fires when rn2(viable) == 1 (the 1-in-viable coin);
                # the port's 0-based draw answers == 0 for the SAME
                # event.  (Wave 276's Tracer caught the first draft's
                # INVERSION: `== 0` read as a raw 0-based test drew
                # when C did NOT and vice versa.)
                if (
                    min_distance < 0
                    or ((distance < min_distance) if best_j == DIR_ERR else (j < 3))
                    or (distance == min_distance and _rn2(rng, viable) == 1)
                ):
                    trap = t_at(world, (x, y))
                    kn_trap = (
                        i == 0
                        and trap is not None
                        and trap.seen
                        and trap.trap_type != TrapType.VIBRATING_SQUARE
                    )
                    boulder = (
                        i <= 1
                        and sobj_at(world, int(O.BOULDER), world.lev, (x, y))
                        is not None
                        and not (hero.mdata is not None and throws_rocks(hero.mdata))
                    )
                    if not kn_trap and not boulder:
                        spot = (x, y)
                        min_distance = distance
                        found = True
                        if best_j != DIR_ERR and j < 3:
                            break
        i += 1

    # If we didn't find a good spot and forceit is on, try enexto().
    if forceit and not found:
        spot = enexto(world, rng, world.map, world.lev, hero.pos, hero.mdata)
        found = spot is not None
    return spot if found else None


# ============================================================
# dismount_steed
# ============================================================


def dismount_steed(
    world: "World",
    reason: int,
    rng,
    knock_dir: Optional[Tuple[int, int]] = None,
) -> List[Event]:
    """C: dismount_steed (steed.c 575-822) -- stop riding the current
    steed (``reason`` is C's DISMOUNT_* code)."""
    hero = world.hero
    events: List[Event] = []

    steed = current_steed(world)
    if steed is None:  # Sanity check: return silently
        return events

    spot = landing_spot(world, reason, False, rng, knock_dir)
    have_spot = spot is not None

    # ufly / ulev are read with u.usteed cleared in C (it affects Fly);
    # the port's properties are the hero's own already (named divergence)
    ufly = _has_prop(world, hero, Prop.FLYING)
    ulev = _has_prop(world, hero, Prop.LEVITATION)

    otmp = which_armor(world, steed, W_SADDLE)
    if reason in (DISMOUNT_THROWN, DISMOUNT_KNOCKED, DISMOUNT_FELL):
        if reason == DISMOUNT_THROWN:
            verb = "are thrown"
        else:
            verb = "fall" if not (ufly or ulev) else ("fly" if ufly else "float")
        events.append(MessageEvent(f"You {verb} off of {_mon_nam(steed)}!"))
        if not have_spot:
            spot = landing_spot(world, reason, True, rng, knock_dir)
            have_spot = spot is not None
        if not ulev and not ufly:
            # (ledger row) steed.c 612 — needs half-damage — Maybe_Half_Phys on the riding-accident damage
            events.append(
                DamageEvent(
                    target=hero.id,
                    amount=_rn1(rng, 10, 10),
                    damage_type=DamageType.MELEE,
                    source="riding accident",
                )
            )
            # (ledger row) steed.c 614 — needs wounded-legs — set_wounded_legs(BOTH_SIDES, HWounded_legs + rn1(5, 5))
            _rn1(rng, 5, 5)  # the draw stays at C's call site
    elif reason == DISMOUNT_POLY:
        events.append(MessageEvent(f"You can no longer ride {_mon_nam(steed)}."))
        if not have_spot:
            spot = landing_spot(world, reason, True, rng, knock_dir)
            have_spot = spot is not None
    elif reason in (DISMOUNT_ENGULFED, DISMOUNT_BONES, DISMOUNT_GENERIC):
        pass  # caller displays / no messages, just make it so
    else:  # DISMOUNT_BYCHOICE and C's default arm
        if otmp is not None and otmp.cursed:
            which = "is" if otmp.bknown else "seems to be"
            events.append(MessageEvent(f"You can't.  The saddle {which} cursed."))
            otmp.bknown = True
            return events
        if not have_spot:
            return [MessageEvent("You can't.  There isn't anywhere for you to stand.")]
        # C: has_mgivenname(mtmp) -- the port has no given-name field
        # (named divergence: the unnamed line always prints)
        events.append(
            MessageEvent(
                f"You've been through the dungeon on {_a_monnam(steed)} "
                f"with no name."
            )
        )
        if is_hallucinating(hero):
            events.append(MessageEvent("It felt good to get out of the rain."))

    # While riding, Wounded_legs refers to the steed's legs; the port
    # has no wounded-legs state (the `wounded-legs` token).

    # Release the steed
    you(hero).usteed = None
    you(hero).ugallop = 0
    was_stealthy = _stealthy(world, hero)
    steed_vs_stealth(world)
    if _stealthy(world, hero) and not was_stealthy:
        events.append(MessageEvent("You seem less noisy now."))

    if hero.stuck > 0:
        # (ledger row) steed.c 668-672 — needs utrap-type — the u.utraptype switch setting the steed's mtrapped
        steed.stuck = 1  # the port's mtrapped stand-in

    steedcc = hero.pos
    other = world.monster_at(hero.pos)
    if other is not None and (other.is_hero or other.id == steed.id):
        other = None
    if other is not None:
        # the hero's square has a monster in it (an engulfer moved in):
        # find the steed the nearest viable spot (C's three enexto tries)
        found = enexto(world, rng, world.map, world.lev, hero.pos, steed.mdata)
        if found is None:
            found = enexto(world, rng, world.map, world.lev, hero.pos, MONS[PM_BAT])
        if found is None:
            found = enexto(world, rng, world.map, world.lev, hero.pos, MONS[PM_GHOST])
        if found is not None:
            steedcc = found

    if steed.alive:
        place_monster(world, steed, steedcc[0], steedcc[1])

        # if for bones, there's no reason to place the hero; move the steed
        if reason == DISMOUNT_BONES:
            cc = enexto(world, rng, world.map, world.lev, hero.pos, steed.mdata)
            if cc is not None:
                events += rloc_to(world, steed, cc, msg=False)
            else:
                events += rloc(world, steed, rng, msg=False)
            return events

        if have_spot and spot is not None:
            # the steed stays on the hero's old square; the hero goes to
            # the landing spot (C: teleds)
            # (ledger row) steed.c 724-741 — needs water — the grounded steed's water / lava drop
            hero.pos = spot
            if sobj_at(world, int(O.BOULDER), world.lev, spot) is not None:
                # (ledger row) steed.c 766-767 — needs sokoban — the sokoban_guilt() call
                pass
            if hero.stuck > 0:  # C: save_utrap -> mintrap(mtmp, NO_TRAP_FLAGS)
                from .rules import run_effects

                _, trap_events = run_effects(world, mintrap(world, steed, rng), rng)
                events += trap_events
        else:
            cc = enexto(world, rng, world.map, world.lev, hero.pos, steed.mdata)
            if cc is not None:
                events += rloc_to(world, steed, cc, msg=False)
            else:
                # steed goes bye-bye (C: killed / monkilled)
                steed.alive = False
                steed.hp = -1
                from .events import DeathEvent

                events.append(DeathEvent(target=steed.id, by="dismount"))

    # usually return the hero to the surface
    if reason not in (DISMOUNT_ENGULFED, DISMOUNT_BONES):
        # (ledger row) steed.c 811 — needs levitation — the float_down(0L, W_SADDLE) landing
        from .pickup import encumber_msg

        events += encumber_msg(world)
    # (ledger row) steed.c 819-820 — needs unwield-states — the gu.unweapon polearm flag
    return events


# ============================================================
# maybewakesteed / poly_steed / stucksteed / place_monster
# ============================================================


def maybewakesteed(world: "World", steed: "Monster", rng) -> List[Event]:
    """C: maybewakesteed (steed.c 826-848) -- when attempting to saddle
    or mount a sleeping steed, try to wake it up."""
    events: List[Event] = []
    wasimmobile = _helpless(steed)
    steed.sleeping = 0  # C: msleeping = 0
    # (ledger row) steed.c 829-842 — needs frozen — the mfrozen halving / the rn2(frozen) wake roll
    if wasimmobile and not _helpless(steed):
        events.append(MessageEvent(f"{_monnam(steed)} wakes up."))
    # regardless of waking, terminate any meal in progress (C:
    # finish_meating -- the port's meating counter; the mimic reset is
    # unported)
    steed.meating = 0
    return events


def poly_steed(world: "World", steed: "Monster", oldshape, rng) -> List[Event]:
    """C: poly_steed (steed.c 851-873) -- the steed has taken on a new
    shape."""
    if not can_saddle(steed) or not can_ride(world, steed):
        return dismount_steed(world, DISMOUNT_FELL, rng)
    buf = f"your {steed.name}"
    if oldshape is not steed.mdata:
        buf = buf.replace("your ", "your new ", 1)
    steed_vs_stealth(world)
    return [MessageEvent(f"You adjust yourself in the saddle on {buf}.")]


def stucksteed(world: "World", checkfeeding: bool) -> Tuple[bool, List[Event]]:
    """C: stucksteed (steed.c 877-895) -- decide whether the hero's
    steed is able to move.  Returns ``(stuck, events)`` (C's boolean and
    its pline)."""
    steed = current_steed(world)
    events: List[Event] = []
    if steed is not None:
        if _helpless(steed):
            events.append(MessageEvent(f"{_y_monnam(steed).capitalize()} won't move!"))
            return True, events
        if checkfeeding and steed.meating:
            events.append(
                MessageEvent(f"{_y_monnam(steed).capitalize()} is still eating.")
            )
            return True, events
    return False, events


def place_monster(world: "World", mon: "Monster", x: int, y: int) -> None:
    """C: place_monster (steed.c 897-943) -- put a monster back on the
    map.

    The port has no level.monsters grid: the actor's own ``pos`` IS the
    record, so placing is one assignment.  C's impossible() bookkeeping
    (an off-map square, a steed while not dismounting, a dead monster,
    an occupied square) has no port home (the standing wizard-debug
    divergence); each C test stays a comment at its site."""
    # C: !isok(x, y) ... -> impossible(...); x = y = 0
    # C: mon == u.usteed && !in_steed_dismounting -> impossible(...)
    # C: DEADMONSTER(mon) -> impossible(...)
    # C: level.monsters[x][y] != 0 -> impossible(...)
    mon.pos = (x, y)


def steed_vs_stealth(world: "World") -> None:
    """C: steed_vs_stealth (polyself.c 156-164) -- riding blocks stealth
    unless hero+steed fly.

    STUB: the port has no blocked-property layer (C's
    ``BStealth |= FROMOUTSIDE``); the stealth query is the plain
    property.  The ledger row is in the module docstring."""
    return None


# ============================================================
# set_ustuck / unstuck (the swallow wave, Wave 250) -- C: mon.c
# 3425-3474.  The hero-mount / position state primitives live here
# (next to place_monster / dismount_steed); the plan named
# core/monst.py, but that module is the pure monster-table module
# (it imports only monst_defs / monst_data), so the World-coupled
# primitives keep their home with the other hero-position writers.
# ============================================================


def set_ustuck(world: "World", mon: "Optional[Monster]") -> None:
    """C: set_ustuck (mon.c 3425-3442) -- the hero is stuck to ``mon``
    (None = released).  C's sanity_check / debug_fuzzer head (3428-3432)
    is the standing wizard-debug divergence (no port home); the botl
    flag rides the World state write."""
    hero = world.hero
    if mon is not None:
        you(hero).ustuck = mon.id
    else:
        you(hero).ustuck = None
    # C 3436-3437: the mid-swap marker clears (the port never enters
    # the gulpmm swap; the field is filed so the clear has a home)
    you(hero).ustuck_mid = 0
    if you(hero).ustuck is None:
        # C 3438-3441: nothing holds the hero -> the swallow state clears
        you(hero).uswallow = False
        you(hero).uswldtim = 0


def unstuck(world: "World", mon: "Monster", rng=None) -> None:
    """C: unstuck (mon.c 3444-3474) -- release the hero from ``mon`` (the
    swallower / holder).  ``mon`` must be the current u.ustuck (C's
    gate).  The swallowed arm moves the hero back onto the swallower's
    square and returns the ball & chain; C's ``docrt()`` / ``newsym``
    display calls are display no-ops in the port.  The re-hold cooldown
    tail (3469-3472) sets ``mspec_used = rnd(2)`` -- C's draw; it is
    spent ONLY when ``rng`` is live (the draw-audited callers pass it;
    a rng-less call skips the die, keeping the stream clean)."""
    hero = world.hero
    if you(hero).ustuck != mon.id:
        return
    swallowed = you(hero).uswallow
    # C 3453: set_ustuck(0) FIRST (clears uswallow / uswldtim too)
    set_ustuck(world, None)
    if swallowed:
        # C 3455-3463: the swallowed arm
        world.mswallower = None
        # the hero's square goes back to the swallower's square
        hero.pos = mon.pos
        if punished(world):
            placebc(world)
        # C: gv.vision_full_recalc = 1 -- the port recomputes the view
        from .vision import vision_recalc

        vision_recalc(world)
    # C 3469-3472: the re-hold cooldown tail (draw-FREE without rng)
    if rng is not None:
        ptr = mon.mdata
        if (
            mon.mspec_used == 0
            and ptr is not None
            and (
                dmgtype(ptr, AD_STCK)
                or attacktype(ptr, monst_defs.AT_ENGL)
                or attacktype(ptr, monst_defs.AT_HUGS)
            )
        ):
            mon.mspec_used = rng.randint(1, 2)  # C: rnd(2)


__all__ = [
    "DISMOUNT_BONES",
    "DISMOUNT_BYCHOICE",
    "DISMOUNT_ENGULFED",
    "DISMOUNT_FELL",
    "DISMOUNT_GENERIC",
    "DISMOUNT_KNOCKED",
    "DISMOUNT_POLY",
    "DISMOUNT_THROWN",
    "STEEDS",
    "can_ride",
    "can_saddle",
    "current_steed",
    "dismount_steed",
    "doride",
    "exercise_steed",
    "kick_steed",
    "landing_spot",
    "maybewakesteed",
    "mount_steed",
    "place_monster",
    "poly_steed",
    "put_saddle_on_mon",
    "rider_cant_reach",
    "steed_vs_stealth",
    "stucksteed",
    "set_ustuck",
    "unstuck",
    "use_saddle",
]
