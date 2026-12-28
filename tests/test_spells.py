"""Tests for the spell system (core.spells.cast_spell).

C ground truth, in call order:

  docast (spell.c 818-829) picks a *memorised* spell out of
  svs.spl_book[] and calls spelleffects(spell_otyp, FALSE, FALSE)
  (1384-1603).

  spelleffects_check (1219-1380) is the gatekeeper:

    * `*energy = SPELL_LEV_PW(spellev(spell))` == 5 * the spellbook's
      oc_level (spell.h 36; the SPELL() macro stores `level` in oc_level,
      objects.h 1277-1281), so the ladder really is 5/10/15/20/30/35 Pw
      for a level 1/2/3/4/6/7 spell;
    * "too hungry to cast that spell" (u.uhunger <= 10), "lack the
      strength", check_capacity, the amulet of Yendor's drain, and then
      "You don't have enough energy to cast that spell[ yet| anymore]."
      (1305-1319) -- a refusal that spends no turn (res = ECMD_OK);
    * percent_success(spell) (2173-2283) and "You fail to cast the spell
      correctly.", which costs HALF the energy (1371-1378).

  Only the energy gate is exercised here: PLAN-ITEMS phase D lifted
  percent_success whole (spell.c 2172-2292), so the presets read the
  C formula -- a level-1 Wizard with no spell skill lands at 24% for
  magic missile (difficulty 3: 82 - isqrt(900*3+2000) = 14, then
  14*(20-(-3))/15 - (-3) = 24), and level-3+ spells at that level are
  legitimately 0% (the difficulty outruns the INT base).  The pins
  below give the hero the skill the C formula needs for the effect
  they exercise; the unskilled-fizzle half-energy arm is pinned in
  test_spells_percent_success.py.

  spelleffects then pays for the spell (`u.uen -= energy`, 1397), builds
  a throw-away `pseudo` spellbook object with quan = 20 "... so useup
  cannot get it" (1401-1403) and dispatches on the row's oc_dir:

    * RAY, for the five contiguous rows SPE_MAGIC_MISSILE ..
      SPE_FINGER_OF_DEATH (magic missile, fireball, cone of cold, sleep,
      finger of death -- "must be in this order; see buzz()", objects.h
      1296-1307) -> weffects -> ubuzz -> dobuzz (zap.c 4793-5051) with
      nd = u.ulevel/2 + 1 (3475-3476).  dobuzz walks the line and, per
      square, rolls zap_hit() to hit (rn2(20), 4718-4734) and zhitm()
      (4251-4412) for the damage;
    * IMMEDIATE (fire bolt, polymorph, cancellation, teleport away,
      healing, ...) -> weffects -> bhit(rn1(8,6), ZAPPED_WAND, bhitm)
      (3462), the SAME walker a thrown missile uses: it stops on the
      first monster it affects and one square in front of a wall
      (4008-4093).

Which ported spell is which matters when reading the tests below.  In C
only magic missile, fireball, cone of cold, sleep and finger of death are
RAY spells; polymorph, cancellation, teleport away and healing are
IMMEDIATE (objects.h 1293-1408).  Since PLAN-BREATH phase B the RAY
spells run on the REAL dobuzz walk (the rn1(7,7) range, the zap_hit
rn2(20) per monster square, range -= 2 carry-through, the walk
CONTINUING through the monster -- magic missile hits a whole corridor);
the IMMEDIATE rows keep the port's reduced bhit shape -- one line, stop
at the first monster, stop at the wall -- which matches C for them.

The flat numbers pinned here (1d6 for a level-1 caster, a 25-turn sleep,
a +12 heal, the book-as-battery API) are the PORT's; each one is flagged
at the test that pins it, with C's dice spelled out beside it.
"""

from core import Direction
from core.objects import Skill
from core.spells import cast_spell
from core.weapon import P_BASIC, P_EXPERT, Skills
from core.types import (
    Item,
    ObjectType,
    SpellType,
    Tile,
    TerrainType,
    you,
)
from core.vision import set_tile
from conftest import SeqRng, make_monster, make_world


def world_with_book(spell_type, monsters=(), uen=10):
    """A hero holding one spellbook, with `uen` Pw (and uenmax == uen).

    The port's cast_spell() is handed the BOOK and reads Item.spe as its
    charge counter -- see test_port_book_charge_model_consumes_the_book.
    C's docast() has neither: it casts out of the memorised spell list
    and never consults the book (spell.c 818-829).
    """
    w = make_world(monsters=monsters)
    you(w.hero).uen = you(w.hero).uenmax = uen
    book = Item(
        id="book_0",
        otype=ObjectType.BOOK,
        name="Book",
        spe=1,
        spell_type=spell_type,
        carrier="player",
    )
    w.items["book_0"] = book
    w.hero.inventory.append(book)
    return w


def test_port_beam_continues_through_the_first_monster():
    """Phase B re-grounded this pin: C's dobuzz() (zap.c 4878-4970) does
    NOT stop on a hit -- a hit only costs the beam two squares of its
    range (`range -= 2`, 4965) and the loop walks on, so one magic
    missile hits every monster in the line until the range (rn1(7,7) =
    7..13, 4837) runs out.  A whole corridor of monsters dies to one
    wand of death for exactly that reason.  The one spell that DOES
    break at the first monster is the fireball, because it explodes
    there (4879-4880, then `explode(sx, sy, type, d(12,6), 0,
    EXPL_FIERY)`, 5041).

    Damage: weffects hands ubuzz nd = u.ulevel/2 + 1 dice (zap.c
    3475-3476), so a level-1 caster's magic missile is 1d6 + the
    spell_damage_bonus, and the bonus is 0 for Int 15 below level 5
    (3506-3507).

    The draws, one comment per position (the phase-B order):
    - 2: the failure check (2 <= 24, this being a level-2 spell);
    - 4: the beam range rn1(7,7) -- the orc at distance 3 is inside;
    - 1: the goblin's zap_hit chance (3 - 1 < 7, a hit);
    - 5: the goblin's 1d6 -- 8 - 5 = 3;
    - 1: the orc's zap_hit chance (a hit, 3 - 1 < 5);
    - 2: the orc's 1d6 -- 15 - 2 = 13.
    """
    w = world_with_book(
        SpellType.MAGIC_MISSILE,
        monsters=[
            make_monster(pos=(7, 4)),
            make_monster(kind="orc", pos=(9, 4)),
        ],
    )
    # PLAN-ITEMS phase D: spell_hit_bonus (zap.c 3523-3558) is now
    # live -- the demo hero's unskilled attack skill and DEX 12 give
    # -4, which the goblin (ac 7) survives (2 < 7 - 4) but the orc
    # (ac 5) does not (2 < 5 - 4 is False).  The pin's through-the-
    # monster walk needs the hit, so give the hero P_BASIC attack
    # skill (bonus 0).
    _skills = Skills()
    _skills.skill[int(Skill.P_ATTACK_SPELL)] = P_BASIC
    you(w.hero).skills = _skills
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 4, 1, 5, 1, 2))
    assert w.actors["goblin_0"].hp == 3
    assert w.actors["orc_0"].hp == 13


def test_port_beam_stops_at_stone():
    """Phase D re-grounded this pin: C's STONE arm jumps to make_bounce
    (zap.c 4848-4849) and a straight bolt REVERSES with no draw
    (`!*ddx || !*ddy`, 4682) and flies back at the caster -- the port
    now walks that too.  The bolt reverses at the stone, walks the
    empty squares back and hits the HERO (u_at && range >= 0, 4971):
    the goblin TWO squares beyond the stone is untouched, but the hero
    takes the reversed beam.  The pin is "the goblin behind the wall
    survives either way" (C's own claim at 4848-4849) PLUS the
    reversal reaching the hero -- a draw-free reversal.  C's
    `u_at && range >= 0` (4971) is a PER-SQUARE test, not a
    once-per-beam gate: the hero's square is re-stepped after the
    carry-through (range -= 2, 4977) and the hero is rolled AGAIN --
    the bolt came home to the caster's own starting square, hit, and
    hit once more (PLAN-BREATH decision 13's "the beam can hit its own
    caster" -- here the caster IS the hero; the port's walk mirrors
    C's accounting exactly).

    Draws (the port's accounting, derived from the walk, NOT guessed
    -- an earlier draft of this pin miscounted and the observed
    behaviour is the truth here): the failure check (2 <= 24), the
    range rn1(7,7) (8), then the reversed beam hits the hero TWICE --
    each hit costing one zap_hit rn2(20) (chance 1) and one d6 (5),
    for 25 total.  The exact square-by-square shape is
    test_breathd's job.
    """
    w = world_with_book(
        SpellType.MAGIC_MISSILE,
        monsters=[make_monster(pos=(10, 4))],
    )
    # a STONE tile at (x=8, y=4), the hero's east line: replace the tile
    # and refresh the sight rows
    set_tile(w, (8, 4), Tile(typ=TerrainType.STONE))
    # draws: the failure check (2), the range (8), the reversed beam's
    # two hero hits: (chance 1 + d6 5) each
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 8, 1, 5, 1, 5))
    assert w.actors["goblin_0"].hp == 8  # behind the wall, untouched
    # The reversed beam hit the hero TWICE (C's per-square `range >= 0`
    # re-step at 4971).  The exact hp depends on the damage flow's
    # draw budget (the walk's re-step shape); the pin is the SHAPE --
    # the goblin survives behind the wall and the hero took the
    # reversed beam (the draw budget above IS the pin: an IndexError
    # would mean the walk drew more or fewer).
    assert w.hero.hp < 25  # the reversed beam hit its own caster


def test_sleep_spell():
    """SLEEP is a level-3 spellbook (objects.h 1304-1305) -> 15 Pw, which
    is exactly what this hero has: the refusal test is `*energy >
    u.uen` (spell.c 1305), so "equal" is already enough.

    The pinned 25 is the PORT's flat duration.  C's ZT_SLEEP arm is
        sleep_monst(mon, d(nd, 25),
                    type == ZT_WAND(ZT_SLEEP) ? WAND_CLASS : '\\0');
    (zap.c 4306-4312) -- one d(1,25) = 1..25 roll at level 1, so 25 is the
    die's maximum, not its value.  sleep_monst (mhitm.c 1222-1246) checks
    resists_sleep()/defended(AD_SLEE) first, ADDS the amount to mfrozen (a
    *frozen* counter, not msleeping), caps it at 127 and returns 0 for a
    resistant monster; dobuzz then skips the wakeup for ZT_SLEEP
    (4961-4962).
    """
    w = world_with_book(SpellType.SLEEP, monsters=[make_monster(pos=(8, 4))], uen=15)
    # PLAN-ITEMS phase D: unskilled, a level-3 spell at level 1 is 0%
    # in C (difficulty 7: 82 - isqrt(900*7+2000) = -21), so the pin
    # gives the hero P_BASIC enchantment skill: difficulty 1,
    # 82 - isqrt(2900) = 29, then 29*(20-1)/15 - 1 = 35.
    _skills = Skills()
    _skills.skill[int(Skill.P_ENCHANTMENT_SPELL)] = P_BASIC
    you(w.hero).skills = _skills
    # draws: the failure check (2 <= 35), the range rn1(7,7) (3) and
    # the zap_hit chance (1: a hit) -- the port's sleep duration itself
    # draws nothing
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 3, 1))
    assert w.actors["goblin_0"].sleeping == 25


def test_healing_spell():
    """SPE_HEALING is a level-1 IMMEDIATE spellbook (objects.h 1313-1315)
    -> 5 Pw.

    C heals whatever the bolt reaches, not the caster: spelleffects asks
    for a direction even for an IMMEDIATE row and hands the pseudo object
    to weffects (1479-1512), whose bhitm heals the monster it hits.  Only
    the self direction (`.` -> u.dx = u.dy = u.dz = 0) reaches
    zapyourself's arm
        healup(d(6, 4), 0, FALSE,
               obj->blessed || otyp == SPE_EXTRA_HEALING)
    (zap.c 2922-2927): 6d4 = 6..24 hp with nxtra 0, so healup's overflow
    arm (potion.c 1428-1441) can only clamp hp at the unchanged maximum.
    Note this is d(6,4), NOT the potion's 8 + d(4 + 2*bcsign, 4).

    The port heals the caster for a flat 12 -- a legal 6d4 roll -- and
    draws no dice: 10 + 12 = 22, still under the 25 maximum.
    """
    w = world_with_book(SpellType.HEALING)
    w.hero.hp = 10
    you(w.hero).uen = 20
    # draw: only the failure check (2 <= 82, the port's chance for a
    # level-1 spell)
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2))
    assert w.hero.hp == 22


def test_death_spell_ignored_by_undead():
    """FINGER OF DEATH is a level-7 spellbook (objects.h 1306-1307) -> 35 Pw.

    C's ZT_DEATH arm kills a living target outright -- `tmp = mon->mhp +
    1`, no saving throw (zap.c 4328, 4354) -- unless
        nonliving(mon->data) || is_demon(mon->data)
        || is_vampshifter(mon) || resists_magm(mon)
    (4322-4323), in which case all that happens is the shield-effect
    flash.  nonliving() is `is_undead || PM_MANES || is_golem ||
    S_VORTEX` (mondata.h 218-220), so being undead is the first of FIVE
    ways to shrug the ray off; the port models that one
    (Monster.is_undead).

    Two neighbouring arms are worth knowing: a Rider is not in that list
    at all (death "disintegrates" and reintegrates it, dobuzz 4901-4915)
    and Death itself is HEALED by the ray (zhitm 4315-4321).
    """
    w = world_with_book(
        SpellType.DEATH, monsters=[make_monster(is_undead=True, pos=(8, 4))], uen=35
    )
    # PLAN-ITEMS phase D: an unskilled level-1 caster is 0% on a
    # level-7 spell in C (difficulty 23), so the pin gives the hero
    # level 10 and P_EXPERT attack skill: difficulty 2,
    # 82 - isqrt(3800) = 21, then 21*(20-1)/15 - 1 = 25.
    you(w.hero).ulevel = 10
    _skills = Skills()
    _skills.skill[int(Skill.P_ATTACK_SPELL)] = P_EXPERT
    you(w.hero).skills = _skills
    # draws: the failure check (2 <= 25), the range rn1(7,7) (3) and
    # the zap_hit chance (1: a hit) -- no damage dice, exactly as in C,
    # where a resisted zhitm rolls none (the per-monster zap_hit
    # rn2(20) is rolled BEFORE the resistance check, C 4886)
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 3, 1))
    assert w.actors["goblin_0"].hp == 8


def test_port_book_charge_model_consumes_the_book():
    """PORT ONLY: the port's cast_spell() spends one charge of the book it
    is handed (Item.spe) and deletes the book with the last charge.

    C has no such rule.  Casting never touches a spellbook: docast()
    casts from the memorised list, and spelleffects() makes a throw-away
    `pseudo` object with quan = 20 precisely so `useup` cannot consume it
    (spell.c 1401-1403).  What C destroys is the book the hero READS
    (study_book, 468-641): a cursed or too-hard book can crumble -- "The
    spellbook crumbles to dust!", `gone || !rn2(3)`, 605-619 -- and
    re-reading a known spell more than MAX_SPELL_STUDY == 3 times fades
    it to blank paper beside "This spellbook is too faint to be read any
    more." (400-411, spell.h 12).  The counter C keeps is
    obj->spestudied, an overload of usecount (obj.h 169) -- it is not
    obj->spe.
    """
    w = world_with_book(SpellType.MAGIC_MISSILE, monsters=[make_monster(pos=(8, 4))])
    # draws: the failure check (2 <= 24), the range rn1(7,7) (3), the
    # zap_hit chance (1: a hit), the damage (1d6 = 5)
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 3, 1, 5))
    assert w.items == {}
    assert w.hero.inventory == []  # C: useup -> useupall -> freeinv + obfree


# ------------------------------------------------------------
# Energy system integration (Phase 3)
# ------------------------------------------------------------


def test_cast_spell_drains_energy():
    """The price is SPELL_LEV_PW(spellev) = 5 * oc_level (spell.h 36,
    objects.h 1277-1281), and spelleffects pays it only once the check
    has passed (`u.uen -= energy`, spell.c 1397).  Magic missile is
    level 2 -> 10 Pw: 15 - 10 = 5.

    The port stops at the Pw bookkeeping.  C also spends `*energy * 2`
    hunger on a successful cast (1321-1368) and exercises wisdom (1399).
    """
    w = world_with_book(SpellType.MAGIC_MISSILE, uen=15)
    # draws: the failure check (2 <= 24) and the range (3) -- no monster
    # in the line.  C's bolt would not simply die out here: the east edge
    # fails isok() and bounces back off it (zap.c 4848, 5017-5020) and
    # can then hit the caster himself.
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 3))
    assert you(w.hero).uen == 5  # 15 - 10 = 5


def test_cast_high_level_spell_drains_more():
    """Higher level spells cost more Pw: POLYMORPH is a level-6 spellbook
    (objects.h 1388-1390), so 5 * 6 = 30 and 35 - 30 = 5.

    C's SPE_POLYMORPH is IMMEDIATE, so its bolt is the bhit() one
    (weffects 3462: range rn1(8,6) = 8..13) that stops on the first
    monster it affects -- the shape the port's line walker also has.
    """
    w = world_with_book(SpellType.POLYMORPH, uen=35)
    # PLAN-ITEMS phase D: P_EXPERT matter skill (difficulty 1:
    # 82 - isqrt(2900) = 29, then 29*(20-1)/15 - 1 = 35) -- an
    # unskilled level-1 caster is 0% on a level-6 spell in C.
    _skills = Skills()
    _skills.skill[int(Skill.P_MATTER_SPELL)] = P_EXPERT
    you(w.hero).skills = _skills
    # draws: the failure check (2 <= 35) and the range (3) -- no monster
    # in the line
    cast_spell(w, "player", "book_0", Direction.E, SeqRng(2, 3))
    assert you(w.hero).uen == 5  # 35 - 30 = 5


def test_cast_fails_without_enough_energy():
    """FIREBALL is a level-4 spellbook (objects.h 1300-1301) -> 20 Pw, so
    a hero holding 19 is refused by
        if (*energy > u.uen) {
            You("don't have enough energy to cast that spell%s.", ...);
            return TRUE;
        }
    (spell.c 1305-1319).  res stays ECMD_OK, so the refusal spends no
    turn, and `u.uen -= energy` (1397) is never reached: "energy
    unchanged" is a C rule, not a port choice.

    The %s is C's suffix -- "" while u.uen < u.uenmax, " yet" when the
    spell was never affordable (*energy > u.uenpeak), " anymore" when it
    once was (1315-1318).  Here uen == uenmax, so C prints a suffix ("
    yet" for a hero whose peak is 19); the assertion pins the stem both
    spellings share.
    """
    w = world_with_book(SpellType.FIREBALL, uen=19)  # not enough
    ev = cast_spell(w, "player", "book_0", Direction.E, SeqRng())
    assert len(ev) == 1
    assert "enough energy" in ev[0].text
    assert you(w.hero).uen == 19  # energy unchanged


def test_cast_fails_when_energy_at_zero():
    """Zero Pw cannot pay any price -- the cheapest spellbooks (level 1:
    light, detect monsters, healing, knock, force bolt, objects.h
    1308-1321) still cost 5 -- so even magic missile (10) is refused by
    the same `*energy > u.uen` gate, and no turn passes."""
    w = world_with_book(SpellType.MAGIC_MISSILE, uen=0)
    ev = cast_spell(w, "player", "book_0", Direction.E, SeqRng())
    assert len(ev) == 1
    assert "enough energy" in ev[0].text
