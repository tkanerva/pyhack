"""``dat/medusa-2.lua`` hand-ported (PLAN-SPLEV.md §6 row 7, option D).

Medusa's island variant 2 -- "the maze island": a solidfill shell plus
the 75x20 fragment, the lit/unlit region pair, the leaderboard-statue
region (``irregular = 1`` forces it to be a room for the
``fixup_special`` hack), the downstairs arrival room, the two teleport
regions, the up / down stairs, the locked door, the branch levregion
with the Medusa-island exclusion, the two non_diggable walls, the
Perseus statue (percent-gated contents), the eight leaderboard statues,
the boulder / sword pair, the random objects, the magic trap + the
random tail, and the monster crowd (Medusa asleep on the down stair,
the gremlin / titan / eels / jellyfish, the four asleep stone golems +
cobras on the statue squares, the 'A' class guard, the yellow light,
the ten random placements and the random tail).

Lua -> Python notes:

  - The fragment is 75 wide, 20 tall (MEASURED against the dat file --
    the Wave-163 byte-exact probe); the string form CENTRES it exactly
    as medusa-1's: the origin is (3, 1) (the Wave-158 bump on both
    axes, no overflow).  Every Lua coordinate is FRAGMENT-RELATIVE.

  - ``des.monster("A", 72, 08)``: 'A' IS a monster class glyph (C's
    def_monsyms / the port's DEFCHARS: S_ANGEL), so lspo_monster's
    1-char arm reads it as ``class`` and mkclass over S_ANGEL spawns a
    random angel.  The port's ``monster`` treats a 1-char ``id`` as
    ``class_`` the same way.

  - The Perseus statue's contents callback carries C's four percent
    gates verbatim (the 25 / 75 order differs from medusa-1's -- C's
    own); the object personal name (C's oname) is a named SKIP.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..mapfrag import cvt_to_abscoord
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/medusa-2.lua's map fragment -- 75 wide, 20 tall (the string
# form, centred).  NO leading newline (the Wave-156 rule).
_MAP = """}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}------}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}-------}}}}}}}}--------------}
}|....|}}}}}}}}}..}.}}..}}}}}}}}}}}}}..}}}}}}-.....--}}}}}}}|............|}
}|....|.}}}}}}}}}}}.}...}}..}}}}}}}}}}}}}}}}}---......}}}}}.|............|}
}S....|.}}}}}}---}}}}}}}}}}}}}}}}}}}}}}}}}}---...|..-}}}}}}.S..----------|}
}|....|.}}}}}}-...}}}}}}}}}.}}...}.}}}}.}}}......----}}}}}}.|............|}
}|....|.}}}}}}-....--}}}}}}}}}}}}}}}}}}}}}}----...--}}}}}}}.|..--------+-|}
}|....|.}}}}}}}......}}}}...}}}}}}.}}}}}}}}}}}---..---}}}}}.|..|..S...|..|}
}|....|.}}}}}}-....-}}}}}}}------}}}}}}}}}}}}}}-...|.-}}}}}.|..|..|...|..|}
}|....|.}}}}}}}}}---}}}}}}}........}}}}}}}}}}---.|....}}}}}.|..|..|...|..|}
}|....|.}}}}}}}}}}}}}}}}}}-....|...-}}}}}}}}--...----.}}}}}.|..|..|...|..|}
}|....|.}}}}}}..}}}}}}}}}}---..--------}}}}}-..---}}}}}}}}}.|..|..-------|}
}|...}|...}}}.}}}}}}...}}}}}--..........}}}}..--}}}}}}}}}}}.|..|.........|}
}|...}S...}}.}}}}}}}}}}}}}}}-..--------}}}}}}}}}}}}}}...}}}.|..--------..S}
}|...}|...}}}}}}}..}}}}}}----..|....-}}}}}}}}}}}}}}}}}..}}}.|............|}
}|....|}}}}}....}}}}..}}.-.......----}}......}}}}}}.......}}|............|}
}------}}}}}}}}}}}}}}}}}}---------}}}}}}}}}}}}}}}}}}}}}}}}}}--------------}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
"""


@register("medusa-2")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/medusa-2.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noteleport")

    D.map_(des, _MAP)

    # Dungeon Description
    D.region(des, _area(des, 0, 0, 74, 19), "lit")
    D.region(des, _area(des, 2, 3, 5, 16), "unlit")
    # fixup_special hack: the first room defined on a Medusa level gets
    # some leaderboard statues; setting the region as irregular makes it
    # a room
    D.region(
        des,
        region=(61, 3, 72, 16),
        lit=0,
        type="ordinary",
        irregular=1,
    )
    D.region(des, _area(des, 71, 8, 72, 11), "unlit")
    # make the downstairs area a real room to control arriving monsters
    D.region(des, region=(67, 8, 69, 11), lit=1, type="ordinary", arrival_room=True)

    # Teleport: down to up stairs island, up to Medusa's island
    D.teleport_region(des, region=(2, 3, 5, 16), dir="down")
    D.teleport_region(des, region=(61, 3, 72, 16), dir="up")

    # Stairs
    D.stair(des, dir="up", x=4, y=9)
    D.stair(des, dir="down", x=68, y=10)

    # Doors
    D.door(des, state="locked", x=71, y=7)

    # Branch, not allowed on Medusa's island.
    D.levregion(des, type="branch", region=(1, 0, 79, 20), exclude=(59, 1, 73, 17))

    # Non diggable walls
    D.non_diggable(des, _area(des, 1, 2, 6, 17))
    D.non_diggable(des, _area(des, 60, 2, 73, 17))

    # Objects
    def _perseus_contents(_o):
        if _percent(des, 25):
            D.object_(des, id="shield of reflection", buc="cursed", spe=0)
        if _percent(des, 75):
            D.object_(des, id="levitation boots", spe=0)
        if _percent(des, 50):
            D.object_(des, id="scimitar", buc="blessed", spe=2)
        if _percent(des, 50):
            D.object_(des, id="sack")

    # SKIP: sp_lev.c 3699-3713 — needs objname — the statue's personal name ("Perseus", C's oname; the standing des.py row's token)
    D.object_(
        des,
        id="statue",
        x=68,
        y=10,
        buc="uncursed",
        montype="knight",
        historic=1,
        male=1,
        contents=_perseus_contents,
    )
    for sx, sy in (
        (64, 8),
        (65, 8),
        (64, 9),
        (65, 9),
        (64, 10),
        (65, 10),
        (64, 11),
        (65, 11),
    ):
        D.object_(des, id="statue", x=sx, y=sy, contents=0)
    D.object_(des, id="boulder", x=4, y=4)
    # C: des.object("/",52,09) -- "/" is the 1-char CLASS GLYPH form
    # (lspo_object 3625-3631: class = '/', id STRANGE_OBJECT); "/" is
    # WAND_SYM, so a random wand spawns on the boulder's square.
    D.object_(des, id="/", x=52, y=9)
    D.object_(des, id="boulder", x=52, y=9)
    for _i in range(6):
        D.object_(des)

    # Traps
    D.trap(des, type="magic", x=3, y=12)
    for _i in range(4):
        D.trap(des)

    # Monsters.
    D.monster(des, id="Medusa", x=68, y=10, asleep=1)
    D.monster(des, id="gremlin", x=2, y=14)
    D.monster(des, id="titan", x=2, y=5)
    D.monster(des, id="electric eel", x=10, y=13)
    D.monster(des, id="electric eel", x=11, y=13)
    D.monster(des, id="electric eel", x=10, y=14)
    D.monster(des, id="electric eel", x=11, y=14)
    D.monster(des, id="electric eel", x=10, y=15)
    D.monster(des, id="electric eel", x=11, y=15)
    D.monster(des, id="jellyfish", x=1, y=1)
    D.monster(des, id="jellyfish", x=0, y=8)
    D.monster(des, id="jellyfish", x=4, y=19)
    for sx, sy in (
        (64, 8),
        (65, 8),
        (64, 9),
        (65, 9),
    ):
        D.monster(des, id="stone golem", x=sx, y=sy, asleep=1)
    for sx, sy in ((64, 10), (65, 10)):
        D.monster(des, id="cobra", x=sx, y=sy, asleep=1)
    # C: des.monster("A", 72, 08) -- 'A' is the S_ANGEL class glyph
    # (the port's monster() reads a 1-char id as class_)
    D.monster(des, id="A", x=72, y=8)
    D.monster(des, id="yellow light", x=72, y=11, asleep=1)
    for x, y in (
        (17, 7),
        (28, 11),
        (32, 13),
        (49, 9),
        (48, 7),
        (65, 3),
        (70, 4),
        (70, 15),
        (65, 16),
    ):
        D.monster(des, x=x, y=y)
    for _i in range(4):
        D.monster(des)


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold


def _area(des: "Des", x1: int, y1: int, x2: int, y2: int) -> Selection:
    """C: selection.area -- fillrect's coords through get_location_coord
    (nhlsel.c 569-572); the port's Selection.area is absolute (the
    minetn-1 adapter shape)."""
    w, h = des.map.width, des.map.height
    ax1, ay1 = cvt_to_abscoord(des.frame, x1, y1)
    ax2, ay2 = cvt_to_abscoord(des.frame, x2, y2)
    return Selection(w, h).area(ax1, ay1, ax2, ay2)
