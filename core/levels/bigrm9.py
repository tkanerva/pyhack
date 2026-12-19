"""``dat/bigrm-9.lua`` hand-ported (PLAN-SPLEV.md §2 option D).

The Big Room, variant 9: the eye -- a lava "pupil" inside a floor
oval, all inside a MOAT shell.  The whole map is UNLIT, then three
concentric rectangles are lit (the C comment: "Unlit, except 3 mapgrids
around the pupil"), then the stairs, non_diggable and the tails.

Lua -> Python notes:

  - the fragment is 74 wide, 19 tall;
  - ``des.region(sel, "unlit")``: C's argc-2 arm grows ONLY when the
    lit flag is set (sp_lev.c 5634-5636: ``if (rlit) selection_do_grow``
    -- "unlit" (rlit 0) does NOT grow), then clears the lit flag on the
    selection; the port's ``des.region`` matches (the grow is inside
    ``if lit:``).
  - the three lit regions are ABSOLUTE (Lua's global selection), each
    grown W_ANY (no die) before lighting.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import des as D
from ..selection import Selection
from . import register

if TYPE_CHECKING:  # pragma: no cover
    from ..des import Des

# C: dat/bigrm-9.lua's map fragment -- 74 wide, 19 tall.  NO leading
# newline (the Wave-156 rule).
_MAP = """}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}................}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}................................}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}............................................}}}}}}}}}}}}}}}
}}}}}}}}}}......................................................}}}}}}}}}}
}}}}}}}............................................................}}}}}}}
}}}}}.......................LLLLLLLLLLLLLLLLLL.......................}}}}}
}}}....................LLLLLLLLLLLLLLLLLLLLLLLLLLL.....................}}}
}....................LLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLL....................}
}....................LLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLL....................}
}....................LLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLL....................}
}}}....................LLLLLLLLLLLLLLLLLLLLLLLLLLL.....................}}}
}}}}}.......................LLLLLLLLLLLLLLLLLL.......................}}}}}
}}}}}}}............................................................}}}}}}}
}}}}}}}}}}......................................................}}}}}}}}}}
}}}}}}}}}}}}}}}............................................}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}................................}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}................}}}}}}}}}}}}}}}}}}}}}}}}}}}}}
}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}}"""


@register("bigrm-9")
def build(des: "Des") -> None:
    """The whole program: same calls, same order as dat/bigrm-9.lua."""
    D.level_init(des, style="solidfill", fg=" ")
    D.level_flags(des, "mazelevel", "noflip")

    D.map_(des, _MAP)

    # C: "Unlit, except 3 mapgrids around the pupil"
    w, h = des.map.width, des.map.height
    D.region(des, Selection(w, h).area(0, 0, 73, 18), "unlit")
    D.region(des, Selection(w, h).area(26, 4, 47, 14), "lit")
    D.region(des, Selection(w, h).area(21, 5, 51, 13), "lit")
    D.region(des, Selection(w, h).area(19, 6, 54, 12), "lit")

    D.stair(des, dir="up")
    D.stair(des, dir="down")

    D.non_diggable(des)

    for _i in range(15):
        D.object_(des)

    for _i in range(6):
        D.trap(des)

    for _i in range(28):
        D.monster(des)
