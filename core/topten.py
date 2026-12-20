"""C: src/topten.c -- the high-score table's READERS (Wave 197).

What is here: ``classmon`` (topten.c 1355-1375), ``get_rnd_toptenentry``
(1380-1414) and ``tt_oname`` (1422-1441) -- the three functions
``mk_tt_object`` (mkobj.c 2241-2263) needs to name a statue after a
scoreboard entry.  That is the whole of the medusa level's
``fixup_special`` arm's leaderboard half (mkmaze.c 649-685).

The port has no record FILE: C's ``fopen_datafile(RECORD, "r")`` has no
equivalent (the save / score-file half of the game is the topten /
endgame port).  The scoreboard is therefore the World's own list --
``World.toptens``, a list of ``core.types.TopTenEntry`` -- which is
EMPTY on a fresh game: C's "empty scoreboard" answer, where
``get_rnd_toptenentry`` answers NULL and ``mk_tt_object`` falls back on
its ``rn1(PM_WIZARD - PM_ARCHEOLOGIST + 1, PM_ARCHEOLOGIST)`` draw.
(``World.toptens`` is the one divergence: C reads a file, the port
reads a list.  The walk over the entries is C's, draw for draw.)

C provenance (all src/topten.c unless noted):

  classmon               1355-1375 (the roles[] filecode lookup)
  get_rnd_toptenentry    1380-1414 (the rank walk + the rewind)
  tt_oname               1422-1441 (the name / role / gender write)
  ROLESZ                 36         (the 3-character filecode width)
  sysopt.tt_oname_maxrank 71 (src/sys.c -- the rank ceiling, 10)

The one deferred branch -- C's ``oname(otmp, tt->name, ONAME_NO_FLAGS)``
line (1438) -- carries its marker at the code site below (the
standing ``objname`` token: the port's Item has no personal-name
field, the des.py row's skip).

NOT ported (no caller in the port yet): ``tt_doppel`` (1444-1464, the
doppelganger's scoreboard name/gender), ``tt_doppel``'s ``rn2(13)``
draw, the record-file reader (``readentry`` 1466-1500 -- there is no
file), the printer / the write side (the game-over half).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from .mkobj import CORPSTAT_FEMALE, CORPSTAT_MALE, set_corpsenm
from .mondata_data import PM_HUMAN_MUMMY
from .monst import NON_PM, PM_NAMES

if TYPE_CHECKING:  # pragma: no cover
    from .types import Item, TopTenEntry, World

__all__ = [
    "ROLESZ",
    "TT_ONAME_MAXRANK",
    "ROLE_MNUMS",
    "classmon",
    "get_rnd_toptenentry",
    "tt_oname",
]

# C: topten.c 36 -- the role / gender / alignment filecode width.
ROLESZ = 3

# C: sys.c 71 -- sysopt.tt_oname_maxrank (the option's default; cfgfiles
# can change it, the port has no options system so it is the constant).
TT_ONAME_MAXRANK = 10

# C: role.c's roles[] -- the filecode column and the player-type mons[]
# index (roles[i].mnum).  C's roles[] order (Archeologist .. Wizard);
# the same order as core.mondata's _ROLE_RANK_TITLES.
ROLE_MNUMS: Tuple[Tuple[str, int], ...] = (
    ("Arc", PM_NAMES.index("archeologist")),
    ("Bar", PM_NAMES.index("barbarian")),
    ("Cav", PM_NAMES.index("cave dweller")),
    ("Hea", PM_NAMES.index("healer")),
    ("Kni", PM_NAMES.index("knight")),
    ("Mon", PM_NAMES.index("monk")),
    ("Pri", PM_NAMES.index("cleric")),
    ("Rog", PM_NAMES.index("rogue")),
    ("Ran", PM_NAMES.index("ranger")),
    ("Sam", PM_NAMES.index("samurai")),
    ("Tou", PM_NAMES.index("tourist")),
    ("Val", PM_NAMES.index("valkyrie")),
    ("Wiz", PM_NAMES.index("wizard")),
)


def classmon(plch: str) -> int:
    """C: topten.c#classmon (1355-1375) -- the player-type mons[] index
    of a scoreboard record's role filecode.

    C's walk is ``!strncmp(plch, roles[i].filecode, ROLESZ)``: the FIRST
    three characters of the record's column (so "Arc" and "Arcxyz" both
    answer the archeologist, and a short column compares as the NUL does
    in C -- a prefix shorter than ROLESZ never matches).  The 3.2.x
    "E" record answers a Ranger (C's former Elf class), and anything
    else is C's ``impossible()`` + PM_HUMAN_MUMMY.
    """
    for code, mnum in ROLE_MNUMS:
        if plch[:ROLESZ] == code:
            # C: roles[i].mnum != NON_PM ? roles[i].mnum : PM_HUMAN
            # (every ported role row carries its role's own mnum, so the
            # PM_HUMAN arm is dead here -- kept for the C shape)
            return mnum if mnum != NON_PM else PM_NAMES.index("human")
    if plch == "E":
        return PM_NAMES.index("ranger")
    # C: impossible("What weird role is this? (%s)", plch) -- no
    # impossible() in the port; the answer is C's.
    return PM_HUMAN_MUMMY


def get_rnd_toptenentry(world: "World", rng) -> Optional["TopTenEntry"]:
    """C: topten.c#get_rnd_toptenentry (1380-1414) -- a random
    scoreboard record.

    C's shape, draw for draw: ``rank = rnd(sysopt.tt_oname_maxrank)``
    (so ONE draw of 1..10, whatever the scoreboard holds), then `rank`
    sequential ``readentry`` calls that stop at a zero-points record
    (the end of the file).  A zero answer with rank > 1 REWINDS and
    re-reads the FIRST record; a zero answer at rank 1 is C's NULL.

    The port's "file" is ``world.toptens``: reading past its end is
    C's zero-points record, and an empty scoreboard is C's empty file
    (a fresh game), which answers None after the one draw.
    """
    entries = world.toptens
    rank = rng.rnd(TT_ONAME_MAXRANK)
    while True:
        tt: Optional["TopTenEntry"] = None
        for i in range(rank):
            tt = entries[i] if i < len(entries) else None
            if tt is None or tt.points == 0:
                break
        if tt is None or tt.points == 0:
            if rank > 1:
                rank = 1  # C: rewind(rfile) + goto pickentry
                continue
            return None
        return tt


def tt_oname(world: "World", rng, otmp: Optional["Item"]) -> Optional["Item"]:
    """C: topten.c#tt_oname (1422-1441) -- put a random scoreboard
    player's name, role and gender on a statue or a morgue corpse.

    Returns `otmp` when a record was found and None when the scoreboard
    is empty -- the None is what makes mkobj.mk_tt_object fall back on
    its random player-type draw.

    The gender goes in the overloaded ``spe`` field, as in C
    (CORPSTAT_FEMALE / CORPSTAT_MALE; a record whose gender column is
    neither leaves the field alone).  The NAME is the named skip above:
    the port has no personal-name field on Item.
    """
    if otmp is None:
        return None
    tt = get_rnd_toptenentry(world, rng)
    if tt is None:
        return None
    set_corpsenm(world, otmp, classmon(tt.plrole))
    # C: tt->plgend[0] == 'F' / 'M' (the column is a 3-char string)
    if tt.plgend[:1] == "F":
        otmp.spe = CORPSTAT_FEMALE
    elif tt.plgend[:1] == "M":
        otmp.spe = CORPSTAT_MALE
    # SKIP: topten.c 1438 — needs objname — oname(otmp, tt->name, ONAME_NO_FLAGS): the record's name on the object (no Item personal-name field)
    return otmp
