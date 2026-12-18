"""Tests for the experience & leveling system (core/experience.py, the
src/exper.c port) and the kill-XP gate in rules.apply_damage.

Table-driven over the C branches with SeqRng (exact rolls) and
dataclasses.replace over the committed MONS rows (the C permonst
table); the full-cave arc test runs the real demo world.

Everything here is re-derived from src/exper.c / attrib.c / mon.c.  The
one corner that is NOT C is the demo hero's HP/Pw bookkeeping: the port
keeps a draw-free newhp (flat base 2 plus C's Con row) and its own
per-level Pw gain, while C's newpw() for this hero (a human Wizard) is
enermod(rn1(enrnd, enfix)) -- always even -- and throttles to 4 at
MAXULEV.  Those assertions pin the port; see HANDOFF.md.
"""

import random
from dataclasses import replace

from conftest import SeqRng, make_hero_poly, make_world
from core.energy import init_energy
from core.events import DeathEvent, MessageEvent
from core.experience import (
    grant_kill_xp,
    init_experience,
    kill_experience,
    losexp,
    more_experienced,
    newexplevel,
    newhp,
    newuexp,
    pluslvl,
)
from core.mondata import M2_NASTY
from core.monst import (
    AD_DETH,
    AD_DRLI,
    AD_FIRE,
    AD_PHYS,
    AD_SLIM,
    AD_STON,
    AD_WRAP,
    AT_BITE,
    AT_MAGC,
    AT_STNG,
    AT_WEAP,
    Attack,
    MONS,
    PM_BAT,
    PM_GOBLIN,
    PM_HILL_ORC,
    PM_MAIL_DAEMON,
    PM_VAMPIRE,
    S_EEL,
)
from core.rules import apply_damage
from core.types import (
    DamageType,
    Direction,
    Item,
    MAXULEV,
    Monster,
    ObjectType,
    WandType,
    you,
)
from core.worldgen import new_world
from core.zap import use_wand


def demo_goblin(id="m_0", pos=(8, 4), hp=8, max_hp=8):
    """A PerMonst-typed goblin (the mdata-less conftest monsters are
    flat-stat: 1 XP, not the demo cave's 6)."""
    g = MONS[PM_GOBLIN]
    return Monster(
        id=id,
        name="Goblin",
        pos=pos,
        hp=hp,
        max_hp=max_hp,
        ac=g.ac,
        mdata=g,
        m_lev=g.mlevel,
    )


def xp_of(ptr, m_lev=None, ac=None):
    """The kill XP of a lone monster of PerMonst type `ptr` (the
    instance level pinned to the type level, as at spawn).

    C: experience(mtmp, nk) (exper.c 84-166); xkilled passes nk =
    svm.mvitals[mndx].died (mon.c 3679).  `nk` only matters for a
    mrevived / mcloned monster (the 20/40/80... kill-count halving,
    exper.c 143-163) and pyhack has neither, so kill_experience takes
    the monster alone.  `ac` is the C find_mac() value -- the body ac
    plus worn armour (worn.c 716-736); the port reads Monster.ac, the
    BASE (body) ac, and the bare monsters here wear nothing."""
    mon = Monster(
        id="m_0",
        name=ptr.pmnames[2],
        pos=(8, 4),
        hp=10,
        max_hp=10,
        ac=ptr.ac if ac is None else ac,
        mdata=ptr,
        m_lev=ptr.mlevel if m_lev is None else m_lev,
    )
    return kill_experience(make_world(monsters=[mon]), mon)


# ------------------------------------------------------------
# The level threshold (C: newuexp)
# ------------------------------------------------------------


def test_newuexp_threshold_table():
    """C: newuexp(lev) (exper.c 13-23) -- 0 below level 1 (the
    newuexp(ulevel - 1) guard), 10 * 2^lev below 10, 10000 * 2^(lev-10)
    below 20, then 10000000 * (lev - 19), i.e. a flat 10M per level
    from 20 up."""
    assert newuexp(0) == 0  # the newuexp(ulevel - 1) guard
    assert newuexp(1) == 20
    assert newuexp(2) == 40
    assert newuexp(5) == 320
    assert newuexp(9) == 5120
    assert newuexp(10) == 10000
    assert newuexp(15) == 320000
    assert newuexp(19) == 5120000
    assert newuexp(20) == 10000000
    assert newuexp(21) == 20000000
    assert newuexp(30) == 110000000


# ------------------------------------------------------------
# The kill-XP formula (C: experience)
# ------------------------------------------------------------


def test_kill_experience_of_the_three_demo_cave_monsters():
    """The three demo-cave rows: goblin (monsters.h 727-733, LVL(0, 6,
    10, ...) with AT_WEAP), hill orc (752-760, LVL(2, 9, 10, ...) with
    AT_WEAP) and bat (1269-1275, LVL(0, 22, 8, ...) with AT_BITE, so
    the +5 comes from mmove 22 > 3 * NORMAL_SPEED / 2 = 18, not from
    the attack type)."""
    # PLAN-EXPERIENCE.md worked numbers
    assert xp_of(MONS[PM_GOBLIN]) == 6  # 1 + 0 + 5 (AT_WEAP)
    assert xp_of(MONS[PM_HILL_ORC]) == 10  # 1 + 4 + 5 (AT_WEAP)
    assert xp_of(MONS[PM_BAT]) == 6  # 1 + 0 + 5 (mmove 22 > 18)


def test_kill_experience_of_a_flat_stat_monster_is_one():
    """C has no such case (every mtmp->data is a mons[] row, so the
    formula always opens with 1 + m_lev * m_lev >= 1); pyhack's
    flat-stat demo monsters have no PerMonst row, and the port answers
    the m_lev 0 / ac 0 / AD_PHYS-less case: tmp stays 1."""
    mon = Monster(id="m_0", name="Flat", pos=(8, 4), hp=1, max_hp=1, ac=0)
    w = make_world(monsters=[mon])
    assert kill_experience(w, mon) == 1


def test_kill_experience_reads_the_instance_level():
    # m_lev is the INSTANCE level (the spawn-time pin), not the type
    g = MONS[PM_GOBLIN]  # mlevel 0
    assert xp_of(g, m_lev=8) == 1 + 64 + 5
    assert xp_of(g, m_lev=9) == 1 + 81 + 5 + 50  # the m_lev > 8 bonus


def test_kill_experience_ac_bonus_branches():
    """C: ``if ((i = find_mac(mtmp)) < 3) tmp += (7 - i) * ((i < 0) ? 2
    : 1);`` (exper.c 92-94) -- only an ac below 3 pays, and a NEGATIVE
    ac (better than 0) pays double.  find_mac is the body ac minus worn
    armour (worn.c 716-736); these monsters wear nothing, so the row's
    ac is the whole of it."""
    g = MONS[PM_GOBLIN]  # ac 10: no bonus, base 6
    assert xp_of(replace(g, ac=2)) == 6 + 5  # (7 - 2) * 1
    assert xp_of(replace(g, ac=1)) == 6 + 6
    assert xp_of(replace(g, ac=0)) == 6 + 7
    assert xp_of(replace(g, ac=-1)) == 6 + 16  # (7 - -1) * 2 (negative)
    assert xp_of(replace(g, ac=3)) == 6  # i >= 3: no bonus


def test_kill_experience_speed_branches():
    """C: 96-98 -- NORMAL_SPEED (12) pays nothing, anything faster
    pays +3 and more than 3 * NORMAL_SPEED / 2 (18) pays +5."""
    g = MONS[PM_GOBLIN]  # mmove 6: no bonus
    assert xp_of(replace(g, mmove=12)) == 6  # == NORMAL_SPEED: none
    assert xp_of(replace(g, mmove=13)) == 9  # > 12, <= 18: +3
    assert xp_of(replace(g, mmove=18)) == 9
    assert xp_of(replace(g, mmove=19)) == 11  # > 3*12/2: +5


def test_kill_experience_attack_type_bonuses():
    """C: 100-111 -- the bonus is only for aatyp > AT_BUTT (4), the
    "special" attacks; CLAW (1) / BITE (2) / KICK (3) are not among
    them.  AT_WEAP (254) pays 5, AT_MAGC (255) pays 10 and every other
    one (AT_STNG 6, AT_TUCH 5, ...) 3."""
    g = MONS[PM_GOBLIN]  # mlevel 0, ac 10
    assert xp_of(replace(g, mattk=(Attack(AT_BITE, AD_PHYS, 1, 4),))) == 1
    assert xp_of(replace(g, mattk=(Attack(AT_STNG, AD_PHYS, 1, 4),))) == 4
    assert xp_of(replace(g, mattk=(Attack(AT_WEAP, AD_PHYS, 1, 4),))) == 6
    assert xp_of(replace(g, mattk=(Attack(AT_MAGC, AD_PHYS, 1, 4),))) == 11


def test_kill_experience_damage_type_branches():
    """C: 113-127 -- per damage-type SLOT: any adtyp in
    (AD_PHYS, AD_BLND) pays 2 * m_lev, AD_DRLI / AD_STON / AD_SLIM a
    flat 50, any other non-physical adtyp m_lev; then, whatever the
    type, a slot whose damd * damn exceeds 23 pays another m_lev, and
    an AD_WRAP slot on an S_EEL monster pays 1000 to a
    non-amphibious hero."""
    g = replace(MONS[PM_GOBLIN], mattk=(Attack(AT_BITE, AD_PHYS, 1, 4),))
    assert xp_of(g, m_lev=2) == 1 + 4  # AD_PHYS: no bonus
    assert (
        xp_of(replace(g, mattk=(Attack(AT_BITE, AD_FIRE, 1, 4),)), m_lev=2) == 5 + 4
    )  # AD_PHYS < adtyp < AD_BLND: +2*m_lev
    assert (
        xp_of(replace(g, mattk=(Attack(AT_BITE, AD_DRLI, 1, 4),)), m_lev=2) == 5 + 50
    )  # DRLI / STON / SLIM: +50
    assert xp_of(replace(g, mattk=(Attack(AT_BITE, AD_STON, 1, 4),)), m_lev=2) == 5 + 50
    assert xp_of(replace(g, mattk=(Attack(AT_BITE, AD_SLIM, 1, 4),)), m_lev=2) == 5 + 50
    assert (
        xp_of(replace(g, mattk=(Attack(AT_BITE, AD_DETH, 1, 4),)), m_lev=2) == 5 + 2
    )  # other non-physical: +m_lev
    # the heavy-damage bonus (damd * damn > 23)
    assert xp_of(replace(g, mattk=(Attack(AT_BITE, AD_PHYS, 1, 24),)), m_lev=2) == 5 + 2
    assert xp_of(replace(g, mattk=(Attack(AT_BITE, AD_PHYS, 1, 23),)), m_lev=2) == 5
    # the eel's wrap vs a non-amphibious hero: +1000
    eel = replace(g, mlet=S_EEL, mattk=(Attack(AT_BITE, AD_WRAP, 1, 4),))
    assert xp_of(eel, m_lev=2) == 5 + 2 + 1000
    # ...and a non-eel wrap gets only the non-physical half
    assert xp_of(replace(g, mattk=(Attack(AT_BITE, AD_WRAP, 1, 4),)), m_lev=2) == 5 + 2


def test_kill_experience_extra_nasty_vampire():
    # 1 + 100 + 6 (ac 1) + 50 (AD_DRLI) + 70 (7*m_lev, M2_NASTY)
    # + 50 (m_lev 10 > 8)
    assert xp_of(MONS[PM_VAMPIRE]) == 277
    assert xp_of(replace(MONS[PM_VAMPIRE], mflags2=0)) == 277 - 70
    assert xp_of(replace(MONS[PM_VAMPIRE], mflags2=M2_NASTY)) == 277


def test_kill_experience_mail_daemon_is_one():
    """C: ``if (mtmp->data == &mons[PM_MAIL_DAEMON]) tmp = 1;`` (exper.c
    137-141), under MAIL_STRUCTURES -- unconditionally defined in 5.0
    (global.h 438), so the mail daemon row (monsters.h 3177-3185,
    LVL(56, 24, 10, ...)) exists and the override is live: the daemon
    "puts up no fight" whatever its level.  The row is absent from the
    sparse MONS subset, so the port's type check (pmidx) is what the
    test can flip; every other term of the formula is the vampire's
    and is overwritten by the `tmp = 1` at the end."""
    assert xp_of(replace(MONS[PM_VAMPIRE], pmidx=PM_MAIL_DAEMON)) == 1


# ------------------------------------------------------------
# The XP accumulation (C: more_experienced)
# ------------------------------------------------------------


def test_more_experienced_is_silent_and_scales_score_x4():
    """C: more_experienced (exper.c 168-203) keeps two ledgers --
    u.uexp += exper and u.urexp += rexpincr where rexpincr = 4 * exper
    + rexp -- and prints nothing at all (only disp.botl is set)."""
    w = make_world()
    more_experienced(w, 6)
    assert you(w.hero).uexp == 6
    assert you(w.hero).urexp == 24
    more_experienced(w, 10, rexp=5)
    assert you(w.hero).uexp == 16
    assert you(w.hero).urexp == 24 + 4 * 10 + 5


def test_xp_gain_emits_no_message_like_c():
    """more_experienced() and newexplevel() print nothing when the kill
    does not level the hero up, so the damage / death lines are the
    only events."""
    w = make_world(monsters=[demo_goblin()])
    ev = apply_damage(w, "m_0", 8, DamageType.MELEE, "player")
    assert [e.text for e in ev if isinstance(e, MessageEvent)] == [
        "Goblin takes 8 damage!",
        "☠️ Goblin dies!",
    ]


# ------------------------------------------------------------
# The bookkeeping arrays (uhpinc / ueninc, the init slots)
# ------------------------------------------------------------


def test_init_records_the_init_bookkeeping_slots():
    """C: u_init.c 995-997 -- u.ulevel is dropped to 0, then newhp()
    and newpw() run, and each records its result in u.uhpinc[0] /
    u.ueninc[0] (attrib.c 1129-1131, exper.c 68-70) as well as in the
    hp / uen triples.  The port splits the two halves into
    init_experience / init_energy.

    newpw()'s ulevel-0 branch is `role.enadv.infix + race.enadv.infix
    + rnd(role.enadv.inrnd) + rnd(race.enadv.inrnd)` (exper.c 49-54;
    an inrnd of 0 draws nothing): the demo hero is a human Wizard
    (role.c: Wizard enadv 4/3, human enadv 1/0), so 4 + 1 + rnd(3) --
    the ONE draw init_energy takes.

    newhp()'s ulevel-0 branch has NO Con adjustment (attrib.c 1096:
    "no Con adjustment for initial hit points"), and the port's
    draw-free newhp records its flat base of 2 there instead of C's
    role+race hpadv.infix sum."""
    w = make_world()
    init_energy(w, SeqRng(3))  # C: 4 + 1 + rnd(3) = 8
    init_experience(w)
    assert you(w.hero).uen == you(w.hero).uenmax == you(w.hero).uenpeak == 8
    assert you(w.hero).ueninc[0] == 8 and you(w.hero).ueninc[1] == 0
    assert you(w.hero).uhpinc[0] == 2  # the port's flat base (C: no Con at init)


def test_newhp_is_base_two_plus_the_c_con_table():
    """C: attrib.c 1097-1125 -- a level gain adds the role+race hpadv
    roll (rnd of the two lornd values below xlev) plus the Con
    adjustment: CON <= 3 -> -2, <= 6 -> -1, <= 14 -> 0, <= 16 -> +1,
    17 -> +2, 18 -> +3, else +4.  A result <= 0 is floored to 1
    (attrib.c 1127-1128), which is why CON 3 gives 1 here.  The
    per-level base is the port's fixed 2 (its draw-free newhp)."""
    w = make_world()
    for con, expect in ((3, 1), (6, 1), (12, 2), (16, 3), (17, 4), (18, 5), (19, 6)):
        you(w.hero).ucon = con
        assert newhp(w) == expect, con


# ------------------------------------------------------------
# The level-up (C: newexplevel / pluslvl)
# ------------------------------------------------------------


def test_level_up_at_the_threshold():
    """C: newexplevel() (exper.c 299-304) is a one-shot gate: it calls
    pluslvl(TRUE) when ``u.ulevel < MAXULEV && u.uexp >=
    newuexp(u.ulevel)``.  pluslvl (exper.c 306-372) then works in this
    order -- newhp() into uhp/uhpmax, newpw() into uen/uenmax/uenpeak
    (newpw also records ueninc[u.ulevel], the OLD level), cap uexp at
    newuexp(ulevel + 1) - 1, ++ulevel, "Welcome [back] to experience
    level N.", ulevelmax / ulevelpeak, adjabil().

    The HP gain is the port's draw-free newhp (its flat base 2).  The
    Pw gain is the port's per-level ladder: C's newpw() for the demo
    hero (a human Wizard) is enermod(rn1(enrnd, enfix)) =
    2 * (rnd(8) + 1) below gu.urole.xlev, so C's gain is always EVEN
    and would be 6 with this draw -- 7 is a port number, not C's."""
    w = make_world(monsters=[demo_goblin()])
    you(w.hero).uexp = 19
    ev = grant_kill_xp(w, w.actors["m_0"], SeqRng(2))
    h = w.hero
    assert you(h).ulevel == 2
    assert you(h).uexp == 25  # 25 < newuexp(2) = 40: no carry
    assert h.hp == h.max_hp == 27  # newhp: the port's flat base 2
    assert you(h).uen == you(h).uenmax == you(h).uenpeak == 7  # the port's newpw gain
    assert you(h).uhpinc[1] == 2
    assert you(h).ueninc[1] == 7  # newpw records ueninc[ulevel] (exper.c 68-70)
    assert you(h).ulevelmax == 2 and you(h).ulevelpeak == 2
    assert [e.text for e in ev if isinstance(e, MessageEvent)] == [
        "Welcome to experience level 2."
    ]


def test_level_up_carries_the_overflow_past_the_next_threshold():
    """pluslvl(TRUE) caps uexp at newuexp(ulevel + 1) - 1 (exper.c
    341-345) instead of carrying it into a second level."""
    w = make_world(monsters=[demo_goblin()])
    you(w.hero).uexp = 199
    grant_kill_xp(w, w.actors["m_0"], SeqRng(1))
    assert you(w.hero).ulevel == 2
    assert you(w.hero).uexp == 39  # 199 + 6 = 205 >= 40: capped at 39


def test_no_level_up_below_the_threshold():
    """Below the threshold newexplevel() does nothing at all: no
    pluslvl, hence no newhp/newpw and no draw, and no message --
    more_experienced() is silent (exper.c 168-203)."""
    w = make_world(monsters=[demo_goblin()])
    you(w.hero).uexp = 13
    ev = grant_kill_xp(w, w.actors["m_0"], SeqRng())
    assert ev == []
    assert you(w.hero).ulevel == 1
    assert you(w.hero).uexp == 19
    assert w.hero.hp == 25  # no HP / Pw change


def test_newexplevel_grants_at_most_one_level_per_call():
    """The AD&D rule of exper.c's comment above newexplevel (293-298):
    at most one level per gain -- the overflow past the NEXT threshold
    is forfeited, not re-rolled."""
    w = make_world()
    you(w.hero).uexp = 100000
    newexplevel(w, SeqRng(1))
    assert you(w.hero).ulevel == 2
    assert you(w.hero).uexp == 39


def test_level_up_draws_exactly_once_on_the_first_gain():
    """One draw: the port's newhp is draw-free and its newpw takes a
    single rnd.  (C would take three here -- rnd(lornd) for the role
    and the race inside newhp, plus newpw's rnd.)"""

    class CountingRng:
        def __init__(self):
            self.count = 0

        def randint(self, a, b):
            self.count += 1
            return 2

    w = make_world(monsters=[demo_goblin()])
    you(w.hero).uexp = 19
    rng = CountingRng()
    grant_kill_xp(w, w.actors["m_0"], rng)
    assert rng.count == 1  # the single newpw draw


def test_second_level_up_draws_nothing():
    """A level-2 gain takes no draw in the port (its newhp is
    draw-free and its Pw ladder is deterministic above level 1); C's
    newpw() rolls rnd(enrnd) at every level, so this pins a port
    simplification.  ueninc[2] is the record losexp() would subtract
    (exper.c 269)."""
    w = make_world(monsters=[demo_goblin()])
    you(w.hero).ulevel = 2
    you(w.hero).uexp = 39  # newuexp(2) = 40
    you(w.hero).ueninc[1] = 7
    grant_kill_xp(w, w.actors["m_0"], SeqRng())  # any draw: IndexError
    h = w.hero
    assert you(h).ulevel == 3
    assert you(h).uexp == 45
    assert you(h).uen == 6  # the port's newpw ladder at level 2
    assert you(h).ueninc[2] == 6


def test_regaining_a_lost_level_welcomes_back():
    """The "back " half of pluslvl's welcome line (exper.c 350-352):
    u.ulevelmax is NOT lowered by losexp(), so a regained level
    compares equal and reads "Welcome back ..."."""
    w = make_world(monsters=[demo_goblin()])
    you(w.hero).uexp = 19
    grant_kill_xp(w, w.actors["m_0"], SeqRng(1))
    assert you(w.hero).ulevelmax == 2
    losexp(w, "drained by a wraith")
    assert you(w.hero).ulevel == 1
    you(w.hero).uexp = newuexp(1)  # 20: crosses the threshold
    ev = newexplevel(w, SeqRng(1))  # the L1 -> 2 newpw draw
    assert [e.text for e in ev if isinstance(e, MessageEvent)] == [
        "Welcome back to experience level 2."
    ]


def test_pluslvl_non_incr_is_the_potion_path():
    """pluslvl(FALSE) -- the potion of gain level / wraith corpse path
    -- says You_feel("more experienced.") first (exper.c 314-315) and
    then SETS uexp to newuexp(u.ulevel) instead of capping it
    (exper.c 346-348), so the new level starts on its threshold."""
    w = make_world()
    you(w.hero).uen = you(w.hero).uenmax = you(w.hero).uenpeak = 7
    ev = pluslvl(w, False, SeqRng(2))
    h = w.hero
    assert you(h).ulevel == 2
    assert you(h).uexp == newuexp(1)  # the non-incr uexp set
    assert you(h).uen == you(h).uenmax == you(h).uenpeak == 14  # 7 + the port's gain
    assert [e.text for e in ev if isinstance(e, MessageEvent)] == [
        "You feel more experienced.",
        "Welcome to experience level 2.",
    ]


def test_pluslvl_at_max_level_gains_stats_but_no_level():
    """At ulevel == MAXULEV the whole ``if (u.ulevel < MAXULEV)`` block
    of pluslvl is skipped (exper.c 336-370): uexp and ulevel stay put
    and no welcome line is printed (only incr == FALSE says anything).
    The two stat gains are still added, and both are throttled above
    level 30: newhp caps its gain at lim = max(5 - uhpmax / 300, 1) = 5
    (attrib.c 1133-1139), newpw at lim = max(4 - uenmax / 200, 1) = 4
    (exper.c 71-79) -- so C would stop the Pw at 4, not the port's 60."""
    w = make_world()
    you(w.hero).ulevel = MAXULEV
    you(w.hero).uexp = 12345
    ev = pluslvl(w, True, SeqRng())
    assert you(w.hero).ulevel == MAXULEV
    assert you(w.hero).uexp == 12345
    assert w.hero.max_hp == 27
    assert you(w.hero).uenmax == 60  # the port's top newpw value
    assert ev == []


def test_newexplevel_at_max_level_stays():
    """newuexp(MAXULEV) is never reached: the ``u.ulevel < MAXULEV``
    half of newexplevel's test shuts the gate for good."""
    w = make_world()
    you(w.hero).ulevel = MAXULEV
    you(w.hero).uexp = 10**9
    assert newexplevel(w, SeqRng()) == []
    assert you(w.hero).ulevel == MAXULEV


# ------------------------------------------------------------
# The kill-XP gate (rules.apply_damage, C: the mkill kill path)
# ------------------------------------------------------------


def test_melee_kill_by_the_hero_grants_xp():
    """C: the killing blow runs through xkilled() -- the hero's own kill
    path -- which does `tmp = experience(mtmp, svm.mvitals[mndx].died);
    more_experienced(tmp, 0); newexplevel();` (mon.c 3678-3681).  A
    goblin (monsters.h 727-733, LVL(0, 6, 10, ...) with AT_WEAP) is
    worth 6, not the flat-stat 1."""
    w = make_world(monsters=[demo_goblin()])
    ev = apply_damage(w, "m_0", 8, DamageType.MELEE, "player")
    assert you(w.hero).uexp == 6
    assert any(isinstance(e, DeathEvent) and e.by == "player" for e in ev)


def test_zap_kill_by_the_hero_grants_xp():
    """The kill path is the same however the damage arrived: pyhack's
    zap damage source is the caster id (decision 4), so a zap kill
    goes through the one apply_damage -> xkilled gate as a melee kill.

    C's wand of death needs no damage roll at all: ZT_DEATH sets
    `type = -1` for the victim ("so they don't get saving throws",
    zap.c 4313-4328) and the beam kills outright -- there are no d6 in
    C here; the six dice the SeqRng feeds are the port's beam model."""
    mon = demo_goblin(hp=3, max_hp=3)
    w = make_world(monsters=[mon])
    wand = Item(
        id="wand_0",
        otype=ObjectType.WAND,
        name="Wand",
        spe=1,
        wand_type=WandType.DEATH,
        carrier="player",
    )
    w.items["wand_0"] = wand
    w.hero.inventory.append(wand)
    # phase B's draw order: the range roll (rn1(7,7) -> 7 + 1), the
    # zap_hit rn2(20) (chance 1, a hit against find_mac 7), then the
    # six d6 (all ones: 6 >= 3 hp)
    ev = use_wand(
        w, "player", WandType.DEATH, Direction.E, SeqRng(1, 1, 1, 1, 1, 1, 1, 1)
    )
    assert not mon.alive
    assert you(w.hero).uexp == 6
    assert any(isinstance(e, DeathEvent) and e.by == "player" for e in ev)


def test_non_hero_kills_grant_no_xp():
    """Only xkilled() -- the hero's kill path -- pays experience; a
    monster killed by another monster, by a trap or by poison is not a
    hero kill (mondead/m_detach award nothing)."""
    for source in ("m_1", "trap:trap_0", "poison"):
        w = make_world(monsters=[demo_goblin(), demo_goblin(id="m_1", pos=(9, 4))])
        apply_damage(w, "m_0", 8, DamageType.MELEE, source)
        assert you(w.hero).uexp == 0, source


def test_hero_death_grants_no_xp():
    """The XP ledger belongs to the hero: their own death pays nothing
    (and uexp is left as it was).  The hero is POLYMORPHED (the
    polymorph wave's decision-6 arm rehumanizes a form-death at 1 hp
    instead of dying; the human death arm is unchanged, and this test
    pins the no-XP half through the form-death path)."""
    w = make_world(
        hero=make_hero_poly(hp=25), monsters=[demo_goblin()]
    )
    apply_damage(w, "player", 25, DamageType.MELEE, "m_0")
    # the form-death rehumanized at 1 hp (decision 6), but the XP
    # ledger is the hero's own and stays empty either way.
    assert w.hero.alive and w.hero.hp == 1
    assert you(w.hero).uexp == 0


def test_full_cave_clear_is_sixty_two_xp_reaching_level_three():
    """The demo arc: 4 goblins (6 each) + 2 orcs (10 each) + 3 bats
    (6 each) = 62 XP.  Level 2 comes at the 4th kill (24 >=
    newuexp(1) = 20); uexp then stays 24 (below newuexp(2) = 40), so
    the SECOND ORC (44 >= 40) is the level-3 kill -- the 6th, not the
    last.  62 is still far under newuexp(3) = 80, so the arc ends at
    level 3."""
    w = new_world(random.Random(42))
    pw_before = you(w.hero).uenmax
    kills = (
        ["goblin_%d" % i for i in range(4)]
        + ["orc_%d" % i for i in range(2)]
        + ["bat_%d" % i for i in range(3)]
    )

    class OneDraw:
        def __init__(self):
            self.count = 0

        def randint(self, a, b):
            self.count += 1
            return 2

    rng = OneDraw()
    welcomes = []
    for mid in kills:
        mon = w.actors[mid]
        ev = apply_damage(w, mid, mon.hp, DamageType.MELEE, "player", rng=rng)
        welcomes += [
            e.text for e in ev if isinstance(e, MessageEvent) and "Welcome" in e.text
        ]
    h = w.hero
    assert you(h).ulevel == 3
    assert you(h).uexp == 62
    assert h.hp == h.max_hp == 29  # 25 + 2 + 2 (the draw-free newhp)
    assert you(h).uenmax == pw_before + 7 + 6  # the two port newpw gains
    assert welcomes == [
        "Welcome to experience level 2.",
        "Welcome to experience level 3.",
    ]
    assert rng.count == 1  # only the L1 -> 2 newpw draw


# ------------------------------------------------------------
# The level-loss (C: losexp)
# ------------------------------------------------------------


def level_two_hero():
    w = make_world()
    h = w.hero
    you(h).ulevel = 2
    h.hp = h.max_hp = 27
    you(h).uhpinc[1] = 2  # the L1 -> 2 increment
    you(h).ueninc[1] = 7
    you(h).uen = you(h).uenmax = you(h).uenpeak = 7
    you(h).uexp = 45
    return w


def test_losexp_drains_one_level():
    """C: losexp() (exper.c 206-291) prints "Goodbye level N." first
    (Goodbye() is role-dependent -- Knight "Fare thee well", Samurai
    "Sayonara", Tourist "Aloha", Valkyrie "Farvel", else "Goodbye",
    role.c 2142-2157 -- and the demo hero is a Wizard, so "Goodbye"),
    drops u.ulevel, then removes the records: uhpmax/hp -= uhpinc[NEW
    level] (floored at minuhpmax(10) and 1), uenmax/uen -=
    ueninc[NEW level] (floored at 0), and uexp = newuexp(new level)
    - 1 whenever it was above 0 (exper.c 249-280)."""
    w = level_two_hero()
    ev = losexp(w, "drained by a wraith")
    h = w.hero
    assert you(h).ulevel == 1
    assert h.max_hp == 25  # 27 - uhpinc[1]
    assert h.hp == 25
    assert you(h).uenmax == 0 and you(h).uen == 0  # 7 - ueninc[1], floor 0
    assert you(h).uexp == 19  # newuexp(1) - 1
    assert any(e.text == "Goodbye level 2." for e in ev)


def test_losexp_floors_uhpmax_at_the_lifesaving_minimum():
    """The floor is uhpmin = minuhpmax(10) = max(u.ulevel, 10)
    (attrib.c 1144-1152) -- the same minimum life-saving uses, so at
    level 1 a drained hero keeps at least 10 max hp (exper.c 249-254).
    The follow-up `if (u.uhpmax > olduhpmax) setuhpmax(olduhpmax)`
    forbids the clamp from ever RAISING max hp (exper.c 260-261)."""
    w = level_two_hero()
    you(w.hero).uhpinc[1] = 20  # 27 - 20 = 7 < max(ulevel 1, 10) -> 10
    losexp(w, "drained by a wraith")
    assert w.hero.max_hp == 10


def test_losexp_at_level_one_with_drainer_is_fatal():
    """C: at u.ulevel == 1 with a non-NULL drainer the message is
    still printed (`u.ulevel > 1 || drainer`, exper.c 219-224) and
    then done(DIED) runs with svk.killer.name = drainer, KILLED_BY
    (exper.c 232-238)."""
    w = make_world()
    you(w.hero).uexp = 19
    ev = losexp(w, "drained by a wraith")
    assert not w.hero.alive
    assert any(isinstance(e, DeathEvent) and e.by == "drained by a wraith" for e in ev)
    assert any(e.text == "Goodbye level 1." for e in ev)


def test_losexp_at_level_one_without_drainer_resets_xp():
    """Divine anger (C: losexp(NULL)): u.uexp = 0 without losing the
    level, and the message is suppressed -- it is gated on
    `u.ulevel > 1 || drainer`, whose comment says "Goodbye level 1."
    would read as fatal (exper.c 219-224, 244).  Note that the
    resists_drli() early return is still checked for a NULL drainer
    (only "#levelchange" skips it, exper.c 212-217)."""
    w = make_world()
    you(w.hero).uexp = 19
    ev = losexp(w, None)
    assert w.hero.alive
    assert you(w.hero).ulevel == 1
    assert you(w.hero).uexp == 0
    assert all("Goodbye" not in e.text for e in ev if isinstance(e, MessageEvent))


def test_losexp_levelchange_is_never_fatal():
    """The wizard-mode override (exper.c 212-217): a drainer of
    "#levelchange" is replaced by NULL -- which also skips the
    resists_drli() check -- so the level-1 reset happens without
    dying."""
    w = make_world()
    you(w.hero).uexp = 19
    ev = losexp(w, "#levelchange")
    assert w.hero.alive
    assert you(w.hero).ulevel == 1
    assert you(w.hero).uexp == 0
    assert all("Goodbye" not in e.text for e in ev if isinstance(e, MessageEvent))
