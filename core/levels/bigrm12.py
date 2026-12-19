"""``dat/bigrm-12.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The two hexagons: a POOL hexagon and a LAVA hexagon (each with a
WATER / LAVAWALL ring), behind a family of percent gates the terrain
may be swapped (walls -> stone, pools -> floor, both sides matched).
Then the lit region, non_diggable, wallify, the stairs and the tails.
NOTE: "noflipy" only (C's ``des.level_flags("mazelevel", "noflipy")``).

Lua -> Python notes:

  - the fragment is 75 wide, 19 tall;
  - every replace_terrain here carries NO region / selection -- the
    WHOLE MAP (C 5114-5119's selection_clear(sel, 1); the port grew
    the same whole-map arm, see the Wave-157 note in core.des);
  - the nested percent gates draw in C's order (outer first, then the
    inner ones only when the outer passed).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-12.lua's map fragment -- 75 wide, 19 tall.  NO leading
# newline (the Wave-156 rule).  NAMED DIVERGENCE: C's fragment has an
# all-SPACE row at the top and bottom (rows 0 and 18); the port drops
# them -- they are STONE, which level_init already fills and mapfrag_get
# pads a ragged edge with, so the rendered map is identical and the
# literal stays flake8-clean (W291/W293).
_MAP = """         .......................           .......................
        .........................         .........................
       ...........................       ...........................
      .............................     .............................
     ........PPPPPPPPPPPPPPP........   ........LLLLLLLLLLLLLLL........
    ........PPPPPPPPPPPPPPPPP........ ........LLLLLLLLLLLLLLLLL........
   ........PPPWWWWWWWWWWWWWPPP...............LLLZZZZZZZZZZZZZLLL........
  ........PPPWWWWWWWWWWWWWWWPPP.............LLLZZZZZZZZZZZZZZZLLL........
 ........PPPWWWWWWWWWWWWWWWWWPPP...........LLLZZZZZZZZZZZZZZZZZLLL........
  ........PPPWWWWWWWWWWWWWWWPPP.............LLLZZZZZZZZZZZZZZZLLL........
   ........PPPWWWWWWWWWWWWWPPP...............LLLZZZZZZZZZZZZZLLL........
    ........PPPPPPPPPPPPPPPPP........ ........LLLLLLLLLLLLLLLLL........
     ........PPPPPPPPPPPPPPP........   ........LLLLLLLLLLLLLLL........
      .............................     .............................
       ...........................       ...........................
        .........................         .........................
         .......................           .......................
"""


@register("bigrm-12")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-12.lua."""
    D.level_flags(des, "mazelevel", "noflipy")
    D.level_init(des, style="solidfill", fg=" ")

    D.map_(des, _MAP)

    # C: "maybe replace lavawalls/waterwalls with stone walls"
    if _percent(des, 20):
        if _percent(des, 50):
            D.replace_terrain(des, fromterrain="W", toterrain="-")
        if _percent(des, 50):
            D.replace_terrain(des, fromterrain="Z", toterrain="-")

    # C: "maybe replace pools with floor and then possibly walls with pools"
    if _percent(des, 25):
        D.replace_terrain(des, fromterrain="P", toterrain=".")
        if _percent(des, 75):
            D.replace_terrain(des, fromterrain="W", toterrain="P")
    if _percent(des, 25):
        D.replace_terrain(des, fromterrain="L", toterrain=".")
        if _percent(des, 75):
            D.replace_terrain(des, fromterrain="Z", toterrain="L")

    # C: "maybe make both sides have the same terrain"
    if _percent(des, 20):
        if _percent(des, 50):
            # both are lava
            D.replace_terrain(des, fromterrain="P", toterrain="L")
            D.replace_terrain(des, fromterrain="W", toterrain="Z")
        else:
            # both are water
            D.replace_terrain(des, fromterrain="L", toterrain="P")
            D.replace_terrain(des, fromterrain="Z", toterrain="W")

    D.region(des, Selection(des.map.width, des.map.height).area(0, 0, 75, 19), "lit")
    D.non_diggable(des)

    D.wallify(des)

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for _i in range(28):
        D.monster(des)


def _percent(des: "Des", threshold: int) -> bool:
    """C: dat/nhlib.lua 43-45 -- percent(threshold)."""
    return des.rng.randint(0, 99) < threshold
