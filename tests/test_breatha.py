"""PLAN-BREATH phase A -- the dobuzz type encoding and the three name
tables (no engine change; the demo behaviour does not move).

| port symbol          | C ground truth                          |
|----------------------|-----------------------------------------|
| `ZT_*` constants     | zap.c 45-52 (AD_* minus 1)              |
| `ZT_WAND/SPELL/BREATH` | zap.c 55-57                          |
| `bz_ofs_ad` etc.     | hack.h 1491-1507 (the BZ_* macros)      |
| `zaptype`            | zap.c 88-96                             |
| `FLASH_TYPES`        | zap.c 71-85 (30 entries)                |
| `BREATH_NAMES`       | mthrowu.c 24-28 (10 entries)            |
| `HALLU_BLASTS`       | mthrowu.c 31-48 (96 entries)            |
| `rnd_hallublast`     | mthrowu.c 51-55 (ROLL_FROM = rn2(96))   |
| `flash_str`          | zap.c 6442-6459                         |
| `breath_name`        | mthrowu.c 1082-1089 (breathwep_name)    |
"""

# The lone E203 (black's `FLASH_TYPES[20 + i][len("blast of ") :]
# slice) is the known black-vs-flake8 noise class -- HANDOFF §4.

from conftest import SeqRng, make_monster
from core.monst import (
    AD_ACID,
    AD_COLD,
    AD_DISN,
    AD_DRST,
    AD_ELEC,
    AD_FIRE,
    AD_MAGM,
    AD_SLEE,
)
from core.types import ZapEffect
from core.zap import (
    BREATH_NAMES,
    FLASH_TYPES,
    HALLU_BLASTS,
    ZT_ACID,
    ZT_BREATH,
    ZT_COLD,
    ZT_DEATH,
    ZT_FIRE,
    ZT_LIGHTNING,
    ZT_MAGIC_MISSILE,
    ZT_SLEEP,
    ZT_SPELL,
    ZT_WAND,
    bz_m_breath,
    bz_m_spell,
    bz_m_wand,
    bz_ofs_ad,
    bz_u_breath,
    bz_u_spell,
    bz_u_wand,
    bz_valid_adtyp,
    breath_name,
    flash_str,
    rnd_hallublast,
    zaptype,
)


def test_flash_types_table_is_c():
    """The 30-entry table verbatim against zap.c 71-85: the wand block
    0-9, the spell block 10-19 and the breath block 20-29, empty strings
    included (C leaves offsets 8/9 and the block tails unassigned)."""
    assert len(FLASH_TYPES) == 30
    expected = [
        # wands (0-9)
        "magic missile",
        "bolt of fire",
        "bolt of cold",
        "sleep ray",
        "death ray",
        "bolt of lightning",
        "",
        "",
        "",
        "",
        # spells (10-19)
        "magic missile",
        "fireball",
        "cone of cold",
        "sleep ray",
        "finger of death",
        "bolt of lightning",
        "",
        "",
        "",
        "",
        # breath (20-29)
        "blast of missiles",
        "blast of fire",
        "blast of frost",
        "blast of sleep gas",
        "blast of disintegration",
        "blast of lightning",
        "blast of poison gas",
        "blast of acid",
        "",
        "",
    ]
    assert list(FLASH_TYPES) == expected


def test_flash_str_reads_the_table_for_every_family():
    """flash_str(zaptype(typ)) for the three families -- the encoding
    IS the index (C: zap.c 6449-6456)."""
    hero = make_monster()  # not hallucinating; the empty rng is the tripwire
    assert flash_str(ZT_WAND(ZT_FIRE), hero, SeqRng()) == "bolt of fire"
    assert flash_str(ZT_SPELL(ZT_COLD), hero, SeqRng()) == "cone of cold"
    assert flash_str(ZT_BREATH(ZT_MAGIC_MISSILE), hero, SeqRng()) == (
        "blast of missiles"
    )
    # the monster sign folds away (zap.c 88-96)
    assert flash_str(bz_m_breath(ZT_DEATH), hero, SeqRng()) == (
        "blast of disintegration"
    )
    # a monster wand zap -39..-30 shifts +30 BEFORE abs()
    assert flash_str(bz_m_wand(ZT_LIGHTNING), hero, SeqRng()) == ("bolt of lightning")


def test_breath_names_for_the_eight_ad_types():
    """The plan's exit test: AD_MAGM -> "fragments", AD_DISN -> "a
    disintegration blast", and the whole eight-type run through
    BZ_OFS_AD (mthrowu.c 24-28)."""
    hero = make_monster()
    rng = SeqRng()  # the sober path draws NOTHING
    assert breath_name(AD_MAGM, hero, rng) == "fragments"
    assert breath_name(AD_FIRE, hero, rng) == "fire"
    assert breath_name(AD_COLD, hero, rng) == "frost"
    assert breath_name(AD_SLEE, hero, rng) == "sleep gas"
    assert breath_name(AD_DISN, hero, rng) == "a disintegration blast"
    assert breath_name(AD_ELEC, hero, rng) == "lightning"
    assert breath_name(AD_DRST, hero, rng) == "poison gas"
    assert breath_name(AD_ACID, hero, rng) == "acid"


def test_breath_table_matches_the_flash_breath_block():
    """C's header comment on breathwep[]: "Keep consistent with breath
    weapons in zap.c" -- every breath name is the flash block's "blast
    of ..." tail (the C tables agree on the substance: fire/frost/sleep
    gas/lightning/poison gas/acid and the disintegration pair; the
    fragment pair is C's own wording difference, "fragments" vs
    "missiles" -- both tables verbatim, not a porting slip)."""
    for i in (1, 2, 3, 5, 6, 7):
        assert BREATH_NAMES[i].lstrip("a ") == FLASH_TYPES[20 + i][
            len("blast of ") :
        ].lstrip("a ")
    assert BREATH_NAMES[0] == "fragments"  # C's own word, not "missiles"
    assert BREATH_NAMES[4] == "a disintegration blast"  # the article rides along


def test_hallucination_names_come_from_the_96_and_are_pinned():
    """A hallucinating HERO renames every beam (C: flash_str's
    `Hallucination && !nohallu` arm) and every breath
    (breathwep_name), drawing ONE rn2(96) -- a SeqRng-pinned
    `randint(0, 95)`, not a choice() (PLAN-BREATH.md §6)."""
    hero = make_monster()
    hero.hallucinating = 5
    # preset 47 -> HALLU_BLASTS[47] == "metapatterns"
    assert flash_str(ZT_BREATH(ZT_FIRE), hero, SeqRng(47)) == ("blast of metapatterns")
    assert breath_name(AD_MAGM, hero, SeqRng(0)) == "asteroids"
    assert breath_name(AD_ACID, hero, SeqRng(95)) == "zorkmids"
    # nohallu suppresses it (C's death-reasons flag, zap.c 6445)
    assert flash_str(ZT_BREATH(ZT_FIRE), hero, SeqRng(), nohallu=True) == (
        "blast of fire"
    )
    # rnd_hallublast is ONE rn2(96) draw (C: ROLL_FROM)
    assert rnd_hallublast(SeqRng(47)) == HALLU_BLASTS[47]
    assert len(HALLU_BLASTS) == 96


def test_zaptype_round_trips_every_family():
    """The plan's exit test: bz_m_breath(5) -> -25 -> zaptype -> 25,
    and every encode/zaptype pair -- including the -39..-30 wand shift
    (zap.c 88-96) that makes -30 -> 0, not 30."""
    # zaptype returns the ABSOLUTE INDEX (the flash-table slot), so the
    # damage type is recovered as zaptype(typ) % 10 (PLAN-BREATH §1.2)
    assert zaptype(bz_u_wand(ZT_FIRE)) == ZT_FIRE
    assert zaptype(bz_u_spell(ZT_COLD)) % 10 == ZT_COLD
    assert zaptype(bz_u_spell(ZT_COLD)) == 12
    assert zaptype(bz_u_breath(ZT_ACID)) % 10 == ZT_ACID
    # monster families through the sign fold
    assert zaptype(bz_m_breath(5)) == 25
    assert zaptype(bz_m_spell(ZT_SLEEP)) == 13
    assert zaptype(bz_m_wand(ZT_MAGIC_MISSILE)) == 0  # -30 -> 0, not 30
    assert zaptype(bz_m_wand(ZT_ACID)) == ZT_ACID
    # bz_ofs_ad folds any adtyp back into 0..9 (C's abs+modulo)
    for adtyp in range(1, 11):  # AD_MAGM..AD_SPC2
        assert 0 <= bz_ofs_ad(adtyp) <= 9


def test_bz_valid_adtyp_and_family_bounds():
    """C: BZ_VALID_ADTYP is AD_MAGM <= adtyp <= AD_SPC2 (hack.h 1491),
    and each BZ_* macro keeps its family inside its decade."""
    assert bz_valid_adtyp(AD_MAGM)
    assert bz_valid_adtyp(AD_ACID)
    assert not bz_valid_adtyp(0)  # AD_PHYS
    assert not bz_valid_adtyp(11)  # AD_BLND
    # the family decades (hack.h 1496-1507)
    for x in range(10):
        assert bz_u_wand(x) == x
        assert 10 <= bz_u_spell(x) <= 19
        assert 20 <= bz_u_breath(x) <= 29
        assert -19 <= bz_m_spell(x) <= -10
        assert -29 <= bz_m_breath(x) <= -20
        assert -39 <= bz_m_wand(x) <= -30


def test_breath_effects_exist_as_keys():
    """PLAN-BREATH decision 3: ZapEffect gains ACID, POISON_GAS and
    DISINTEGRATE; all three are in the registry.  (The pin's original
    "DISINTEGRATE not in ZAP_EFFECTS -- phase B picks it" went stale
    with phase E: the monster-victim disintegration arm landed as
    `_zap_disintegrate`, C zhitm's ZT_DEATH-on-a-BREATH case 4329-4352
    -- a bounced black-dragon breath must not KeyError.  The hero
    victim's blast arm stays in `zhitu` (phase C).)"""
    from core.zap import ZAP_EFFECTS

    assert ZapEffect.ACID in ZAP_EFFECTS
    assert ZapEffect.POISON_GAS in ZAP_EFFECTS
    assert ZapEffect.DISINTEGRATE in ZAP_EFFECTS  # phase E's monster arm
