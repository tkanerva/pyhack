"""The mon-vs-mon combat wave (Wave 62; core.mhitm + the monmove arms).

The C spans pinned here (verified against the clone):

  - mhitm.c mattackm 293-592 (the find_mac + m_lev differential, the
    confused +4, the grid-bug angle gate, the NATTK loop with
    getmattk, ``dieroll = rnd(20 + i)``, the hitval add-then-subtract,
    the hitmm / missmm dispatch, the passivemm tail, the death early
    exits), hitmm 644-732 (the verb switch + the silver-sear line),
    mdamagem 1016-1119 (the dice + apply), missmm 76-91, passivemm
    1304-1457 (the FIRST-AT_NONE-slot scan, the dice, the assess_dmg
    tail), mdisplacem 179-267 (the 1-in-7 gate, the wake writes, the
    swap), mswingsm 1283-1297, noises 27-38;
  - monmove.c m_move_aggress 2089-2119 (the m_at head, the AGR_DIED
    exit, the return-attack accumulator gate) and the m_move arms
    2023-2039 (ALLOW_M -> m_move_aggress; ALLOW_MDISP -> mdisplacem);
  - mon.c mfndpos 2304-2321 + mm_displacement 2456-2477 (the
    displacement candidate gate; the aggression rows are dead -- no
    zombie machinery, no worms).

The porting contract: mattackm APPLIES its damage in place (the loop
reacts to death mid-sequence) and returns ``(result, events)``; the
messages ride the events list."""

from conftest import SeqRng, make_hero, make_map, make_monster, make_world

from core import mhitm, monmove, rules
from core.events import DamageEvent, DeathEvent, MessageEvent
from core.monst import MONS, PM_NAMES
from core.objects import ObjType
from core.types import Item, Monster


def _row(kind: str):
    ptr = MONS[PM_NAMES.index(kind)]
    assert ptr is not None
    return ptr


def _mon(kind: str, pos=(8, 4), **kw) -> Monster:
    """A monster carrying its table row (the test_monmove _mon
    helper's shape; a kind without a MONSTER_STATS row passes its
    table-row vitals).  The id derives from the kind with spaces
    stripped (conftest's ``f"{kind}_0"`` would keep them)."""
    ptr = _row(kind)
    kw.setdefault("hp", max(ptr.cwt // 100, 8))
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", ptr.ac or 10)
    kw.setdefault("id", f"{kind.replace(' ', '_')}_0")  # spaces -> underscores
    return make_monster(
        kind=kind,
        pos=pos,
        name=kind.capitalize(),
        mdata=ptr,
        mnum=ptr.pmidx,
        **kw,
    )


def _world(monsters=(), hero=None):
    w = make_world(
        map=make_map(),
        hero=hero or make_hero(pos=(2, 2)),
        monsters=monsters,
    )
    w.lev = 1
    return w


def _msgs(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def _attack(w, magr, mdef, rng):
    """Drive ``mattackm``'s effect-yielding generator through the core
    driver (PLAN-MHITM-PURE.md): returns the historical ``(result,
    events)`` pair (the result bits and the applied event stream)."""
    produce = mhitm.mattackm
    return rules.run_effects(w, produce(w, magr, mdef, rng), rng)


def _displace(w, magr, mdef, rng, quietly=False):
    """The ``mdisplacem`` twin of ``_attack``."""
    produce = mhitm.mdisplacem
    return rules.run_effects(w, produce(w, magr, mdef, quietly, rng), rng)


def _sight(w):
    """The all-floor fixture's sight: vision_recalc then every square
    marked clear (the test_monmove _fill_sight pattern)."""
    from core.vision import vision_recalc

    vision_recalc(w)
    m = w.map
    m.viz_clear = [[True] * m.width for _ in range(m.height)]


# ------------------------------------------------------------
# mattackm: the differential + the melee arms
# ------------------------------------------------------------


def test_mattackm_orc_bare_handed_hit_message_and_damage():
    """C 321 + 441 + 644-732: the orc attacks the goblin (both
    adjacent).  The differential is find_mac(goblin) + m_lev = the
    goblin ROW's ac (10, the _mon override) + 0; the dieroll is
    rnd(20) and tmp > dieroll lands the hit -- "the Orc hits it."
    (the AT_WEAP bare-handed verb; the mon_nam reduction) and the
    goblin loses d(1, 8) hp through the choke point (the preset is
    returned verbatim: 8)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)  # gv.vis: the hit line, not the noises arm
    rng = SeqRng(1, 8)  # rnd(20 + 0) == 1 -> tmp 10 > 1: hit; d(1,8) = 8
    hp_before = goblin.hp
    result, events = _attack(w, orc, goblin, rng)
    assert result & mhitm.M_ATTK_HIT
    assert goblin.hp == hp_before - 8
    assert "the Orc hits it." in _msgs(events)


def test_mattackm_dieroll_boundary_miss():
    """C 441: ``tmp > dieroll`` -- with tmp = 10 (the goblin row's ac),
    a dieroll of 10 MISSES (not strictly greater) and 9 HITS.  The
    miss line is C 76-91's "misses" (no vision: the noises arm --
    pinned separately)."""
    w = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("goblin", pos=(7, 4))])
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    hp_before = goblin.hp
    result, _events = _attack(w, orc, goblin, SeqRng(10))
    assert result == mhitm.M_ATTK_MISS
    assert goblin.hp == hp_before
    # 9: a hit (the boundary moved by one)
    result, _events = _attack(w, orc, goblin, SeqRng(9, 5))
    assert result & mhitm.M_ATTK_HIT  # d(1,8) = 5


def test_mattackm_confused_defender_gets_plus4_and_wakes():
    """C 322-325: a confused defender adds 4 to the to-hit differential
    AND wakes (msleeping = 0).  The goblin (ac 10) at sleep 3:
    tmp = 10 + 0 + 4 = 14, so a dieroll of 13 HITS (without the +4 it
    would miss) and the sleep counter clears."""
    w = _world(
        monsters=[_mon("orc", pos=(8, 4)), _mon("goblin", pos=(7, 4), sleeping=3)]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    result, _events = _attack(w, orc, goblin, SeqRng(13, 4))
    assert result & mhitm.M_ATTK_HIT  # d(1,8) = 4
    assert goblin.sleeping == 0  # the wake write


def test_mattackm_helpless_attacker_does_nothing():
    """C 310: helpless(magr) -> M_ATTK_MISS, no draw (the empty SeqRng
    is the tripwire)."""
    w = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("goblin", pos=(7, 4))])
    orc = w.actors["orc_0"]
    orc.sleeping = 2
    result, events = _attack(w, orc, w.actors["goblin_0"], SeqRng())
    assert result == mhitm.M_ATTK_MISS
    assert events == []


def test_mattackm_grid_bug_cannot_attack_at_angle():
    """C 316-318: a grid bug at an angle (neither x nor y equal)
    returns M_ATTK_MISS with no draw; the SAME bug head-on (same y)
    passes the gate and spends its die."""
    w = _world(monsters=[_mon("grid bug", pos=(8, 4)), _mon("goblin", pos=(7, 3))])
    bug = w.actors["grid_bug_0"]
    goblin = w.actors["goblin_0"]
    result, events = _attack(w, bug, goblin, SeqRng())
    assert result == mhitm.M_ATTK_MISS
    assert events == []
    # head-on (same y): the gate passes -- rnd(20) == 20 vs tmp = 10:
    # the miss rides the unseen noises arm
    goblin.pos = (7, 4)
    result, events = _attack(w, bug, goblin, SeqRng(20))
    assert result == mhitm.M_ATTK_MISS
    assert "You hear some noises." in _msgs(events)


def test_mattackm_elf_hates_orcs_plus1():
    """C 354-355: is_elf(pa) && is_orc(pd) adds 1 to the differential.
    The elf vs the orc (ac 10): tmp = 10 + 0 + 1 = 11, so a dieroll of
    11 MISSES (11 > 11 is false... the hit needs tmp > dieroll: 11 >
    11 fails) but 10 HITS (11 > 10 -- without the +1, 10 > 10 also
    fails: the +1 is load-bearing)."""
    w = _world(monsters=[_mon("elf", pos=(8, 4)), _mon("orc", pos=(7, 4))])
    elf = w.actors["elf_0"]
    orc = w.actors["orc_0"]
    result, _events = _attack(w, elf, orc, SeqRng(11))
    assert result == mhitm.M_ATTK_MISS  # 11 > 11: no hit
    result, _events = _attack(w, elf, orc, SeqRng(10, 6))
    assert result & mhitm.M_ATTK_HIT  # 11 > 10: the +1 fired; d(1,8)=6


def test_mattackm_mundetected_defender_is_revealed():
    """C 328-330: the mundetected clear is live (the message arms are
    the named skip -- no event, but the state write happens)."""
    w = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("goblin", pos=(7, 4))])
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    goblin.mundetected = True
    # Wave 247: the unconditional grow_up tail (mhitm.c 1116) spends
    # two draws after the kill: rnd(goblin m_lev + 1) then rn2(max_increase)
    _attack(w, orc, goblin, SeqRng(1, 8, 1, 0))
    assert goblin.mundetected is False


def test_mattackm_orc_kills_goblin_returns_def_died():
    """C 577-578: the defender dies to the damage -- the loop returns
    M_ATTK_DEF_DIED (the early exit) and the death events ride the
    list (apply_damage's DeathEvent + the ☠️ line)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=1, max_hp=1),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    # hit, d(1,8)=1 + the grow_up tail's two draws (Wave 247)
    result, events = _attack(w, orc, goblin, SeqRng(1, 1, 1, 0))
    assert result & mhitm.M_ATTK_DEF_DIED
    assert not goblin.alive
    assert any("dies" in m for m in _msgs(events))


def test_mattackm_same_kind_reads_it_too():
    """C 704: mon_nam_too -- two monsters of the SAME kind read
    "it, too" in the hit line (the C "himself, too" shape)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("orc", pos=(7, 4), id="orc_1"),
        ]
    )
    att = w.actors["orc_0"]
    vic = w.actors["orc_1"]
    _sight(w)
    result, events = _attack(w, att, vic, SeqRng(1, 3))
    assert result & mhitm.M_ATTK_HIT
    assert "the Orc hits it, too." in _msgs(events)


# ------------------------------------------------------------
# passivemm (C 1304-1457)
# ------------------------------------------------------------


def test_passivemm_floating_eye_freeze_line_and_damage():
    """C 1317-1328 + 1363-1456: the DEFENDER's passive fires -- the
    orc attacks the floating eye, and the eye's passive slot is
    (AT_NONE, AD_PLYS, 0, 70): damn 0 so the dice are d(mlevel + 1,
    70) = d(3, 70) (mlevel 2: three 70-sided dice, presets 30+40+5 =
    75); the rn2(3) gate (1: truthy) keeps it; the AD_PLYS arm's port
    shape is the plain-damage stand-in ("the Orc is frozen by it." --
    magr is the ATTACKER; the paralyze machinery is the named skip);
    assess_dmg applies 75 to the orc (hp 8 -> dead: AGR_DIED).

    The orc's own attack: its slot 0 is AT_WEAP -- the dieroll is
    spent (a miss at 20); the passive fires regardless of the hit
    (C 572-575: the passivemm arm runs on every attk slot)."""
    w = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("floating eye", pos=(7, 4))])
    orc = w.actors["orc_0"]
    eye = w.actors["floating_eye_0"]
    _sight(w)  # gv.vis: the frozen line
    # draws: the dieroll rnd(20) (miss), d(3,70) = 30+40+5, the
    # rn2(3) gate = 1
    result, events = _attack(w, orc, eye, SeqRng(20, 30, 40, 5, 1))
    assert "the Orc is frozen by it." in _msgs(events)
    assert not orc.alive  # 75 damage vs 8 hp
    assert result & mhitm.M_ATTK_AGR_DIED
    assert eye.alive  # the eye took nothing


def test_passivemm_blue_jelly_cold_chill():
    """C 1332-1349 + 1394-1404: the DEFENDER's passive -- the orc
    attacks the blue jelly, whose passive slot is (AT_NONE, AD_COLD,
    0, 6): d(mlevel + 1, 6) = d(5, 6) (mlevel 4: five 6-sided dice,
    presets 3+4+5+6+1 = 19); the rn2(3) gate (1) keeps it; the orc
    does not resist cold, so "the Orc is suddenly very cold!" and 19
    lands on the orc (hp 8 -> dead, AGR_DIED)."""
    w = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("blue jelly", pos=(7, 4))])
    orc = w.actors["orc_0"]
    jelly = w.actors["blue_jelly_0"]
    _sight(w)  # gv.vis: the cold line
    # draws: the dieroll (miss at 20), the passive dice d(5,6), the
    # rn2(3) gate = 1
    result, events = _attack(w, orc, jelly, SeqRng(20, 3, 4, 5, 6, 1, 1))
    assert "the Orc is suddenly very cold!" in _msgs(events)
    assert not orc.alive  # 19 damage vs 8 hp
    assert result & mhitm.M_ATTK_AGR_DIED
    assert jelly.alive


def test_passivemm_no_passive_no_draw():
    """C 1317-1322 + 1323-1328: a monster whose slots are ALL the
    all-zero NO_ATK filler (the goblin: one AT_WEAP + fillers) has no
    passive -- the scan finds its first AT_NONE (a 0/0 filler) and
    returns without spending a die (the empty-tail tripwire)."""
    w = _world(monsters=[_mon("goblin", pos=(8, 4)), _mon("orc", pos=(7, 4))])
    goblin = w.actors["goblin_0"]
    orc = w.actors["orc_0"]
    # the goblin attacks the orc: the AT_WEAP slot rolls (hit, d(1,4)
    # = 4), then the orc's passive scan finds nothing -- NO extra
    # draws.  The orc's hp is max(cwt // 100, 8) = max(8, 8) = 8 (the
    # table row's cwt 850 -> 8), so 8 - 4 = 4: it survives.
    result, _events = _attack(w, goblin, orc, SeqRng(1, 4))
    assert result & mhitm.M_ATTK_HIT
    assert orc.hp == 8 - 4


# ------------------------------------------------------------
# hitmm messages (C 644-732)
# ------------------------------------------------------------


def test_hitmm_unseen_action_is_noises():
    """C 358-359 + 88-90: gv.vis false (no vision matrix -- a bare
    make_world) routes the hit through ``noises``: "You hear some
    noises." -- and the hero at (2, 2) is > 15 squares?  No: distmin
    ((8,4),(2,2)) = 6, so NO " in the distance" tail."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    # no _sight(): can_see is False everywhere -> gv.vis false
    result, events = _attack(w, orc, goblin, SeqRng(1, 8))
    assert result & mhitm.M_ATTK_HIT
    assert "You hear some noises." in _msgs(events)
    assert not any("distance" in m for m in _msgs(events))


def test_hitmm_silver_sear_line():
    """C 652-655 + 706-726: the silverhit gate (weaponhit && SILVER
    material) against a silver-HATING defender (the were / vampire /
    demon / shade / imp rows).  The wererat wields a silver weapon
    (the table's first SILVER row); the attacker is the wererat, the
    defender a were (hates silver) -- the sear line rides: "<name>'s
    <weapon> sears it flesh!" under the port's pronoun reductions.
    The swing line (mswingsm) needs sight too.  The ATTACKER must be
    a weapon-hitting kind (the wererat's AT_TUCH is not a weaponhit
    in C 652-653): the ORC (AT_WEAP) wields the silver blade against
    the were (hates silver)."""
    from core.objects import OBJECTS, Material, W_WEP

    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("wererat", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    att = w.actors["orc_0"]
    vic = w.actors["wererat_0"]
    # the attacker wields a SILVER weapon
    silver_otyp = None
    for idx, row in enumerate(OBJECTS):
        if row is not None and getattr(row, "material", None) is not None:
            if row.material == Material.SILVER:
                silver_otyp = idx
                break
    assert silver_otyp is not None, "no SILVER row in OBJECTS"
    wep = Item(
        id="w_wep",
        otype=0,
        name="silver blade",
        otyp=silver_otyp,
        oclass=0,
        quan=1,
        owornmask=W_WEP,
    )
    att.inventory.append(wep)
    _sight(w)
    # draws: dieroll rnd(20)=1 (hit), then _ad_phys -> dmgval: the
    # silver arrow's base rnd(5)=2, then the silver-vs-wererat
    # _silver_dmg rnd(20)=3 (the Wave-237 weapon-damage arm).
    result, events = _attack(w, att, vic, SeqRng(1, 2, 3))
    assert result & mhitm.M_ATTK_HIT
    msgs = _msgs(events)
    assert any("swings" in m and "silver blade" in m for m in msgs)
    assert any("sears" in m and "silver blade" in m for m in msgs)
    assert any("flesh" in m for m in msgs)


# ------------------------------------------------------------
# The AT_WEAP wield arm (Wave 65: C 406-411 + select_hwep,
# weapon.c 705-741)
# ------------------------------------------------------------


def _wielded_item(kind: str, carrier: str, item_id: str, wield: bool = True) -> Item:
    """A real-otyp fixture item carried (and optionally wielded) by
    `carrier` -- the hand-built pattern of the silver-sear test above,
    with the fine oclass so core.weapon's hitval reads the real row."""
    from core.objects import ObjClass, ObjType, W_WEP
    from core.types import ObjectType

    otyp = int(ObjType[kind.upper().replace(" ", "_").replace("-", "_")])
    it = Item(
        id=item_id,
        otype=ObjectType.WEAPON,
        name=kind,
        otyp=otyp,
        oclass=int(ObjClass.WEAPON),
        quan=1,
        carrier=carrier,
        owornmask=int(W_WEP) if wield else 0,
    )
    return it


def test_select_hwep_orc_prefers_club_over_dagger():
    """weapon.c 691-701 + 729-737: the orc carries a dagger AND a club;
    the HWEP table puts CLUB (row 34) AFTER DAGGER (row 40), so the
    first pack hit in TABLE order wins -- the CLUB.  Pure: no draw."""
    w = _world(monsters=[_mon("orc", pos=(8, 4))])
    orc = w.actors["orc_0"]
    dagger = _wielded_item("dagger", "orc_0", "w_dagger", wield=False)
    club = _wielded_item("club", "orc_0", "w_club", wield=False)
    orc.inventory.extend([dagger, club])
    from core import mthrowu

    assert mthrowu.select_hwep(w, orc) is club


def test_select_hwep_giant_prefers_club():
    """C 721-722: a giant loves clubs -- the giant row carries a dagger
    and a two-handed sword; the is_giant arm's Oselect(CLUB) comes
    BEFORE the table scan, and the table's first row the giant CAN
    carry is the two-handed sword (row 4, big -- the giant is
    M2_STRONG and shieldless)."""
    w = _world(monsters=[_mon("giant", pos=(8, 4))])
    giant = w.actors["giant_0"]
    dagger = _wielded_item("dagger", "giant_0", "w_dagger", wield=False)
    ths = _wielded_item("two-handed sword", "giant_0", "w_ths", wield=False)
    giant.inventory.extend([dagger, ths])
    from core import mthrowu

    # no club carried: the preference arm misses, the table scan picks
    # the two-handed sword (the giant is strong, no shield)
    assert mthrowu.select_hwep(w, giant) is ths
    # with a club carried, the giant arm returns it (C's Oselect returns)
    club = _wielded_item("club", "giant_0", "w_club", wield=False)
    giant.inventory.append(club)
    assert mthrowu.select_hwep(w, giant) is club


def test_select_hwep_bimanual_gate_kobold():
    """C 733: only STRONG monsters wield big weapons -- the kobold row
    is not M2_STRONG, so the big two-handed sword (table row 4) is
    skipped and the small dagger (row 40) wins."""
    w = _world(monsters=[_mon("kobold", pos=(8, 4))])
    kob = w.actors["kobold_0"]
    dagger = _wielded_item("dagger", "kobold_0", "w_dagger", wield=False)
    ths = _wielded_item("two-handed sword", "kobold_0", "w_ths", wield=False)
    kob.inventory.extend([dagger, ths])
    from core import mthrowu

    assert mthrowu.select_hwep(w, kob) is dagger


def test_select_hwep_silver_gate_wererat():
    """C 734-735: a silver-HATING monster (the wererat row: M2_WERE)
    will not pick silver weapons -- carrying the silver saber AND a
    club, the silver saber (table row 13) is skipped and the club wins."""
    w = _world(monsters=[_mon("wererat", pos=(8, 4))])
    rat = w.actors["wererat_0"]
    saber = _wielded_item("silver saber", "wererat_0", "w_saber", wield=False)
    club = _wielded_item("club", "wererat_0", "w_club", wield=False)
    rat.inventory.extend([saber, club])
    from core import mthrowu

    assert mthrowu.select_hwep(w, rat) is club


def test_mattackm_armed_monster_spends_the_attack_wielding():
    """C 406-410: the bare-handed orc (no wielded weapon) carries a
    dagger -- the AT_WEAP arm sets NEED_HTH_WEAPON, mon_wield_item wields
    it and returns 1, and mattackm RETURNS M_ATTK_MISS (the wield spent
    the attack slot; no dieroll, no damage -- the empty-SeqRng tripwire).
    The wield itself draws nothing (select_hwep + setuwep are pure)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    dagger = _wielded_item("dagger", "orc_0", "w_dagger", wield=False)
    orc.inventory.append(dagger)
    hp_before = goblin.hp
    result, events = _attack(w, orc, goblin, SeqRng())
    assert result == mhitm.M_ATTK_MISS
    assert goblin.hp == hp_before
    assert dagger.owornmask & 0x100  # W_WEP: the wield landed
    assert orc.weapon_check == 1  # NEED_WEAPON (mon_wield_item's reset)
    assert _msgs(events) == []


def test_mattackm_bare_handed_tripwire_unchanged():
    """The EMPTY-pack orc still attacks bare-handed (select_hwep
    returns None -> mon_wield_item resets to NEED_WEAPON and returns 0
    -> the fall-through runs with mwep = None).  The draw stream is the
    SAME as the Wave-62 pin: rnd(20) then d(1,8) -- no wield die."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    hp_before = goblin.hp
    result, events = _attack(w, orc, goblin, SeqRng(1, 8))
    assert result & mhitm.M_ATTK_HIT
    assert goblin.hp == hp_before - 8


def test_mattackm_wielded_dagger_moves_the_dieroll_boundary():
    """The follow-up armed hit (C 412-416): the orc ALREADY wields a
    dagger -- the gate ORs, so NEED_WEAPON re-triggers
    mon_wield_item, but the same-otyp early return (weapon.c 851-855)
    makes it harmless (0 back; no wield of the carried dagger -- it
    stays unwielded).  The dagger's hitbon 2 moves the differential to
    12, so a dieroll of 11 HITS (bare-handed 10 would miss) and 12
    MISSES (boundary moved by the weapon)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    dagger = _wielded_item("dagger", "orc_0", "w_dagger")
    orc.inventory.append(dagger)
    _sight(w)
    hp_before = goblin.hp
    # draws (Wave 237): dieroll rnd(20)=11 (hit), the d(1,8) die = 8,
    # then _ad_phys -> dmgval: the wielded dagger adds its rnd(6) die
    # (preset 4 -> 12 total)
    result, events = _attack(w, orc, goblin, SeqRng(11, 8, 4))
    assert result & mhitm.M_ATTK_HIT
    assert goblin.hp == hp_before - 12  # the d(1,8)=8 + the dagger die 4
    msgs = _msgs(events)
    assert any("swings" in m and "dagger" in m for m in msgs)
    # the boundary: 12 misses (11 hit above; the weapon moved it by one)
    result, _events = _attack(w, orc, goblin, SeqRng(12, 8))
    assert result == mhitm.M_ATTK_MISS


# ------------------------------------------------------------
# mdisplacem (C 179-267)
# ------------------------------------------------------------


def test_mdisplacem_swaps_and_messages():
    """C 199 + 246-261: the 1-in-7 gate (rn2(7) != 0: the preset 3
    passes), the wake writes (sleeping 0), the swap and the "moves it
    out of its way!" line (the port's mon_nam / mhis reductions; the
    rider arm reads the attacker's row -- the displacer beast is not a
    rider, so "its").  Needs sight (C 222: the BOTH-seen shape)."""
    w = _world(
        monsters=[_mon("displacer beast", pos=(8, 4)), _mon("goblin", pos=(7, 4))]
    )
    displacer = w.actors["displacer_beast_0"]
    goblin = w.actors["goblin_0"]
    goblin.sleeping = 3
    _sight(w)
    result, events = _displace(w, displacer, goblin, SeqRng(3))
    assert result == mhitm.M_ATTK_HIT
    assert displacer.pos == (7, 4)
    assert goblin.pos == (8, 4)
    assert goblin.sleeping == 0  # the wake write
    assert "the Displacer beast moves it out of its way!" in _msgs(events)


def test_mdisplacem_one_in_seven_failure():
    """C 199: rn2(7) == 0 (the preset 0) -- no swap, no line, no
    further draws (the gate short-circuits before the wake writes)."""
    w = _world(
        monsters=[_mon("displacer beast", pos=(8, 4)), _mon("goblin", pos=(7, 4))]
    )
    displacer = w.actors["displacer_beast_0"]
    goblin = w.actors["goblin_0"]
    goblin.sleeping = 3
    result, events = _displace(w, displacer, goblin, SeqRng(0))
    assert result == mhitm.M_ATTK_MISS
    assert displacer.pos == (8, 4)
    assert goblin.pos == (7, 4)
    assert goblin.sleeping == 3  # the failure short-circuits BEFORE the wake
    assert events == []


# ------------------------------------------------------------
# m_move_aggress (C 2089-2119) + the mmove arms
# ------------------------------------------------------------


def test_m_move_aggress_return_attack_fires_when_stocked():
    """C 2105-2117 (Wave 63 re-grounding): the return-attack gate needs
    the defender's movement accumulator (``movement > rn2(12)``);
    refill_movement (mcalcmove) now stocks it, so with the goblin at a
    full ration the gate FIRES: the goblin counter-attacks, spending
    NORMAL_SPEED from its accumulator (9 <= 12, so C's else arm zeroes
    it).  Draws, in C's order: the orc's dieroll rnd(20) (hit), the
    d(1,8) damage, the rn2(4) gate (nonzero), the movement comparison
    rn2(12) (0 -- the goblin's ration passes), then the goblin's own
    attack: rnd(20) (a miss -- the counter-attack's own luck) and NO
    damage die."""
    w = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("goblin", pos=(7, 4))])
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    goblin.movement = 9  # a stocked ration (the goblin row's speed: 9)
    goblin.hp = 40  # survives the counter-attack's d(1,4) for the pin
    hp_before = goblin.hp
    # the goblin's counter-attack: rnd(20) 20 -> MISS (no damage die)
    mstatus, events = monmove.m_move_aggress(w, orc, (7, 4), SeqRng(1, 8, 1, 0, 20))
    assert mstatus == monmove.MMOVE_DONE
    assert goblin.hp == hp_before - 8  # the orc's hit landed
    assert goblin.movement == 0  # C's else arm: 9 <= NORMAL_SPEED -> 0
    assert goblin.pos == (7, 4)  # no swap, no displacement
    assert orc.pos == (8, 4)


def test_m_move_aggress_empty_accumulator_blocks_the_return_attack():
    """The dead-gate case, kept as the gate's other half: a monster
    with NO ration (C's freshly-created zero) cannot pass
    ``movement > rn2(12)`` -- the attack lands (MMOVE_DONE, no
    counter-attack) and NO further draw is spent (C's short-circuit:
    the movement test is the gate's last conjunct).  The empty tail of
    the SeqRng is the tripwire."""
    w = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("goblin", pos=(7, 4))])
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    hp_before = goblin.hp
    # draws: the dieroll rnd(20) (hit), the d(1,8), the rn2(4) gate
    # (nonzero), the movement test (0: fails even before the die --
    # the goblin's accumulator is 0 and rn2(12) >= 0)
    mstatus, events = monmove.m_move_aggress(w, orc, (7, 4), SeqRng(1, 8, 1, 0))
    assert mstatus == monmove.MMOVE_DONE
    assert goblin.hp == hp_before - 8
    assert goblin.pos == (7, 4)  # no swap, no counter-attack
    assert orc.pos == (8, 4)


def test_m_move_aggress_attacker_dies_returns_mmove_died():
    """C 2102-2103: the aggressor dies attacking -- the floating eye's
    freeze passive (d(3,70) = 40+40+5 = 85 vs the orc's 15 hp) kills
    the orc mid-combat; MMOVE_DIED and the eye survives."""
    w = _world(
        monsters=[
            _mon("floating eye", pos=(8, 4), hp=8, max_hp=8),
            _mon("orc", pos=(7, 4)),
        ]
    )
    eye = w.actors["floating_eye_0"]
    orc = w.actors["orc_0"]
    # the orc's slot 0 is AT_WEAP (a melee slot): the dieroll rnd(20)
    # is spent (a miss at 20), then the passive fires (the eye is the
    # defender): d(3,70) + the rn2(3) gate
    mstatus, _events = monmove.m_move_aggress(w, orc, (8, 4), SeqRng(20, 40, 40, 5, 1))
    assert not orc.alive  # 85 damage vs 15 hp
    assert mstatus == monmove.MMOVE_DIED
    assert eye.alive


def test_mmove_confused_monster_attacks_the_monster_in_its_square():
    """C 2023-2025 + mfndpos 2204: a CONFUSED monster's flag carries
    ALLOW_ALL (ALLOW_M included), so a monster-occupied square IS a
    candidate; when selected, m_move_aggress runs -- the confused orc
    at (8, 4) attacks the goblin at (7, 4) instead of walking."""
    w = _world(
        monsters=[_mon("orc", pos=(8, 4), confused=3), _mon("goblin", pos=(7, 4))]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    hp_before = goblin.hp
    # draws: the confused selection -- the confused branch draws
    # !rn2(++chcnt) PER CANDIDATE (the pre-increment at draw time;
    # the first candidate's die is rn2(1) == 0, always selecting).
    # The scan offers 8 candidates in (x outer, y inner) order:
    # (7,3) (7,4) (7,5) (8,3) (8,5) (9,3) (9,4) (9,5).  To select
    # (7,4) -- the goblin's square -- the dice are 0 (select), 0
    # (select, replaces), 1 (no select; rn2(k) >= 1 for k >= 2),
    # then 1 for every later candidate.  Then the dieroll rnd(20)
    # (hit), the d(1,8), the rn2(4) gate (dead: movement 0 -- the
    # gate's first draw is spent).
    mstatus, events = monmove.mmove(w, orc, SeqRng(0, 0, 1, 1, 1, 1, 1, 1, 1, 8, 0))
    assert mstatus == monmove.MMOVE_DONE
    assert goblin.hp == hp_before - 8
    assert orc.pos == (8, 4)  # it did not move -- it attacked


# ------------------------------------------------------------
# mcalcmove / refill_movement (mon.c 1126-1168, allmain.c 231-235)
# ------------------------------------------------------------


def test_mcalcmove_speed_six_rounds_on_the_die():
    """C 1162-1165: the speed-6 goblin row (mmove 6) has mmove_adj 6 --
    a rn2(12) below 6 rounds UP to 12, at-or-above 6 earns the bare 0.
    One draw per call (the rounding arm is C's unconditional die)."""
    w = _world(monsters=[_mon("goblin", pos=(8, 4))])
    goblin = w.actors["goblin_0"]
    assert monmove.mcalcmove(goblin, SeqRng(5)) == 12  # 5 < 6: up
    assert monmove.mcalcmove(goblin, SeqRng(6)) == 0  # 6 >= 6: down


def test_mcalcmove_speed_twelve_is_already_a_multiple():
    """C 1162-1165: a speed-12+ row (the orc: mmove 9... the displacer
    beast: 12) has mmove_adj 0, so the rounding is a no-op -- but the
    die is STILL spent (C's arm has no short-circuit; the port keeps it
    as the draw-order tripwire)."""
    w = _world(monsters=[_mon("displacer beast", pos=(8, 4))])
    displacer = w.actors["displacer_beast_0"]
    assert displacer.mdata.mmove == 12
    assert monmove.mcalcmove(displacer, SeqRng(11)) == 12


def test_mcalcmove_mslow_scales_the_base_speed():
    """C 1138-1144 (Wave 227): a slowed monster loses 1/3 of its speed
    below NORMAL_SPEED ((2*m + 1) // 3) and 2/3 above (4 + m // 3).
    ``m_moving=False`` reads the arm alone (no rounding draw)."""
    from core.monst_defs import MSLOW

    w = _world(monsters=[_mon("goblin", pos=(8, 4))])
    goblin = w.actors["goblin_0"]
    assert goblin.mdata.mmove == 6
    goblin.mspeed = MSLOW
    assert monmove.mcalcmove(goblin, SeqRng(), m_moving=False) == 4  # (2*6+1)//3
    w2 = _world(monsters=[_mon("displacer beast", pos=(8, 4))])
    beast = w2.actors["displacer_beast_0"]
    assert beast.mdata.mmove == 12
    beast.mspeed = MSLOW
    assert monmove.mcalcmove(beast, SeqRng(), m_moving=False) == 8  # 4 + 12//3


def test_mcalcmove_mfast_adds_a_third():
    """C 1145-1146: a hasted monster earns (4*m + 2) // 3 -- the +2 is
    what keeps a speed-1 monster's haste from being a no-op."""
    from core.monst_defs import MFAST

    w = _world(monsters=[_mon("goblin", pos=(8, 4))])
    goblin = w.actors["goblin_0"]
    goblin.mspeed = MFAST
    assert monmove.mcalcmove(goblin, SeqRng(), m_moving=False) == 8  # (4*6+2)//3
    w2 = _world(monsters=[_mon("displacer beast", pos=(8, 4))])
    beast = w2.actors["displacer_beast_0"]
    beast.mspeed = MFAST
    assert monmove.mcalcmove(beast, SeqRng(), m_moving=False) == 16  # (4*12+2)//3


def test_mcalcmove_mspeed_lands_before_the_rounding():
    """C's ORDER: the mspeed arm (1138-1146) runs BEFORE the m_moving
    rounding (1155-1166).  The hasted goblin's 8 is then rounded to a
    multiple of NORMAL_SPEED -- 8 % 12 == 8, so a rn2(12) below 8 rounds
    it UP to 12 and the rest leave the bare 0."""
    from core.monst_defs import MFAST

    w = _world(monsters=[_mon("goblin", pos=(8, 4))])
    goblin = w.actors["goblin_0"]
    goblin.mspeed = MFAST
    assert monmove.mcalcmove(goblin, SeqRng(7)) == 12  # 7 < 8: up
    assert monmove.mcalcmove(goblin, SeqRng(8)) == 0  # 8 >= 8: down
    # the un-hasted goblin's 6 rounds on the 6 threshold (the Wave-63 pin)
    goblin.mspeed = 0
    assert monmove.mcalcmove(goblin, SeqRng(5)) == 12
    assert monmove.mcalcmove(goblin, SeqRng(6)) == 0


def test_refill_movement_stocks_and_skips_the_hero_and_flat_monsters():
    """C allmain.c 231-235: every fmon monster earns one ration per
    round; C's fmon NEVER holds the player, and the port's flat-stat
    demo monsters (mdata None) keep the no-ration model -- neither
    draws.  The accumulator ADDS (C's `+=`): a stocked monster keeps
    its surplus."""
    w = _world(
        monsters=[_mon("goblin", pos=(8, 4)), _mon("displacer beast", pos=(9, 4))]
    )
    w.hero.movement = 99  # the hero is never refilled (C's fmon rule)
    w.actors["goblin_0"].movement = 5  # the surplus survives the +=
    monmove.refill_movement(w, SeqRng(6, 11))
    assert w.hero.movement == 99
    assert w.actors["goblin_0"].movement == 5  # 5 + 0 (the die 6 >= 6)
    assert w.actors["displacer_beast_0"].movement == 12  # 0 + 12 (adj 0)


def test_refill_movement_is_draw_free_for_flat_monsters():
    """A world with only flat-stat monsters and the hero draws NOTHING
    (the empty-SeqRng tripwire): the pinned demo draw streams stay put
    through Wave 63's end-of-turn refill."""
    from conftest import make_monster

    w = make_world()
    flat = make_monster("goblin", pos=(8, 4))  # no mdata
    flat.mdata = None
    w.actors[flat.id] = flat
    monmove.refill_movement(w, SeqRng())
    assert flat.movement == 0


def test_mfndpos_displacer_offers_displacement_candidate():
    """C 2304-2321 + mm_displacement 2456-2477: the displacer beast
    (M3_DISPLACES, MZ_LARGE) offers the goblin's (MZ_SMALL) square as
    an ALLOW_MDISP candidate; the ORC (not a displacer) does not."""
    w = _world(
        monsters=[
            _mon("displacer beast", pos=(8, 4)),
            _mon("goblin", pos=(7, 4)),
        ]
    )
    displacer = w.actors["displacer_beast_0"]
    poss, info = monmove.mfndpos(w, displacer, monmove.mon_allowflags(w, displacer))
    assert (7, 4) in poss
    i = poss.index((7, 4))
    assert info[i] & monmove.ALLOW_MDISP
    # the orc: the same square is NOT a candidate
    w2 = _world(monsters=[_mon("orc", pos=(8, 4)), _mon("goblin", pos=(7, 4))])
    orc = w2.actors["orc_0"]
    poss, _info = monmove.mfndpos(w2, orc, monmove.mon_allowflags(w2, orc))
    assert (7, 4) not in poss


def test_mmove_displacer_shoves_the_goblin_out():
    """C 2027-2039: the displacer beast's selected square is the
    goblin's (ALLOW_MDISP) -- mdisplacem swaps them and the move
    reports MMOVE_MOVED (C's mapping of M_ATTK_HIT).  The geometry:
    the displacer at (8, 4), the goblin at (7, 3) (the UNIQUE nearest
    candidate to the hero at (2, 2): dist2 34 vs the (7, 4) / (8, 3)
    squares' 37 / 38 and the (9, *) squares' 50+ -- the nearer arm
    keeps replacing while a candidate beats the RUNNING best), the
    hero far to the left so the approach is straight."""
    w = _world(
        monsters=[
            _mon("displacer beast", pos=(8, 4)),
            _mon("goblin", pos=(7, 3)),
        ]
    )
    displacer = w.actors["displacer_beast_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    # draws: the selection -- the FIRST candidate (7,3) selects
    # unconditionally (no die); the (7,4) square (dist2 37) does NOT
    # beat the running best (34), so the selection stays on (7,3)
    # with NO further die (the nearer arm, appr 1).  Then the
    # displace arm's rn2(7) gate (3: passes).
    mstatus, events = monmove.mmove(w, displacer, SeqRng(3))
    assert mstatus == monmove.MMOVE_MOVED
    assert displacer.pos == (7, 3)
    assert goblin.pos == (8, 4)
    assert "moves it out of its way!" in " ".join(_msgs(events))


# ------------------------------------------------------------
# Wave 64: the AT_GAZE / AT_ENGL / AT_BREA monster-target arms
# ------------------------------------------------------------


def test_mattackm_pyrolisk_gazes_and_burns_the_goblin():
    """C 492-495 + gazemm 736-803: the pyrolisk's gaze (the pyrolisk
    row: Attack(AT_GAZE, AD_FIRE, 2, 6) then the bite).  The draws,
    in C's order: the gaze's mdamagem d(2,6) (1024: presets 3 + 3 = 6,
    the fire damage through the choke point); then the Wave 238
    `mhitm_ad_fire` pair -- the negation rn2(10) (preset 9; no armour
    -> armpro 0 -> never negates) and `destroy_items`' limit roll
    rn2(5) (preset 4; 6 % 5 = 1 is not > 4 -> limit 1, empty pack ->
    0); then slot 1's melee dieroll rnd(20) (C 441: preset 19 vs
    tmp 10 -- a MISS, so the second slot adds no line).  The gaze line
    is C 750-756's (the mon_nam "it" reduction) and mdamagem prints no
    damage line of its own."""
    w = _world(
        monsters=[
            _mon("pyrolisk", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    pyr = w.actors["pyrolisk_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _attack(w, pyr, goblin, SeqRng(3, 3, 9, 4, 19))
    assert result & mhitm.M_ATTK_HIT  # the gaze hit
    assert goblin.hp == 14  # 20 - 6
    msgs = _msgs(events)
    assert "the Pyrolisk gazes at it..." in msgs
    # slot 1's melee miss (C 76-91 -- the missmm line)
    assert "the Pyrolisk misses it." in msgs


def test_mattackm_gaze_at_a_blind_defender_does_nothing():
    """C 758-764: the gate -- a BLIND defender (!mdef->mcansee, the
    port's per-actor ``blind`` counter) refuses the gaze: "but
    nothing happens." + M_ATTK_MISS and NO damage.  (C's pre-loop
    confused/+4 wake does NOT fire for a blind defender, so the
    blindness survives to the gate; a SLEEPING defender would not --
    C 322-325 wakes it before the loop -- which is why the blind
    state, not sleep, pins this gate.)  The gaze slot itself is
    DRAW-FREE; slot 1's bite still rolls its dieroll (C 441 -- the
    gate refused the gaze, not the attack), pinned as a miss."""
    w = _world(
        monsters=[
            _mon("pyrolisk", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20, blind=3),
        ]
    )
    pyr = w.actors["pyrolisk_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _attack(w, pyr, goblin, SeqRng(19))
    assert result == mhitm.M_ATTK_MISS
    assert goblin.hp == 20  # untouched (the bite missed on the die)
    msgs = _msgs(events)
    assert "the Pyrolisk gazes at it..." in msgs
    assert "but nothing happens." in msgs


def test_mattackm_gaze_from_an_invisible_aggressor_does_nothing():
    """C 760: `magr->minvis && !perceives(mdef->data)` -- an invisible
    aggressor the defender cannot perceive refuses the gaze ("but
    nothing happens." + M_ATTK_MISS).  Wave 226: Monster.minvis landed
    in Wave 221; the goblin's row has no M1_SEE_INVIS."""
    w = _world(
        monsters=[
            _mon("pyrolisk", pos=(8, 4), minvis=1),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    pyr = w.actors["pyrolisk_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _attack(w, pyr, goblin, SeqRng(19))
    assert result == mhitm.M_ATTK_MISS
    assert goblin.hp == 20  # untouched (the bite missed on the die)
    msgs = _msgs(events)
    assert "the Pyrolisk gazes at it..." in msgs
    assert "but nothing happens." in msgs


def test_mattackm_gaze_from_an_invisible_aggressor_lands_on_a_seeing_defender():
    """C 760's mirror: a defender whose row carries M1_SEE_INVIS (the
    Angel's row does, and it has no MR_FIRE) PERCEIVES the invisible
    aggressor -- the gate passes and the fire gaze lands (the d(2,6)
    presets 3 + 3 = 6, then the negation rn2(10) and the
    `destroy_items` rn2(5) -- the Angel is fire-vulnerable, so
    `resists_fire` is false and the damage rides)."""
    w = _world(
        monsters=[
            _mon("pyrolisk", pos=(8, 4), minvis=1),
            _mon("Angel", pos=(7, 4), hp=40, max_hp=40),
        ]
    )
    pyr = w.actors["pyrolisk_0"]
    angel = w.actors["Angel_0"]
    _sight(w)
    result, events = _attack(w, pyr, angel, SeqRng(3, 3, 9, 4, 19))
    assert result & mhitm.M_ATTK_HIT
    assert angel.hp == 34  # 40 - 6


def test_mattackm_engulf_to_hit_gate_and_gulp_arms():
    """C 510-536 + gulpmm 849-967 (the live subset): the trapper's
    AT_ENGL (the trapper row: Attack(AT_ENGL, AD_WRAP, 1, 6) then
    (AT_ENGL, AD_PHYS, 2, 6)).  The to-hit is C 528's
    ``tmp > rnd(20 + i)`` (tmp = find_mac(goblin) 10 + 0); a MISS
    runs missmm (C 534, no gulpmm call -- the empty-SeqRng tripwire
    would pop otherwise).  A HIT runs gulpmm: the size gate passes
    (the trapper MZ_HUGE >= the goblin MZ_HUMAN; the monster-target
    arm never carries C's IRONBARS / steed / shade arms), the
    gv.vis "X engulfs it." line (862-866 -- the trapper is neither
    digests nor enfolds), the mdamagem d(1,6) (preset 5) and the
    BOTH-ALIVE restore line (951-964 -- "is expelled!"; the port
    runs the restore shape WITHOUT C's position swap, the module
    docstring's named skip).  The second slot misses on purpose
    (dieroll 19 vs 10) so the loop ends without a passive die."""
    w = _world(
        monsters=[
            _mon("trapper", pos=(8, 4), hp=30, max_hp=30),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    trapper = w.actors["trapper_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    # miss on slot 0 (dieroll 11 vs tmp 10), then slot 1 hits (1) and
    # the gulp's d(2,6) = 4 + 4 = 8
    result, events = _attack(w, trapper, goblin, SeqRng(11, 1, 4, 4))
    assert result & mhitm.M_ATTK_HIT
    assert goblin.hp == 12  # 20 - 8
    msgs = _msgs(events)
    assert "the Trapper misses it." in msgs  # slot 0's to-hit miss
    # C 862-866: the trapper's FIRST AT_ENGL row is AD_WRAP ->
    # enfolds() -> "encloses" (and the restore verb is "released")
    assert "the Trapper encloses it." in msgs  # slot 1's gulpmm line
    assert "the Goblin is released!" in msgs  # the both-alive restore line


def test_mattackm_engulf_trapped_defender_is_refused():
    """C 820 (engulf_target): a trapped defender (the port's ``stuck``
    stand-in, mhitu mtrapped_in_pit's precedent) cannot be swallowed --
    gulpmm returns M_ATTK_MISS with NO line and NO draw.  The to-hit
    die is spent at the mattackm site (C 528); the gate refuses
    silently after it."""
    w = _world(
        monsters=[
            _mon("trapper", pos=(8, 4), hp=30, max_hp=30),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20, stuck=2),
        ]
    )
    trapper = w.actors["trapper_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    # slot 0: to-hit miss (11 vs 10); slot 1: the to-hit HITS (1) but
    # the trapped gate refuses -- no gulpmm draws
    result, events = _attack(w, trapper, goblin, SeqRng(11, 1))
    assert result == mhitm.M_ATTK_MISS
    assert goblin.hp == 20  # untouched
    msgs = _msgs(events)
    assert "the Trapper misses it." in msgs
    assert not any("enclose" in m or "released" in m for m in msgs)


def test_mattackm_engulf_size_gate_blocks_a_huge_defender():
    """C 815-817 (engulf_target): a defender whose size is >= MZ_HUGE
    cannot be swallowed -- gulpmm returns M_ATTK_MISS with NO line
    and NO draw (the to-hit die is spent at the mattackm site, C
    528, then the gate refuses silently; the missmm / gulp lines
    never print).  The defender is the LURKER ABOVE (MZ_HUGE, both
    AT_ENGL rows, no other arms) rather than the trapper's own row,
    so the gate is the ONLY thing refusing -- a stuck-free, same-
    size defender (the mutation check: neutering the size gate
    turns THIS test red, the trapped-gate test's own defender
    would mask it)."""
    w = _world(
        monsters=[
            _mon("trapper", pos=(8, 4), hp=30, max_hp=30),
            _mon("lurker above", pos=(7, 4), hp=30, max_hp=30),
        ]
    )
    trapper = w.actors["trapper_0"]
    dragon = w.actors["lurker_above_0"]
    _sight(w)
    # slot 0: to-hit miss (11 vs 10); slot 1: the to-hit HITS (1) but
    # the size gate refuses (MZ_HUGE defender) -- no gulpmm draws
    result, events = _attack(w, trapper, dragon, SeqRng(11, 1))
    assert result == mhitm.M_ATTK_MISS
    assert dragon.hp == 30  # untouched
    msgs = _msgs(events)
    # ONE "misses" line: slot 0's to-hit miss (C 534's else arm).
    # Slot 1's to-hit HIT, so no missmm line -- and the gate refusal
    # inside gulpmm is SILENT (C 858-859: M_ATTK_MISS, no pline)
    assert msgs.count("the Trapper misses it.") == 1
    assert not any("enclose" in m or "released" in m for m in msgs)


def test_mattackm_red_naga_breath_at_point_blank_range_is_refused():
    """C 538-564 (the AT_BREA arm) + breamm 1092-1150's monster-target
    half (Wave 64): the red naga (the red-naga row: the bite then
    Attack(AT_BREA, AD_FIRE, 2, 6)) at ADJACENT range -- C 547's
    ``monnear`` gate refuses the ranged attack at point blank (C
    560-563: no attack this slot, attk = 0, NO draw).  Slot 0's BITE
    settles the damage (dieroll 1 vs tmp 10: hit; d(2,4) = 3 + 3 =
    6); slot 1's breath draws NOTHING (the adjacent refusal is the
    pin)."""
    w = _world(
        monsters=[
            _mon("red naga", pos=(8, 4), hp=30, max_hp=30),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    naga = w.actors["red_naga_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _attack(w, naga, goblin, SeqRng(1, 3, 3))
    # slot 0: the bite hits (1 vs 10), d(2,4) = 6; slot 1: the BREATH
    # arm refuses (adjacent -- C 560-563, attk = 0, no draw); the
    # remaining slots are NO_ATK (no draws)
    assert result & mhitm.M_ATTK_HIT
    assert goblin.hp == 14  # 20 - 6
    assert not any("breathes" in m for m in _msgs(events))


def test_mattackm_red_naga_breathes_fire_at_a_distant_monster():
    """C 538-564 + breamm's monster-target half (Wave 64): the red
    naga at (8, 4), the goblin THREE squares east (11, 4) -- lined
    up, not adjacent, so C 548-559 runs breamm(magr, mattk, mdef).
    The draws, in C's order:

    - slot 0's bite: the distmin > 1 gate (C 429-431) refuses --
      NO draw;
    - the breath gate ``rn2(3)`` (C 1117): preset 1 (nonzero -> may
      breathe);
    - the beam range ``rn1(7,7)`` (dobuzz): preset 0 -> range 7;
    - the goblin square's ``zap_hit`` ``rn2(20)``: preset 1 -> the
      goblin's ac 10, ``3 - 1 = 2 < 10`` -> HIT (a positive ac
      spends no ``ac_value`` draw);
    - the fire effect ``d(2,6)``: presets 3 + 3 = 6;
    - the Wave-223 fire tail: burnarmor's ``rn2(5)`` preset 1 (torso
      tier, TRUE on the gearless goblin) and the two ``!rn2(3)``
      gates preset 1 each;
    - the beam walks out of bounds east and bounces (C 4848: a
      straight E/W ray reverses with NO draw, bounce_dir 4682) and
      walks home; every remaining square is empty floor (no draws);
    - the cooldown (C 1131's ``!utarget`` short-circuit): a
      monster-target breath spends NO ``rn2(3)`` and sets NO
      cooldown -- the trailing presets are the tripwire margin the
      loop must NOT reach (the goblin is not dead, so the loop
      continues into the NO_ATK slots, which draw nothing).

    The beam's events are APPLIED inside breamm (decision 5), so the
    goblin is at 20 - 6 = 14 hp and mspec_used stays 0."""
    w = _world(
        monsters=[
            _mon("red naga", pos=(8, 4), hp=30, max_hp=30),
            _mon("goblin", pos=(11, 4), hp=20, max_hp=20),
        ]
    )
    naga = w.actors["red_naga_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)  # the m_lined_up_mon gate reads clear_path
    result, _events = _attack(w, naga, goblin, SeqRng(1, 0, 1, 3, 3, 1, 1, 1, 5, 5))
    assert result & mhitm.M_ATTK_HIT  # C 552-555: pretend we hit
    assert goblin.hp == 14  # 20 - 6
    assert naga.mspec_used == 0  # the !utarget short-circuit


# ------------------------------------------------------------
# Wave 66 -- the AT_SPIT arm (C: mhitm.c 538-564 + the monster-
# target spitmm half, mthrowu.py)
# ------------------------------------------------------------


def _naga(pos=(8, 4), **kw) -> Monster:
    """A black naga (its table row: Attack(AT_SPIT, AD_ACID, 0, 0)
    after the bite) built from the row's own stats (the test_mthrowu
    _spitter helper's shape, inlined -- no sibling-test import)."""
    from core.monst import MONS

    data = MONS[PM_NAMES.index("black naga")]
    assert data is not None
    kw.setdefault("hp", 16)
    kw.setdefault("max_hp", kw["hp"])
    kw.setdefault("ac", data.ac or 10)
    return make_monster(
        "naga",
        pos=pos,
        name="Naga",
        mdata=data,
        mnum=data.pmidx,
        **kw,
    )


def test_mattackm_spit_at_a_distant_monster_venom_stops_at_it():
    """C 538-564 + the monster-target spitmm (mthrowu.py, Wave 66):
    the black naga at (8, 4), the goblin THREE squares east (11, 4)
    -- lined up, not adjacent, so C 547-559 runs
    spitmm(magr, mattk, mdef).  The draws, in C's order:

    - slot 0's bite: the distmin > 1 gate (C 429-431) refuses --
      NO draw;
    - the spit gate ``rn2(BOLT_LIM - 3)`` (C 1050): preset 0 (the
      venom flies);
    - ohitmon's to-hit ``rnd(20)``: preset 5 -- tmp = 5 + find_mac
      (the goblin row's ac) + omon_adj, a hit;
    - dmgval's TWO dice (the wsdam rnd(6) + the ACID_VENOM extra
      rnd(6)): presets 3, 2 -> 5;
    - the venom breaks on landing (no mulch roll).

    The loop pretends the hit (C 552-555), the goblin loses 5 hp
    through the choke point, and the venom is gone."""
    w = _world(
        monsters=[
            _naga(pos=(8, 4)),
            _mon("goblin", pos=(11, 4), hp=20, max_hp=20),
        ]
    )
    naga = w.actors["naga_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)  # the m_lined_up_mon gate reads clear_path
    result, events = _attack(w, naga, goblin, SeqRng(0, 5, 3, 2))
    assert result & mhitm.M_ATTK_HIT  # C 552-555: pretend we hit
    assert goblin.hp == 20 - 5  # the _mon goblin's hp is 20
    msgs = _msgs(events)
    assert any("spits venom" in m for m in msgs)
    from core.objects import ObjType

    assert not any(
        int(it.otyp) == int(ObjType.ACID_VENOM) and it.pos is not None
        for it in w.items.values()
    )  # the venom broke on landing


def test_mattackm_spit_at_point_blank_range_is_refused():
    """C 547 + 560-563 (the AT_SPIT arm's point-blank gate): the
    naga ADJACENT to the goblin -- ``monnear`` refuses the ranged
    attack (attk = 0, NO draw; the empty SeqRng is the tripwire).
    Slot 0's bite settles the damage (dieroll 1 vs tmp 10: hit;
    d(2,6) = 3 + 3 = 6)."""
    w = _world(
        monsters=[
            _naga(pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    naga = w.actors["naga_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _attack(w, naga, goblin, SeqRng(1, 3, 3))
    # slot 0: the bite hits (1 vs 10), d(2,6) = 6; slot 1: the SPIT
    # arm refuses (adjacent -- C 560-563, attk = 0, no draw)
    assert result & mhitm.M_ATTK_HIT
    assert goblin.hp == 20 - 6
    assert not any("spits" in m for m in _msgs(events))


# ------------------------------------------------------------
# The stoning heads (Wave 67: C 1032-1057 / 224-244, monstone
# mon.c 3291-3378)
# ------------------------------------------------------------


class _StatRng:
    """An rng for the statue paths: the mkcorpstat STATUE fixup of
    mksobj() spends hundreds of reservoir draws (rndmonnum_adj's
    weighted sample -- ``rn2`` per eligible species) plus a possible
    gender draw BEFORE the caller overrides corpsenm -- C draws the
    same (mkobj.c 1200-1223).  The presets ride the head's own draws
    (``randint``); the reservoir tail answers ``rn2(n) = 0`` (every
    species "steals" the slot -- the last eligible one wins; C's
    stream is seed-driven, so the pattern is the port's stand-in --
    the SHAPE is what the pin reads: the statue's corpsenm is
    overridden by mkcorpstat either way)."""

    def __init__(self, *values):
        self._values = list(values)

    def randint(self, a, b):
        if self._values:
            return self._values.pop(0)
        return a

    def rn2(self, n):
        return 0


def test_mattackm_goblin_touching_a_cockatrice_is_stoned():
    """C 1032-1057 (Wave 67): the goblin attacks a COCKATRICE -- the
    stoning head reads the DEFENDER's row (touch_petrifies(pd), C
    1032) and stones the ATTACKER (C 1050: monstone(magr)): the "turns
    to stone!" line, the goblin dies to its own statue (C 1051-1055's
    AGR_DIED), the STATUE of the goblin at its square (corpsenm the
    goblin's own, spe the CORPSTAT_MALE of a non-female non-neuter
    row), and the cockatrice takes NO damage (the head preempts the
    dice).  Draws, in C's order: slot 0 (the AT_WEAP arm) -- the
    wield gate (no weapon: NEED_HTH -> mon_wield_item finds nothing,
    the empty pack spends no draw) + the dieroll rnd(20) (preset 1:
    tmp 15 > 1, the hit) + mdamagem's d(1,4) (preset 3); slot 1 --
    the dieroll rnd(21) (preset 1: the hit) + mdamagem's d(0,0) = 0
    (the cockatrice's AD_STON touch carries NO dice; C 1025) + the
    stoning head (C 1032, independent of the dice) + monstone's
    mkcorpstat STATUE fixup (the _StatRng pattern)."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(7, 4)),
            _mon("cockatrice", pos=(8, 4), hp=20, max_hp=20),
        ]
    )
    goblin = w.actors["goblin_0"]
    cock = w.actors["cockatrice_0"]
    _sight(w)
    result, events = _attack(w, goblin, cock, _StatRng(1, 3, 1, 0))
    # C 1051-1055: the stoning head returns M_ATTK_AGR_DIED -- the
    # aggressor (the goblin) is the one monstone turns to stone; the
    # defender takes no damage at all
    assert result == mhitm.M_ATTK_AGR_DIED
    assert cock.alive
    assert cock.hp == 20  # the stoning head preempts the damage
    assert not goblin.alive  # C 1050: monstone(magr) -- the GOBLIN stones
    msgs = _msgs(events)
    assert "the Goblin turns to stone!" in msgs
    statues = [
        it
        for it in w.items.values()
        if int(it.otyp) == int(ObjType.STATUE) and it.pos == (7, 4)
    ]
    assert len(statues) == 1
    assert statues[0].corpsenm == PM_NAMES.index("goblin")
    assert statues[0].spe & 0x04 == 0  # not historic (the row is no unique)


def test_mattackm_gloved_attacker_is_not_stoned():
    """C 1039-1043: the wielded weapon gives the same protection as
    gloves -- a goblin WEARING gloves attacking a cockatrice passes
    the attk_protection gate (protector W_ARMG for the AT_TUCH touch,
    wornitems has it), so the touch is the plain AD_STON damage path
    (d(0,0) = 0 -- the row carries no dice) and NO stoning: no statue,
    nobody dies.  The goblin's own bite (slot 0) lands first as plain
    damage (d(1,4), the preset 3)."""
    from core.objects import ObjClass, W_ARMG
    from core.types import ObjectType

    w = _world(
        monsters=[
            _mon("goblin", pos=(7, 4)),
            _mon("cockatrice", pos=(8, 4), hp=20, max_hp=20),
        ]
    )
    goblin = w.actors["goblin_0"]
    cock = w.actors["cockatrice_0"]
    gloves = Item(
        id="gloves",
        otype=ObjectType.WEAPON,
        name="gloves",
        otyp=int(ObjType.LEATHER_GLOVES),
        oclass=int(ObjClass.ARMOR),
        quan=1,
        carrier=goblin.id,
        owornmask=W_ARMG,
    )
    goblin.inventory.append(gloves)
    _sight(w)
    # draws: slot 0 (the goblin's AT_WEAP arm) -- the wield gate
    # (no weapon: mon_wield_item finds nothing in the pack, NO draw)
    # + the dieroll rnd(20) (preset 1: tmp 15 > 1, the hit) +
    # mdamagem's d(1,4) (preset 3); slot 1 -- the dieroll rnd(21)
    # (preset 1: the hit) + the touch's d(0,0) = 0 -- the stoning
    # head's gate PASSES (the gloves), so no statue is made.
    result, events = _attack(w, goblin, cock, SeqRng(1, 3, 1, 0))
    assert result & mhitm.M_ATTK_HIT
    assert goblin.alive
    assert goblin.hp == 8  # the goblin took NO damage (its own attacks)
    assert cock.alive
    assert cock.hp == 20 - 3 - 0  # the bite's dice (3) + the touch's 0
    assert not any(int(it.otyp) == int(ObjType.STATUE) for it in w.items.values())
    assert not any("turns to stone" in m for m in _msgs(events))


def test_mdisplacem_petrifying_defender_stones_the_displacer():
    """C 224-244 (Wave 67): the displacer beast shoves a goblin -- a
    petrifying DEFENDER (the cockatrice) turns the bare-handed
    displacer to stone instead of the swap: the "turns to stone!"
    line, monstone (the displacer dies), M_ATTK_AGR_DIED, no swap.
    Draws: the 1-in-7 gate (preset 3, passes) then monstone's
    mkcorpstat STATUE fixup (the _StatRng pattern)."""
    w = _world(
        monsters=[
            _mon("displacer beast", pos=(8, 4)),
            _mon("cockatrice", pos=(7, 4)),
        ]
    )
    displacer = w.actors["displacer_beast_0"]
    cock = w.actors["cockatrice_0"]
    _sight(w)
    result, _events = _displace(w, displacer, cock, _StatRng(3))
    assert result & mhitm.M_ATTK_AGR_DIED
    assert not displacer.alive
    assert displacer.pos == (8, 4)  # no swap
    assert cock.pos == (7, 4)


def test_mdisplacem_petrifying_attacker_against_plain_defender_is_not_stoned():
    """C 224 (the Wave-67 masked-gate unmasking pin): the stoning head
    reads the DEFENDER's row (touch_petrifies(pd)) -- a cockatrice
    DISPLACING a goblin (not a petrifier) does NOT stone itself: the
    plain swap runs (the 1-in-7 gate, preset 3, passes; no stoning
    draws).  The two mdisplacem fixtures above share the SAME gate
    (the displacer beast's own row is a petrifier -- the Wave-64
    masked-gate lesson), so the glove-gate mutation needs a defender
    the petrifying-attacker test refuses."""
    w = _world(
        monsters=[
            _mon("cockatrice", pos=(8, 4)),
            _mon("goblin", pos=(7, 4)),
        ]
    )
    cock = w.actors["cockatrice_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _displace(w, cock, goblin, SeqRng(3))
    assert result & mhitm.M_ATTK_HIT
    assert cock.pos == (7, 4)  # the swap ran
    assert goblin.pos == (8, 4)
    assert cock.alive
    assert not any("turns to stone" in m for m in _msgs(events))


def test_mdisplacem_gloved_displacer_is_not_stoned():
    """C 225-226: the glove gate -- a displacer WEARING gloves passes
    the petrifying defender's touch: the plain swap runs (the
    1-in-7 gate, preset 3, passes; no stoning draws)."""
    from core.objects import ObjClass, ObjType, W_ARMG
    from core.types import ObjectType

    w = _world(
        monsters=[
            _mon("displacer beast", pos=(8, 4)),
            _mon("cockatrice", pos=(7, 4)),
        ]
    )
    displacer = w.actors["displacer_beast_0"]
    cock = w.actors["cockatrice_0"]
    gloves = Item(
        id="gloves",
        otype=ObjectType.WEAPON,
        name="gloves",
        otyp=int(ObjType.LEATHER_GLOVES),
        oclass=int(ObjClass.ARMOR),
        quan=1,
        carrier=displacer.id,
        owornmask=W_ARMG,
    )
    displacer.inventory.append(gloves)
    _sight(w)
    result, events = _displace(w, displacer, cock, SeqRng(3))
    assert result & mhitm.M_ATTK_HIT
    assert displacer.pos == (7, 4)  # the swap ran
    assert cock.pos == (8, 4)
    assert displacer.alive


# ------------------------------------------------------------
# PLAN-MHITM-PURE.md phase 0: the loop contract pins (the
# death-reactive loop stops where C's DEF_DIED / AGR_DIED early exits
# say) and the event-kind streams.
# ------------------------------------------------------------


def test_mattackm_loop_stops_at_a_defender_death():
    """C 577-578: the NATTK loop must STOP after the slot that killed
    the defender -- the next slot's die is never drawn.  The cockatrice
    has two attack slots (AT_BITE then AT_TUCH); against a 1-hp goblin
    slot 0 lands the kill, so the SeqRng holds EXACTLY slot 0's draws
    (the dieroll rnd(20) = 1 and d(1,3) = 2) -- an exhausted SeqRng
    raises IndexError, so a loop that kept going fails here.

    The DEF_DIED early exit (C 577-578) and the C 379-381 "the target
    is no longer there" skip are BOTH live and redundant here (each
    alone covers the other -- the documented masked-gate shape: a
    single mutation of either leaves this pin green)."""
    w = _world(
        monsters=[
            _mon("cockatrice", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=1, max_hp=1),
        ]
    )
    att = w.actors["cockatrice_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    # + the grow_up tail's two draws (Wave 247)
    result, events = _attack(w, att, vic, SeqRng(1, 2, 1, 0))
    assert result & mhitm.M_ATTK_DEF_DIED
    assert not vic.alive
    # one bite line (the AT_BITE slot) -- a second slot's line would
    # mean the loop went on after the kill
    assert sum(1 for m in _msgs(events) if "bites" in m) == 1


def test_zero_dice_touch_still_emits_its_hit_line():
    """C 1025 + mhitm_ad_ston (uhitm.c 4202-4262): the cockatrice's
    AT_TUCH (AD_STON, d(0,0)) lands with ZERO damage -- but the touch
    PETRIFIES: the goblin turns to stone and dies (the Wave-237
    mhitm-ad arm).  The bite's hit line is still emitted first."""
    w = _world(
        monsters=[
            _mon("cockatrice", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    att = w.actors["cockatrice_0"]
    vic = w.actors["goblin_0"]
    _sight(w)
    # slot 0: AT_BITE -- dieroll rnd(20) = 1 (hit), d(1,3) = 1
    # slot 1: AT_TUCH -- dieroll rnd(21) = 1 (hit), d(0,0) = 0 -> stone
    # (the mkcorpstat STATUE fixup rides the _StatRng reservoir tail)
    result, events = _attack(w, att, vic, _StatRng(1, 1, 1))
    # C 3972-3974: the stoning arm resolves the attack -- the hitflags
    # it sets ride the result (the port sets M_ATTK_DEF_DIED)
    assert result & mhitm.M_ATTK_DEF_DIED
    msgs = _msgs(events)
    assert "the Cockatrice bites it." in msgs
    assert "the Cockatrice touches it." in msgs
    assert "the Goblin turns to stone!" in msgs
    assert not vic.alive  # the stone conversion kills


def test_event_stream_non_lethal_hit_carries_the_damage_event():
    """PLAN-MHITM-PURE.md §4.4's ONE sanctioned stream change: the
    driver collects the applied DamageEvent of a non-lethal hit (the
    old in-place mdamagem dropped it).  The hit line still leads and no
    death event is produced."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=20, max_hp=20),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _attack(w, orc, goblin, SeqRng(1, 8))
    assert result & mhitm.M_ATTK_HIT
    dmg = [e for e in events if isinstance(e, DamageEvent)]
    assert len(dmg) == 1
    assert dmg[0].target == "goblin_0"
    assert dmg[0].amount == 8
    assert not any(isinstance(e, DeathEvent) for e in events)


def test_event_stream_lethal_hit_carries_damage_death_and_the_line():
    """A lethal hit: the applied DamageEvent, the DeathEvent and the
    "☠️ <name> dies!" tail all ride the returned stream (the driver
    collects apply_damage's result)."""
    w = _world(
        monsters=[
            _mon("orc", pos=(8, 4)),
            _mon("goblin", pos=(7, 4), hp=1, max_hp=1),
        ]
    )
    orc = w.actors["orc_0"]
    goblin = w.actors["goblin_0"]
    # + the grow_up tail's two draws (Wave 247)
    result, events = _attack(w, orc, goblin, SeqRng(1, 1, 1, 0))
    assert result & mhitm.M_ATTK_DEF_DIED
    kinds = [type(e) for e in events]
    assert DamageEvent in kinds and DeathEvent in kinds
    assert any(m.startswith("☠️") for m in _msgs(events))


def test_event_stream_stoning_emits_the_line_and_no_death_line():
    """The stoning head still yields NO death line: ``apply_monstone``
    returns [] (the forced kill's apply_damage events stay dropped,
    the old direct monstone call's stream)."""
    w = _world(
        monsters=[
            _mon("goblin", pos=(8, 4)),
            _mon("cockatrice", pos=(7, 4)),
        ]
    )
    goblin = w.actors["goblin_0"]
    cock = w.actors["cockatrice_0"]
    _sight(w)
    result, events = _attack(w, goblin, cock, _StatRng(1, 3, 1, 0))
    assert result & mhitm.M_ATTK_AGR_DIED
    assert not goblin.alive
    assert any(m.endswith("turns to stone!") for m in _msgs(events))
    assert not any(m.startswith("☠️") for m in _msgs(events))
    assert not any(isinstance(e, DeathEvent) for e in events)


def test_event_stream_displacement_has_no_damage_events():
    """mdisplacem yields the DisplaceEvent + the line only -- no
    DamageEvent, no DeathEvent."""
    w = _world(
        monsters=[_mon("displacer beast", pos=(8, 4)), _mon("goblin", pos=(7, 4))]
    )
    displacer = w.actors["displacer_beast_0"]
    goblin = w.actors["goblin_0"]
    _sight(w)
    result, events = _displace(w, displacer, goblin, SeqRng(3))
    assert result == mhitm.M_ATTK_HIT
    assert not any(isinstance(e, (DamageEvent, DeathEvent)) for e in events)
    assert "the Displacer beast moves it out of its way!" in _msgs(events)
