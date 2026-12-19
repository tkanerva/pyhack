"""``dat/tut-1.lua`` hand-ported (PLAN-SPLEV.md §6 row 3, option D).

The tutorial level 1: a 75x17 dungeon fragment (the solidfill shell),
the newbie-friendly level flags, a big lit region, the magic-portal
exits, and the ~60 engraving / door / trap / object / monster lessons
in the Lua's order.  The program's RNG shape is unusual: it is almost
entirely DETERMINISTIC -- the only draws are the five ``percent(50)``
coin flips and the six ``math.random`` quantity / shuffle draws -- so
the whole program runs end-to-end on a plain seeded Rng.

Lua -> Python notes:

  - ``percent(threshold)`` (dat/nhlib.lua 43-45) is
    ``rng.randint(0, 99) < threshold`` -- the pin carries a BOUNDARY
    preset (the Wave-156/157 rule).
  - ``math.random(a, b)`` (nhlib's shim, nhlua.c 934-947) is INCLUSIVE
    on both ends: ``rng.randint(a, b)``.  The quantity rolls
    ``math.random(50,99)`` etc. go through ``des.rng`` directly.
  - ``shuffle(locs)`` (nhlib.lua 17-21) draws ``math.random(i)`` =
    ``1 + rn2(i)`` for i = len..2 -- the port's
    ``rng.shuffle`` walks the SAME widths with the SAME 0-based rn2.
  - The Lua's ``coord = {x, y}`` tables are FRAME-RELATIVE (C's
    get_location 1222-1224: x >= 0 adds gx.xstart / gy.ystart, and
    after ``des.map`` the string form's centred frame is xstart 3 /
    ystart 3 for this fragment).  The port's ``x=`` / ``y=`` kwargs
    go through the same ``Des._loc`` walk, so the SAME numbers work.
  - ``u.role`` (nhlua.c 2006-2008, ``gu.urole.name.m``) is the
    hero's role name; the port has no role system, so the two role
    gates read the hero's NAME -- "Hero" matches neither, which is
    the default-hero answer (named divergence at the gates).
  - ``u.uenmax`` is ``you(world.hero).uenmax`` (the You extra).
  - ``tut_key`` / ``nh.eckey`` render the tutorial's command names
    from the DEFAULT key bindings; the port carries the default table
    (``_ECKEY_DEFAULTS``) as a frozen constant -- the live command
    binding system is the phase-9+ gap (named SKIP rows below).
  - ``nh.parse_config`` (nhlua.c 1879) -- options.c is unported: the
    three newbie-friendly option lines are named SKIPs.
  - ``des.trap``'s ``victim`` / ``spider_on_web`` fields have no field
    on the port's Trap record (des.trap stores type / pos / seen only)
    -- C's create_trap consumers are the phase-4 gap, named at the
    des.py site already.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, List, Tuple

from .. import des as D
from ..selection import Selection
from ..types import you
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/tut-1.lua's map fragment -- 75 wide, 17 tall.  NO leading
# newline (the Wave-156 rule).  The ``#`` squares are CORR, the ``S``
# secret doors, the ``+`` doors, ``T`` trees, ``P`` / ``W`` pools,
# ``L`` lava, ``Z`` lava wall, ``F`` iron bars -- all legend entries.
_MAP = """---------------------------------------------------------------------------
|-.--|.......|......|..S....|.F.......|.............|.......|.............|
|.-..........|......|--|....|.F.....|.|S-------.....|.....................|
||.--|.......|..T......|....|.F.....|.|.......|.....|.......|.............|
||.|.|.......|......|-.|....|.F.....|.|.......|.....|--------.............|
||.|.|.......|......||.|-.-----------.-.......|-S----.....................|
|-+-S---------..---.||........................|...|.......................|
|......|          |.-------------------.......|...|....--S----............|
|......|  ######  |.........|      |..S.......|...|....|.....|............|
|----.-| -+-   #  |.....---.|######+..|.......S...|....|.....|............|
|----+----.----+---.|.--|.|.|#     ------------...|....|.....F............|
|........|.|......|.|...F...|#  ........|.....+...|....|.....|............|
|.P......-S|......|------.---# .........|.....|...|....-------........----|
|..........|......+.|...|.|.S# ..--S-----.....|LLL|..................|..| |
|.W......---......|.|.|.|.|.|# ..|......|.....|LLL|..................|..--|
|....Z.L.S.F......|.|.|.|.---#   |......+.....|...|..................|..|.|
|........|--......|...|.....|####+......|.....|...+..................||...|
---------------------------------------------------------------------------
"""

# C: the DEFAULT key bindings tut_key / nh.eckey render (cmd.c's
# extcmdlist ef_key column + commands_init's bind_key calls +
# reset_commands' movement string "hykulnjb><"; visctrl renders
# C('d') as "^D" and M('x') as "M-x").  A frozen stand-in for the
# live binding system -- see the SKIP rows below.
_ECKEY_DEFAULTS = {
    "movewest": "h",
    "movesouth": "j",
    "movenorth": "k",
    "moveeast": "l",
    "movesouthwest": "b",
    "movenortheast": "y",
    "movesoutheast": "n",
    "movenorthwest": "u",
    "jump": "j",
    "close": "c",
    "kick": "k",
    "glance": ";",
    "search": "s",
    "untrap": "u",
    "pickup": ",",
    "wear": "W",
    "wield": "w",
    "takeoff": "T",
    "read": "r",
    "drop": "d",
    "throw": "t",
    "fire": "f",
    "quiver": "Q",
    "wait": ".",
    "loot": "l",
    "tip": "M-T",
    "zap": "z",
    "run": "5",
    "travel": "_",
    "eat": "e",
    "twoweapon": "M-2",
    "swap": "x",
    "puton": "P",
    "remove": "R",
    "down": ">",
    "up": "<",
}


def _eckey(des: "Des", command: str) -> str:
    """C: nhl_get_cmd_key (nhlua.c 1637-1651) -- the visual key of the
    extended command.  The port reads the frozen default table; the
    live binding system is the named gap (SKIP row below)."""
    return _ECKEY_DEFAULTS.get(command, f"#{command}")


def _tut_key(des: "Des", command: str) -> str:
    """C: tut_key (dat/tut-1.lua 5-18) -- eckey plus the Ctrl-/Alt-
    prefix note.  The Lua's pattern match only ever fires for a
    control-key binding; the port's defaults are plain keys, so this
    is the eckey itself (the prefix arms are the binding-system gap).
    """
    return _eckey(des, command)


def _key_help(des: "Des", x: int, y: int) -> None:
    """C: tut_key_help (dat/tut-1.lua 20-26) -- the one-shot Ctrl-key
    note.  The port's defaults carry no ctrl binding, so the gate
    (tut_ctrl_key ~= nil) never fires; the empty arm keeps C's shape.
    """
    # C: if (tut_ctrl_key ~= nil) then engrave + clear -- never fires
    # on the default bindings (the binding-system gap above).


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold


@register("tut-1")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/tut-1.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(
        des, "mazelevel", "noflip", "nomongen", "nodeathdrops", "noautosearch"
    )

    D.map_(des, _MAP)

    D.region(des, Selection(des.map.width, des.map.height).area(1, 1, 73, 16), "lit")

    D.non_diggable(des)

    D.teleport_region(des, region=(9, 3, 9, 3))

    # SKIP: nhlua.c 1879 — needs options — nh.parse_config("OPTIONS=mention_walls") (the tutorial's three newbie-friendly option lines; options.c is unported)
    # SKIP: nhlua.c 1879 — needs options — nh.parse_config("OPTIONS=mention_decor")
    # SKIP: nhlua.c 1879 — needs options — nh.parse_config("OPTIONS=lit_corridor")

    movekeys = " ".join(
        _tut_key(des, c) for c in ("movewest", "movesouth", "movenorth", "moveeast")
    )
    diagmovekeys = " ".join(
        _tut_key(des, c)
        for c in ("movesouthwest", "movenortheast", "movesoutheast", "movenorthwest")
    )

    D.engraving(
        des,
        coord=(9, 3),
        type="engrave",
        text=f"Move around with {movekeys}",
        degrade=False,
    )
    D.engraving(
        des,
        coord=(5, 2),
        type="engrave",
        text=f"Move diagonally with {diagmovekeys}",
        degrade=False,
    )

    # C: if (u.role == "Knight") -- the port has no roles; the hero's
    # name carries the default ("Hero"), so the arm is table-dead.
    if _hero_role(des) == "Knight":
        D.engraving(
            des,
            coord=(12, 1),
            type="engrave",
            text=f"Knights can jump with '{_tut_key(des, 'jump')}'",
            degrade=False,
        )

    #

    D.engraving(
        des,
        coord=(2, 4),
        type="engrave",
        text="Some actions may require multiple tries before succeeding",
        degrade=False,
    )
    D.engraving(
        des,
        coord=(2, 5),
        type="engrave",
        text="Open the door by moving into it",
        degrade=False,
    )
    D.door(des, coord=(2, 6), state="closed")

    D.engraving(
        des,
        coord=(2, 7),
        type="engrave",
        text=f"Close the door with '{_tut_key(des, 'close')}'",
        degrade=False,
    )

    #

    D.engraving(
        des,
        coord=(4, 5),
        type="engrave",
        text="You can leave the tutorial via the magic portal.",
        degrade=False,
    )
    D.trap(des, type="magic portal", coord=(4, 4), seen=True)

    #

    D.engraving(
        des,
        coord=(5, 9),
        type="engrave",
        text=f"This door is locked. Kick it with '{_tut_key(des, 'kick')}'",
        degrade=False,
    )
    D.door(des, coord=(5, 10), state="locked")

    # by default, kick is the first command that can be a ctrl-key combo
    _key_help(des, 6, 8)

    D.engraving(
        des,
        coord=(5, 12),
        type="engrave",
        text=(
            "Look around the map with "
            f"'{_tut_key(des, 'glance')}', press ESC when you're done"
        ),
        degrade=False,
    )

    #

    D.engraving(
        des,
        coord=(10, 13),
        type="engrave",
        text=f"Use '{_tut_key(des, 'search')}' to search for secret doors",
        degrade=False,
    )

    D.engraving(des, coord=(10, 15), type="engrave", text="Wrong secret", degrade=False)

    #

    D.engraving(
        des,
        coord=(10, 10),
        type="engrave",
        text="Behind this door is a dark corridor",
        degrade=False,
    )
    D.door(des, coord=(10, 9), state="locked" if _percent(des, 50) else "closed")
    D.region(des, Selection(des.map.width, des.map.height).match(des.map, "#"), "unlit")
    D.region(des, Selection(des.map.width, des.map.height).match(des.map, " "), "unlit")
    D.door(des, coord=(15, 10), state="locked" if _percent(des, 50) else "closed")

    #

    D.engraving(
        des,
        coord=(15, 11),
        type="engrave",
        text="There are four traps next to you! Search for them.",
        degrade=False,
    )
    locs: List[Tuple[int, int]] = [(14, 11), (14, 12), (15, 12), (16, 12), (16, 11)]
    des.rng.shuffle(locs)
    for i in range(4):  # C: for i = 1, 4 -- the shuffled first four
        D.trap(
            des,
            type="sleep gas" if _percent(des, 50) else "board",
            coord=locs[i],
            victim=False,
        )

    D.engraving(
        des,
        coord=(15, 15),
        type="engrave",
        text=f"Some traps can be disabled with '{_tut_key(des, 'untrap')}'",
        degrade=False,
    )
    D.trap(des, coord=(15, 16), type="web", spider_on_web=False)

    #

    D.door(des, coord=(18, 13), state="closed")

    D.engraving(
        des,
        coord=(19, 13),
        type="engrave",
        text=f"Pick up items with '{_tut_key(des, 'pickup')}'",
        degrade=False,
    )

    # C: (u.role == "Monk") and "leather gloves" or "leather armor"
    armor = "leather gloves" if _hero_role(des) == "Monk" else "leather armor"

    D.object_(des, id=armor, spe=0, buc="cursed", coord=(19, 14))

    D.engraving(
        des,
        coord=(19, 15),
        type="engrave",
        text=f"Wear armor with '{_tut_key(des, 'wear')}'",
        degrade=False,
    )

    D.object_(des, id="dagger", spe=0, buc="not-cursed", coord=(21, 15))

    D.engraving(
        des,
        coord=(21, 14),
        type="engrave",
        text=f"Wield weapons with '{_tut_key(des, 'wield')}'",
        degrade=False,
    )

    D.engraving(
        des,
        coord=(22, 13),
        type="engrave",
        text="Hit monsters by walking into them.",
        degrade=False,
    )

    D.monster(des, id="lichen", coord=(23, 15), waiting=True, countbirth=False)

    #

    D.engraving(
        des,
        coord=(24, 16),
        type="engrave",
        text=(
            "Now you know the very basics. You can leave the "
            "tutorial via the magic portal."
        ),
        degrade=False,
    )

    D.engraving(
        des,
        coord=(26, 16),
        type="engrave",
        text="Step into this portal to leave the tutorial",
        degrade=False,
    )
    D.trap(des, type="magic portal", coord=(27, 16), seen=True)

    #

    D.engraving(
        des,
        coord=(25, 13),
        type="engrave",
        text="Push boulders by moving into them",
        degrade=False,
    )
    D.object_(des, id="boulder", coord=(25, 12))

    #

    D.engraving(
        des,
        coord=(27, 9),
        type="engrave",
        text=f"Take off armor with '{_tut_key(des, 'takeoff')}'",
        degrade=False,
    )

    #

    D.object_(des, class_="?", id="remove curse", buc="blessed", coord=(23, 11))
    D.engraving(
        des,
        coord=(22, 11),
        type="engrave",
        text=("Some items have shuffled descriptions, different " "each game"),
        degrade=False,
    )
    D.engraving(
        des,
        coord=(23, 11),
        type="engrave",
        text=(
            "Pick up this scroll, read it with "
            f"'{_tut_key(des, 'read')}', and try to remove the "
            "armor again"
        ),
        degrade=False,
    )

    #

    D.engraving(
        des,
        coord=(19, 10),
        type="engrave",
        text="Another magic portal, a way to leave this tutorial",
        degrade=False,
    )
    D.trap(des, type="magic portal", coord=(19, 11), seen=True)

    #

    # rock fall
    D.object_(des, coord=(14, 5), id="rock", quantity=des.rng.randint(50, 99))
    D.object_(des, coord=(15, 5), id="rock", quantity=des.rng.randint(10, 30))
    D.object_(des, coord=(14, 4), id="rock", quantity=des.rng.randint(10, 30))
    D.object_(des, coord=(15, 6), id="rock", quantity=des.rng.randint(30, 60))
    D.object_(des, coord=(14, 6), id="rock", quantity=des.rng.randint(30, 60))
    D.object_(des, coord=(14, 6), id="boulder")

    D.door(des, coord=(20, 3), state="open" if _percent(des, 50) else "closed")

    D.engraving(
        des,
        coord=(21, 3),
        type="engrave",
        text="Avoid being burdened, it slows you down",
        degrade=False,
    )
    D.engraving(
        des,
        coord=(22, 3),
        type="engrave",
        text=f"Drop items with '{_tut_key(des, 'drop')}'",
        degrade=False,
    )
    D.engraving(
        des,
        coord=(22, 4),
        type="engrave",
        text=(
            "You can drop partial stacks by prefixing the item "
            "slot letter with a number"
        ),
        degrade=False,
    )

    #

    D.monster(des, id="yellow mold", coord=(26, 2), waiting=True, countbirth=False)

    D.engraving(
        des,
        coord=(25, 5),
        type="engrave",
        text=f"Throw items with '{_tut_key(des, 'throw')}'",
        degrade=False,
    )

    D.trap(des, type="magic portal", coord=(21, 1), seen=True)

    #

    D.monster(des, id="wolf", coord=(29, 2), peaceful=0, waiting=True, countbirth=False)

    D.engraving(
        des,
        coord=(37, 4),
        type="engrave",
        text=(
            "Missiles, such as rocks, work better when fired from "
            "appropriate launcher"
        ),
        degrade=False,
    )

    D.object_(des, coord=(37, 3), id="sling", buc="not-cursed", spe=9)
    D.engraving(
        des, coord=(37, 3), type="engrave", text="Wield the sling", degrade=False
    )
    D.engraving(
        des,
        coord=(36, 1),
        type="engrave",
        text=(
            f"Use '{_tut_key(des, 'fire')}' to fire missiles with "
            "the wielded launcher"
        ),
        degrade=False,
    )

    D.engraving(
        des,
        coord=(35, 4),
        type="engrave",
        text=(
            "Firing launches items from your quiver; Use "
            f"'{_tut_key(des, 'quiver')}' to put items in it"
        ),
        degrade=False,
    )

    D.engraving(
        des,
        coord=(33, 4),
        type="engrave",
        text=f"You can wait a turn with '{_tut_key(des, 'wait')}'",
        degrade=False,
    )

    #

    D.door(des, coord=(38, 6), state="closed")

    D.engraving(
        des,
        coord=(39, 6),
        type="engrave",
        text=f"You loot containers with '{_tut_key(des, 'loot')}'",
        degrade=False,
    )

    D.object_(
        des,
        coord=(41, 6),
        id="large box",
        broken=True,
        trapped=False,
        contents=lambda obj: D.object_(
            des, id="secret door detection", class_="/", spe=30
        ),
    )
    D.engraving(
        des,
        coord=(42, 6),
        type="engrave",
        text=("Containers can also be emptied with " f"'{_tut_key(des, 'tip')}'"),
        degrade=False,
    )

    D.engraving(
        des,
        coord=(45, 6),
        type="engrave",
        text=f"Magic wands are used with '{_tut_key(des, 'zap')}'",
        degrade=False,
    )

    #

    D.door(des, coord=(35, 9), state="nodoor")
    D.engraving(
        des,
        coord=(34, 9),
        type="engrave",
        text=(
            "You can run by prefixing a movement key with " f"'{_tut_key(des, 'run')}'"
        ),
        degrade=False,
    )

    #

    D.door(des, coord=(33, 16), state="nodoor")
    D.engraving(
        des,
        coord=(35, 15),
        type="engrave",
        text=(f"Travel across the level with " f"'{_tut_key(des, 'travel')}'"),
        degrade=False,
    )

    D.trap(des, type="magic portal", coord=(27, 14), seen=True)

    #

    D.engraving(
        des,
        coord=(48, 1),
        type="burn",
        text=f"Use '{_tut_key(des, 'eat')}' to eat edible things",
        degrade=False,
    )

    D.object_(des, coord=(50, 3), id="apple", buc="not-cursed")
    D.object_(des, coord=(50, 3), id="candy bar", buc="not-cursed")

    D.object_(des, coord=(50, 3), id="corpse", montype="lichen", buc="not-cursed")

    #

    D.door(des, coord=(46, 11), state="closed")

    D.engraving(
        des,
        coord=(43, 11),
        type="burn",
        text=(
            "Use '{0}' to use two weapons at once".format(_tut_key(des, "twoweapon"))
        ),
        degrade=False,
    )
    D.object_(des, coord=(43, 13), id="knife", buc="uncursed")
    D.object_(des, coord=(43, 14), id="dagger", buc="blessed")

    D.engraving(
        des,
        coord=(43, 16),
        type="burn",
        text=f"Swap weapons quickly with '{_tut_key(des, 'swap')}'",
        degrade=False,
    )

    D.door(des, coord=(40, 15), state="random")

    #

    D.object_(des, coord=(48, 7), id="ring of levitation", buc="not-cursed")

    D.engraving(
        des,
        coord=(48, 10),
        type="burn",
        text=f"Put on accessories with '{_tut_key(des, 'puton')}'",
        degrade=False,
    )

    D.engraving(
        des,
        coord=(48, 16),
        type="burn",
        text=f"Remove accessories with '{_tut_key(des, 'remove')}'",
        degrade=False,
    )

    D.door(des, coord=(50, 16), state="closed")

    #

    D.engraving(
        des,
        coord=(58, 9),
        type="burn",
        text=f"Use '{_tut_key(des, 'down')}' to go down the stairs",
        degrade=False,
    )
    D.stair(des, dir="down", coord=(58, 10))

    #

    # one more ctrl-key help, if needed
    _key_help(des, 64, 4)

    D.engraving(
        des, coord=(65, 3), type="burn", text="UNDER CONSTRUCTION", degrade=False
    )

    D.trap(des, type="magic portal", coord=(66, 2), seen=True)

    #

    # squeezing through small gaps

    D.engraving(
        des,
        coord=(69, 12),
        type="burn",
        text="Can't get through?  You're carrying too much.",
        degrade=False,
    )

    # try to squeeze over boulders, find a trap door

    D.object_(des, id="boulder", coord=(71, 16))
    D.object_(des, id="boulder", coord=(72, 16))
    D.object_(des, id="boulder", coord=(73, 16))
    D.trap(des, type="trap door", coord=(73, 15))

    #

    D.engraving(des, coord=(60, 2), type="engrave", text="Spellcasting", degrade=False)
    if you(des.world.hero).uenmax < 5:
        # C's TODO: make sure hero has enough Pw to cast the spell
        D.engraving(
            des,
            coord=(59, 2),
            type="engrave",
            text=("Unfortunately you don't have enough energy to " "cast spells."),
            degrade=False,
        )
    D.engraving(
        des,
        coord=(57, 2),
        type="engrave",
        text=(f"Pick up the spellbook with " f"'{_tut_key(des, 'pickup')}'"),
        degrade=False,
    )
    D.object_(des, coord=(57, 2), id="spellbook of light", buc="blessed")
    D.engraving(
        des,
        coord=(55, 2),
        type="engrave",
        text=(f"Read the spellbook with " f"'{_tut_key(des, 'read')}'"),
        degrade=False,
    )
    D.engraving(
        des,
        coord=(53, 2),
        type="engrave",
        text=f"Use '{_tut_key(des, 'cast')}' to cast a spell",
        degrade=False,
    )
    D.region(des, Selection(des.map.width, des.map.height).area(53, 1, 59, 3), "unlit")

    #

    D.engraving(
        des,
        coord=(72, 2),
        type="engrave",
        text=(f'You "quaff" potions with ' f"'{_tut_key(des, 'quaff')}'"),
        degrade=False,
    )
    D.object_(des, coord=(72, 2), id="potion of object detection", buc="blessed")


# SKIP: nhlua.c 1637-1651 — needs commands — tut_key / nh.eckey's live key-binding lookup (the frozen _ECKEY_DEFAULTS table stands in for the default bindings)
# SKIP: nhlua.c 2006-2008 — needs roles — u.role's gu.urole.name.m read (the hero's name carries the default; the Knight / Monk arms are table-dead)


def _hero_role(des: "Des") -> str:
    """C: ``u.role`` (nhlua.c 2006-2008) -- the port's stand-in: the
    hero's name (the default hero is "Hero", matching neither Knight
    nor Monk -- the role-system gap above)."""
    return des.world.hero.name
