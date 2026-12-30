"""Player commands: the only input the simulation accepts."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional, Tuple, Union

from .types import Direction, WandType

if TYPE_CHECKING:
    from .getpos import GetposResult


@dataclass(frozen=True)
class MoveCommand:
    dx: int
    dy: int


@dataclass(frozen=True)
class WaitCommand:
    """A deliberate pass: no trap re-roll (unlike the old demo, where
    pressing enter re-rolled the trap under the hero's feet)."""


@dataclass(frozen=True)
class ZapCommand:
    wand_type: WandType
    direction: Direction
    # C: u.dz -- the third (vertical) axis of getdir's answer.  C's
    # plain getdir (dozap 2667) binds only the 8 movement keys, so u.dz
    # is 0 for a zap and the vertical arm (zap_updown) is dead code in
    # stock C; the port threads the axis anyway (the ZapCommand.dz field
    # + use_wand's kwarg + the prompts' < / > keys) so the arm is
    # reachable and pinnable -- the recorded reachability divergence in
    # core.zap.zap_updown's docstring.  0 = lateral (C's only answer),
    # < 0 = up at the ceiling, > 0 = down at your feet.
    dz: int = 0


@dataclass(frozen=True)
class QuaffCommand:
    item_id: str


@dataclass(frozen=True)
class CastCommand:
    book_id: str
    direction: Optional[Direction] = (
        None  # None = self (C: 'C' / 'c' -- the zapyourself
    )
    # path -- a directional spell cast without a direction hits the
    # caster; the self effects (healing, teleport, cancellation) need
    # no direction at all)
    coord: Optional["GetposResult"] = None  # C: throwspell's getpos
    # answer for the skilled fireball / cone-of-cold arm (spell.c
    # 1654-1702): the front-end asks the COORD question and hands the
    # GetposResult down, the ReadCommand.coord precedent; None is the
    # unskilled / ESC arm


@dataclass(frozen=True)
class ReadCommand:
    """Read a scroll (C: 'R' / 'r' -- doread).

    ``coord`` is C's getpos answer for the three coordinate-prompting
    scrolls (the blessed scroll of fire, the stinking cloud and the
    controlled teleport): the front-end asked after getobj chose the
    scroll (``scrolls.scroll_coord_prompt`` /
    ``teleport.scrolltele_prompt``) and hands the ``GetposResult``
    down to ``scrolls.read_scroll``; None keeps each effect's
    documented collapse to the hero's own square.

    ``answer`` is C's getlin answer for a genocide scroll (the class
    prompt for a blessed read, the species prompt otherwise): the
    front-end asked after getobj chose the scroll
    (``scrolls.genocide_prompt``) and hands the typed line down;
    None keeps the decision-5 collapse (the band-scan pick / the
    cursed ``rndmonst`` free pass)."""

    item_id: str
    coord: Optional["GetposResult"] = None
    answer: Optional[str] = None


@dataclass(frozen=True)
class EatCommand:
    """Eat a carried food (C: 'e' -- doeat)."""

    item_id: str


@dataclass(frozen=True)
class WearCommand:
    """Wear / put on an armor, ring or amulet (C: 'W' and 'P' both
    funnel into accessory_or_armor_on -- one command pair, PLAN-ARMOR.md
    decision 5)."""

    item_id: str


@dataclass(frozen=True)
class TakeOffCommand:
    """Take off / remove an armor, ring or amulet (C: 'T' and 'R' both
    funnel into armor_or_accessory_off)."""

    item_id: str


@dataclass(frozen=True)
class PickupCommand:
    """Pick up the item(s) on the hero's tile (C: 'g' -> pickup(0),
    ',' -> the whole pile; PLAN-PICKUP.md phase A).

    ``all``: False (default) takes the topmost object only ('g'); True
    (',') takes everything on the square in one turn, one line per
    object (C's per-object loop, pickup.c 841-889).
    """

    all: bool = False


@dataclass(frozen=True)
class ListCommand:
    """Show an inventory listing (C: the display half of src/invent.c).

    ``what`` is the key that asked for it: ``i`` for the whole pack
    (C: ddoinv), one of the class glyphs ``) [ " = (`` for that one
    class (C: dotypeinv without its prompt), ``*`` for what is being
    worn or wielded (C: doprinuse) and ``$`` for the wallet (C:
    doprgold).

    A listing is a RENDER, not an action: it costs no turn (C: those
    commands return ECMD_OK), so ``core.step`` answers it with no
    events and no state change, and the console draws it through
    core.invent's formatters -- the core has no window to write to.
    """

    what: str


@dataclass(frozen=True)
class StairsCommand:
    """Use the staircase under the hero (C: '>' -> dodown, '<' ->
    doup -- two C functions with one shared skeleton, collapsed into
    one command; PLAN-STAIRS.md decision 2).  ``up`` is True for the
    '<' command."""

    up: bool


@dataclass(frozen=True)
class CloseCommand:
    """Close the door one step in the given direction (C: 'c' ->
    doclose, src/lock.c).  There is no OpenCommand: walking into a
    closed door opens it (C: the domove() case), so 'o' would be
    redundant.  The demo front-end binds this to 'x' because 'c'
    already casts a spell."""

    dx: int
    dy: int


@dataclass(frozen=True)
class KickCommand:
    """Kick the square one step in the given direction (C: '#kick' ->
    dokick, src/dokick.c; PLAN-KICK.md phase A).

    C asks nothing but the direction (no getobj), so the front-ends
    bind the command to C's own extended-command spelling with a
    DIRECTION question behind it (``ui/prompts.py``).  The kick breaks
    a locked or closed door (D_BROKEN), springs a trapped one, uncovers
    a secret door or corridor, kicks monsters and floor objects, and
    hurts the hero's foot against anything else.  A turn is spent, as
    in C (the ECMD_TIME of dokick; the house rule spends it on the
    refusals too, which are unreachable for the human hero).

    ``confirm`` answers C's "Kick your steed?" yn_function (dokick.c
    1274, default 'y') -- asked by the front-end ONLY while the hero
    is mounted (Wave 276).  ``True`` kicks the steed (``kick_steed``,
    steed.c 401-450, ECMD_TIME); ``False`` is C's ECMD_OK (no turn,
    the direction keystroke cancelled).  A non-mounted hero ignores
    the field, so the existing pins keep their two-field shape.
    """

    dx: int
    dy: int
    confirm: bool = True


@dataclass(frozen=True)
class ApplyCommand:
    """Apply a carried tool (C: 'a' -> doapply -> pick_lock, src/lock.c;
    PLAN-KICK.md phase B) -- the lock-tool branch: the skeleton key,
    the lock pick and the credit card (C's other apply branches -- the
    wand / book / coin / blindfold / container / grease / axe / tinning
    / leash / saddle / whistle arms, apply.c 4235-4310 -- are named
    skips in core.lock's docstring).

    ``item_id`` is the console's getobj answer (C's getobj("use or
    apply", apply_ok) half); a non-lock tool never gets here (the
    ladder refuses it with C's apply.c 4209 line, and the core's own
    guard is C's ``impossible()``).  ``(dx, dy)`` is the target square
    (C: get_adjacent_loc -> getdir); (0, 0) is getdir's SELF -- C's
    NHKF_GETDIR_SELF, cmd.c 4029-4031 -- which reaches pick_lock's
    container branch (the box under the hero's feet).  ``confirm`` is
    the ynq answer ("Unlock it?" / "There is a chest here; unlock its
    lock?" -- the console asks, C's qbuf text from
    core.lock.apply_question): False is C's 'n', the core's silent
    no-op.  A turn is spent, as in C (the ECMD_TIME of doapply; the
    house rule spends it on the refusals too).
    """

    item_id: str
    dx: int = 0
    dy: int = 0
    confirm: bool = True
    # the magic-marker write ladder (C: dowrite, write.c 73-385;
    # PLAN-ITEMS phase G): ``paper_id`` is C's getobj("write on",
    # write_ok) answer and ``write_text`` C's getlin answer.  Both None
    # = the bare marker apply (the front-end has not asked yet); a
    # paper with no text is C's getlin cancel (ECMD_TIME).
    paper_id: Optional[str] = None
    write_text: Optional[str] = None


@dataclass(frozen=True)
class SearchCommand:
    """Search the eight squares around the hero (C: 's' -> dosearch,
    src/detect.c; core.detect).

    A secret door or secret corridor in the ring may be found ("You
    find a hidden door." / "You find a hidden passage."), and so may an
    unseen trap.  C asks nothing before searching -- dosearch takes no
    getobj / getdir -- so both front-ends bind the key directly.  A turn
    is spent (C: the ECMD_TIME of dosearch), which is the risk of
    feeling along a wall with monsters awake.
    """


@dataclass(frozen=True)
class PrayCommand:
    """Pray at the shrine (C: '#pray' -> dopray, src/pray.c).  The
    prayer system is not ported (PLAN-SPECIAL-ROOMS.md §2.6), so
    core.step answers the turn with the refusal line (core.priest).
    A turn is spent, as C's command does."""


@dataclass(frozen=True)
class OfferCommand:
    """Offer to the shrine (C: '#offer' -> doffer, src/pray.c).  The
    refusal, as PrayCommand; a turn is spent."""


@dataclass(frozen=True)
class PayCommand:
    """Pay the shopkeeper's bill (C: 'p' -> dopay, src/shk.c).

    Simplified to pay-all (PLAN-SPECIAL-ROOMS.md phase 4b): the hero pays
    every item on the bill of the shop they stand in, no itemized menu.
    A turn is spent.
    """


@dataclass(frozen=True)
class TalkCommand:
    """Talk (C: 't' -> dotal, src/talk.c), reduced to the shopkeeper half.

    The target is the keeper of the shop the hero stands in, failing that
    a keeper adjacent to the hero; the keeper answers with its one-line
    comment (core.shk.shk_chat: the anger line, the bill total, the
    credit / robbery / business lines, the shoplifters fallback).
    A turn is spent, as C's talk does.
    """


@dataclass(frozen=True)
class ThrowCommand:
    """Throw a carried object (C: 't' -> dothrow, src/dothrow.c;
    PLAN-THROW.md phase B).

    ``item_id`` is the console's getobj answer (C's getobj("throw",
    throw_ok) half): the bare `t` prompt resolves it in the console,
    and a stale / missing id is the core's refusal line.  ``(dx, dy,
    dz)`` is the direction the prompt answered (C: u.dx / u.dy / u.
    dz -- the third axis is the throw's up / down, which the 8-way
    Direction has no room for, §3.7): dz 0 is the bhit line, dz < 0
    up at the ceiling and dz > 0 down at your feet (phase E's
    toss_up / hitfloor; phase B lands both on the thrower's own
    square).  ``shotlimit`` is C's gc.command_count (the `3t` count
    prefix, PLAN-THROW.md phase C): 0 means "no prefix", and the
    value clamps the volley (dothrow.c 237-238) and voices C's count
    line even for a single missile (243-248).  A turn is spent, as in
    C (the ECMD_TIME of throw_obj); the house rule spends it on the
    refusals too (the PLAN-DROP decision-11 line).
    """

    item_id: Optional[str] = None
    dx: int = 1
    dy: int = 0
    dz: int = 0
    shotlimit: int = 0


@dataclass(frozen=True)
class FireCommand:
    """Fire the quivered ammunition (C: 'f' -> dofire, src/dothrow.c
    468-586; PLAN-THROW.md phase D).

    C's dofire does NOT ask for an object: it fires ``uquiver``,
    filling the quiver with ``autoquiver`` (C 380-442) when it is
    empty, and the console's ``f<letter>`` spelling is the doquiver_core
    fallback (C 543-555) for the day the autoquiver finds nothing.
    ``item_id`` is that fallback's answer (C's doquiver_core item:
    the console resolves the letter, and the core readies it and
    throws in the same command); None is C's bare ``f``.  The port's
    `f` asks only the direction (the throw's third axis included, the
    §3.7 triple); ``(dx, dy, dz)`` is the same shape as ThrowCommand's
    (C's u.dx / u.dy / u.dz) and ``shotlimit`` is the same `3f` count
    prefix (C's gc.command_count, phase C's value rule).  A turn is
    spent, as in C (the ECMD_TIME of the throw; the house rule spends
    it on the refusals too).
    """

    item_id: Optional[str] = None
    dx: int = 1
    dy: int = 0
    dz: int = 0
    shotlimit: int = 0


@dataclass(frozen=True)
class WieldCommand:
    """Wield a weapon (C: 'w' -> dowield, src/wield.c; PLAN-DROP.md
    phase C).  ``item_id`` None is the hands entry: unwield ("You are
    bare handed.").  A turn is spent, as in C (the ECMD_TIME of
    ready_weapon); the house rule spends it on the refusals too.
    """

    item_id: Optional[str] = None


@dataclass(frozen=True)
class DropCommand:
    """Drop items (C: 'd' / 'D' -> dodrop / doddrop, src/do.c;
    PLAN-DROP.md phase A + B).  ``items`` is a SNAPSHOT of
    (item id, count) pairs -- the count 0 drops the whole stack, a
    count prefix splits the stack first (C: the getobj count, the
    split is core.mkobj.splitobj) -- and one command is one turn
    whether it carries one item or ten (C: the ECMD_TIME of drop(),
    spent once for the whole D batch, decision 3).  The tuple-of-
    -tuples shape (not a live list of Items) is the trap of
    PLAN-DROP.md §6: a useup / merge inside drop() must not
    invalidate the loop.  ``force`` is the corpse-paranoia answer
    (C: the better_not_try_to_drop_that ynq): the console asks the
    player and fills it in; a refusal without it is the core's
    message, so the path is testable without a prompt.
    """

    items: Tuple[Tuple[str, int], ...] = field(default_factory=tuple)
    force: bool = False


@dataclass(frozen=True)
class SwapCommand:
    """Swap the wielded and the alternate weapon (C: 'x' ->
    doswapweapon, src/wield.c; PLAN-DROP.md phase D).  A turn is
    spent, as in C.
    """


@dataclass(frozen=True)
class QuiverCommand:
    """Ready ammunition for firing (C: 'Q' -> dowieldquiver ->
    doquiver_core, src/wield.c; PLAN-DROP.md phase D).  ``item_id``
    None is the hands entry: empty the quiver ("You now have no
    ammunition readied.").  A turn is spent (the house rule; C's
    quiver is ordinarily ECMD_OK, except when it unwields the primary
    weapon or ends two-weapon combat).
    """

    item_id: Optional[str] = None


@dataclass(frozen=True)
class TwoWeaponCommand:
    """Toggle two-weapon combat (C: '#twoweapon' -> dotwoweapon,
    src/wield.c; PLAN-DROP.md phase E -- the console's 'X' key, there
    being no extended commands in the port).  A turn is spent (the
    house rule; C's off path is ECMD_OK).  core.uhitm keeps swinging
    one weapon -- the second attack is the combat wave's (decision
    10).
    """


@dataclass(frozen=True)
class TakeOffAllCommand:
    """Take off everything worn (C: 'A' -> doddoremarm, src/do_wear.c;
    PLAN-DROP.md phase F).  One turn for the whole loop (C charges
    one turn for the command; decision 11).  A cursed item reports
    and the loop continues -- C's doddoremarm order does not abort.
    """


@dataclass(frozen=True)
class RideCommand:
    """Mount the adjacent monster, or dismount (C: '#ride' -> doride,
    src/steed.c 177-193; Wave 202).

    C asks a direction (getdir) unless the hero is already riding, in
    which case the direction is ignored and the hero dismounts
    (DISMOUNT_BYCHOICE).  ``(dx, dy)`` is the direction answer; (0, 0)
    with no steed is C's ECMD_CANCEL (no target).  A turn is spent, as
    in C (the ECMD_TIME of doride).
    """

    dx: int = 0
    dy: int = 0


@dataclass(frozen=True)
class LookCommand:
    """Look at what is here (C: ':' -> dolook, src/invent.c
    4370-4383; PLAN-PICKUP.md phase E).

    C asks nothing (no getobj / getdir), so both front-ends bind the
    key directly.  C's own return is ECMD_OK -- an explicit look does
    NOT cost a turn (C's comment: "don't let MSGTYPE={norep,noshow}
    ... interfere with feedback from the look-here command"); the port
    follows, so ``core.step`` answers it like ListCommand (no events
    beyond the lines, no clock) and the front-end prints them without
    stepping.  C's obj_cnt 0 ("including all objects") is the port's
    ``core.pickup.dolook``.
    """


@dataclass(frozen=True)
class ContainerCommand:
    """Work a container (C: 'l' -> doloot -> use_container, src/pickup.c;
    PLAN-PICKUP.md phase C, decision 5: the console asks, the core
    selects).

    ``item_id`` is the container -- a CARRIED letter for the ``l<letter>``
    spelling, or the floor container the direction resolved (C's
    doloot_core looks at the square and the eight neighbours;
    ``container_at``, C 2027-2042).  ``(dx, dy)`` is the direction of
    the floor container (0, 0 is the hero's own square, C's getdir
    SELF); it is ignored when ``item_id`` is already a carried
    container.  ``action`` is C's use_container menu letter: ``"o"``
    (take out), ``"i"`` (put in) or ``"l"`` (look inside) -- C's
    yn_function / in_or_out_menu ladder (3081-3132) is the console's
    question (PLAN-PICKUP decision 5), and the core answers the one
    letter.  ``put_id`` is the "put in" object (C's getobj answer for
    the stash arm, 3183-3192); None for the other actions.  A turn is
    spent, as in C (the ECMD_TIME of use_container; the house rule
    spends it on the refusals too).
    """

    item_id: Optional[str] = None
    dx: int = 0
    dy: int = 0
    action: str = "l"
    put_id: Optional[str] = None


@dataclass(frozen=True)
class TeleportCommand:
    """The '#teleport' command (C: ^T -> dotele, src/teleport.c
    1033-1162; Wave 204).

    C's dotele reads the square under the hero (a teleportation trap)
    and the Teleportation intrinsic, then teleports through safe_teleds.

    ``destination`` is C's getlin answer for the controlled level
    teleport (C 1190-1291, PLAN-ITEMS phase P): the front-end asked the
    TEXT question (``teleport.teleport_control_prompt`` +
    ``ui.prompts.text_question``) and hands the line down; None keeps
    the horizontal teleport.  ``trigger`` is C's y_n answer for the
    level-teleporter trap under the hero (C 1046-1053): True runs
    ``level_tele_trap``, None / False falls through to the horizontal
    teleport (C's 'n')."""

    destination: Optional[str] = None
    trigger: Optional[bool] = None


@dataclass(frozen=True)
class DipCommand:
    """The '#dip' command (C: ^D -> dodip, src/potion.c 2266-2372;
    PLAN-ITEMS phase B).

    C's dodip asks getobj twice (the object to dip, then the potion to
    dip it into); the port's front-end hands both object ids directly.
    ``obj_id`` is the item to dip, ``potion_id`` the potion it is dipped
    into.  C's fountain / sink / pool arms (2310-2363) are named skips
    in core.potions.dodip (no fountain.c); the mix / water / poison /
    acid / oil / lamp / unicorn-horn arms of potion_dip land there.
    A turn is spent (C's ECMD_TIME of potion_dip); the Klein-bottle /
    hands refusals spend none (the core's ``spent`` flag)."""

    obj_id: str
    potion_id: str


@dataclass(frozen=True)
class EngraveCommand:
    """Engrave writing on the floor (C: 'E' -> doengrave, src/engrave.c;
    PLAN-ITEMS phase F wave F2).

    C's doengrave asks getobj("write with", stylus_ok) and then
    getlin("What do you want to %s the %s here?"); the port's
    front-end hands both answers down.  ``stylus_id`` is the getobj
    answer -- None is C's getobj cancel (ECMD_CANCEL, no turn),
    ``core.invent.HANDS_SYM`` ("-") is C's ``hands_obj`` (the bare
    finger), anything else a carried item.  ``text`` is the getlin
    answer (None / "" is C's getlin cancel, ECMD_TIME -- a turn, no
    line).  ``confirm`` answers C's "Do you want to add to the current
    engraving?" yn_function (engrave.c 1142-1148): True is 'y' (the
    default), False is 'n' (overwrite / wipe), None is C's 'q' (Never
    mind, ECMD_OK -- no turn); the front-end asks it only when
    ``core.engrave.engrave_add_question`` says C would.  A turn is
    spent (C's ECMD_TIME); the refusals spend none (the core's
    ``spent`` flag, the doapply house shape)."""

    stylus_id: Optional[str] = None
    text: Optional[str] = None
    confirm: Optional[bool] = True


Command = Union[
    MoveCommand,
    WaitCommand,
    ZapCommand,
    QuaffCommand,
    DipCommand,
    EngraveCommand,
    CastCommand,
    ReadCommand,
    EatCommand,
    WearCommand,
    TakeOffCommand,
    PickupCommand,
    ListCommand,
    StairsCommand,
    CloseCommand,
    SearchCommand,
    KickCommand,
    ApplyCommand,
    PrayCommand,
    OfferCommand,
    PayCommand,
    TalkCommand,
    ThrowCommand,
    FireCommand,
    WieldCommand,
    DropCommand,
    SwapCommand,
    QuiverCommand,
    TwoWeaponCommand,
    TakeOffAllCommand,
    ContainerCommand,
    LookCommand,
    RideCommand,
    TeleportCommand,
]
