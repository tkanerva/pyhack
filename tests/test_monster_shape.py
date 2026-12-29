"""PLAN-MONSTER-SPLIT.md: the Monster / You shape ledger (Phase 0 + 2).

One test per group plus the partition check.  The frozen lists are the
guard -- the plan's "the next wrong-shaped add is a red test instead of
a review comment".  Adding a field to ``core.types.Monster`` means
filing it in the right group here (or deleting it); the failure
messages say exactly that.

The groups (C's grouping, PLAN-MONSTER-SPLIT.md §1):
  - SHARED    -- the shape the whole port shares (id / pos / hp / the
                 timers ...)
  - MONSTER   -- the C ``struct monst`` half (mnum / female / ...)
  - PET       -- the C ``struct edog`` extra (``Monster.edog``, Phase 1)
  - HERO_EXTRA -- the C ``struct you`` extra (``Monster.you``, Phase 2)

And Phase 4's enforcement: the hero's `struct you` fields live in the
``You`` dataclass behind ``Monster.you`` (read through ``you(mon)``);
a plain monster has none of them, and a tokenizer scan pins that no
source file reaches a hero field except through the ``you(...)``
accessor.
"""

from __future__ import annotations

import dataclasses
import io
import pathlib
import tokenize

import pytest

from conftest import make_hero, make_monster

from core.types import Monster, You, you

SHARED_FIELDS = [
    "id",
    "name",
    "pos",
    "hp",
    "max_hp",
    "ac",
    "damage",
    "alive",
    "is_hero",
    "lev",
    "mdata",
    "mintrinsics",  # C: mtmp->mintrinsics (monst.h 124 -- PLAN-EQUIPMENT phase A2)
    "mextrinsics",  # C: mtmp->mextrinsics (monst.h 125 -- PLAN-EQUIPMENT phase A2)
    "m_lev",
    "movement",
    "inventory",
    "sleeping",
    "stuck",
    "poisoned",
    "confused",
    "blind",
    "hallucinating",
    "sick",  # C: Sick (the phase-A status timeout, PLAN-ITEMS)
    "slimed",  # C: Slimed (the phase-A status timeout, PLAN-ITEMS)
    "deaf",  # C: Deaf (the phase-A status timeout, PLAN-ITEMS)
    "glib",  # C: Glib (the phase-A status timeout, PLAN-ITEMS)
    "vomiting",  # C: Vomiting (the phase-A status timeout, PLAN-ITEMS)
    "stunned",
    "stoned",  # C: Stoned (the petrification timeout, Wave 244)
    "stoned_killer",  # C: the delayed_killer(STONED) record (Wave 244)
    "mflee",
    "mfleetim",
    "meating",
    "lastmove",  # C: mtmp->mlstmv (the catchup wave, PLAN-CATCHUP.md)
    "mtrack",  # C: mtmp->mtrack (the tracking wave, PLAN-TRACK.md)
]

MONSTER_FIELDS = [
    "mnum",
    "female",
    "mpeaceful",
    "malign",
    "mavenge",
    "mrevived",
    "mcan",
    "minvis",  # C: mtmp->minvis (monst.h 114 -- the mcastu DISAPPEAR wave)
    "perminvis",  # C: mtmp->perminvis (monst.h 114 -- the mcastu DISAPPEAR wave)
    "invis_blkd",  # C: mtmp->invis_blkd (monst.h 114 -- the mcastu DISAPPEAR wave)
    "permspeed",  # C: mtmp->permspeed (monst.h 211 -- the mcastu HASTE_SELF wave)
    "mspeed",  # C: mtmp->mspeed (monst.h 212 -- the mcastu HASTE_SELF wave)
    "seen_resistance",
    "mspec_used",
    "mstrategy",
    "mgoal",
    "mux",  # C: mtmp->mux (monst.h 96 -- the hero-position-memory wave)
    "muy",  # C: mtmp->muy (monst.h 97 -- the hero-position-memory wave)
    "mundetected",
    "mtrapseen",
    "mtame",
    "weapon_check",
    "is_undead",
    "is_demon",
    "is_golem",
    "is_nonliving",
    "is_flying",
    "ispriest",
    "isshk",
    "epri",
    "eshk",
    "emin",  # the C emin extra (struct emin, mextra.h -- the minion wave)
    "isminion",  # C: mtmp->isminion (the minion wave)
    "wormno",  # C: mtmp->wormno, a 5-bit bitfield (monst.h 168 -- the worm wave)
    "in_shop",
    # ---- the mimic disguise state (monst.h 50-56 + mextra.h's
    # MCORPSENM; Wave 258) ----
    "m_ap_type",  # C: mtmp->m_ap_type (the disguise kind)
    "mappearance",  # C: mtmp->mappearance (the disguised form)
    "mcorpsenm",  # C: MCORPSENM(mtmp) (the named shape / altar alignment)
]

PET_FIELDS = [
    "edog",  # the C edog extra (struct edog, mextra.h 172-184)
]

HERO_EXTRA_FIELDS = [
    "you",  # the C struct you extra (the hero-only u.* fields)
]

# the fields of the You dataclass (C: struct you, include/you.h) --
# the ORDER is the dataclass definition order
YOU_FIELDS = [
    "ulevel",
    "uexp",
    "urexp",
    "ulevelmax",
    "ulevelpeak",
    "ustr",
    "ucon",
    "udex",
    "uwis",
    "uint",
    "ucha",
    "uen",
    "uenmax",
    "uenpeak",
    "ueninc",
    "uhpinc",
    "uhunger",
    "uhs",
    "fainted",
    "umconf",
    "uedibility",  # C: u.uedibility (the food-detection wave, detect.c 519)
    "uspellprot",  # C: u.uspellprot (the SPE_PROTECTION AC bonus, spell.c 1103-1177)
    "uspmtime",  # C: u.uspmtime (the spell-protection duration, spell.c 1169-1170)
    "usptime",  # C: u.usptime (the spell-protection countdown, spell.c 1171-1172)
    "polymorph_timer",  # C: u.mtimedone (the polymorph wave, polyself.c 813)
    "rehumanized",  # the form-death rehumanize flag (the polymorph wave, decision 6)
    "spells",  # C: svs.spl_book[] (the spellbook study wave, spell.c 393-436)
    "twoweap",
    "skills",
    "intrinsics",
    "prop_timers",  # C: u.uprops[p].intrinsic TIMEOUT half (PLAN-EQUIPMENT phase A1)
    "hinvis",  # C: HInvis (the phase-A intrinsic timeout, PLAN-ITEMS)
    "hsee_invisible",  # C: HSee_invisible (the phase-A intrinsic timeout)
    "hfast",  # C: HFast (the phase-A intrinsic timeout)
    "hlevitation",  # C: HLevitation (the phase-A intrinsic timeout)
    "levitation_special",  # C: HLevitation's I_SPECIAL bit (the phase-A levitation flag)
    "hdetect_monsters",  # C: HDetect_monsters (the phase-A intrinsic timeout)
    "ulycn",  # C: u.ulycn (the were-creature wave, were.c 191-237)
    "usteed",  # C: u.usteed (the riding wave, steed.c)
    "urideturns",  # C: u.urideturns (the riding wave, steed.c 386-398)
    "ugallop",  # C: u.ugallop (the riding wave, steed.c 448)
    "uball",  # C: uball -- the punishment ball's id (ball.c, Wave 203)
    "uchain",  # C: uchain -- the punishment chain's id (ball.c, Wave 203)
    "bc_order",  # C: u.bc_order -- the blind ball & chain stacking
    "bc_felt",  # C: u.bc_felt -- what the blind hero feels
    "bglyph",  # C: u.bglyph -- the glyph under the felt ball
    "cglyph",  # C: u.cglyph -- the glyph under the felt chain
    # ---- the attribute-modification state (src/attrib.c, Wave 205) ----
    "amax",  # C: u.amax.a[] -- the peak of each characteristic
    "aexe",  # C: u.aexe.a[] -- the exercise accumulation
    "atemp",  # C: u.atemp.a[] -- the temporary adjustment
    "atime",  # C: u.atime.a[] -- its countdown
    "uhppeak",  # C: u.uhppeak -- the highest max HP reached
    "uluck",  # C: u.uluck -- the luck counter
    "moreluck",  # C: u.moreluck -- the luckstone bonus
    "ualign_record",  # C: u.ualign.record -- the alignment record
    "ualign_abuse",  # C: u.ualign.abuse -- the abuse counter
    "umoney0",  # C: u.umoney0 -- the starting-gold accumulator (u_init.c, Wave 209)
    "uroleplay",  # C: u.uroleplay -- the pauper / nudist / blind conducts (u_init.c, Wave 209)
    "uconduct",  # C: u.uconduct -- the conduct counters (uhitm.c, Wave 268)
    "ux0",  # C: u.ux0 -- the hero's previous square (Wave 235)
    "uy0",  # C: u.uy0 -- the hero's previous square (Wave 235)
    # ---- the swallow state (Wave 250) ----
    "ustuck",  # C: u.ustuck -- the monster holding / swallowing the hero
    "ustuck_mid",  # C: u.ustuck_mid -- the gulpmm mid-swap marker
    "uswallow",  # C: u.uswallow -- the hero is inside u.ustuck
    "uswldtim",  # C: u.uswldtim -- the swallow countdown
    "uundetected",  # C: u.uundetected -- the hero is hiding (Wave 287)
    "digging",  # C: svc.context.digging -- the multi-turn dig state (PLAN-APPLY phase 0)
]

GROUPS = {
    "SHARED": SHARED_FIELDS,
    "MONSTER": MONSTER_FIELDS,
    "PET": PET_FIELDS,
    "HERO_EXTRA": HERO_EXTRA_FIELDS,
}

# the fields the fixture itself provides (id/name/pos from the kind,
# hp/max_hp/ac/damage from MONSTER_STATS): a fixture smoke shot of the
# remaining fields must go through the ACCEPTABLE keyword path
FIXTURE_PROVIDED = {"id", "name", "pos", "hp", "max_hp", "ac", "damage"}


def test_monster_shape_is_as_pinned():
    fields = [f.name for f in dataclasses.fields(Monster)]
    flat = (
        set(SHARED_FIELDS)
        | set(MONSTER_FIELDS)
        | set(PET_FIELDS)
        | set(HERO_EXTRA_FIELDS)
    )
    unlisted = set(fields) - flat
    extra = flat - set(fields)
    assert not unlisted and not extra, (
        f"a field was added or removed from Monster — a new field belongs "
        f"to a group in the frozen lists of tests/test_monster_shape.py "
        f"(shared / monster / pet / hero_extra); unlisted={sorted(unlisted)} "
        f"extra={sorted(extra)}"
    )
    # and the groups are disjoint
    assert len(flat) == (
        len(SHARED_FIELDS)
        + len(MONSTER_FIELDS)
        + len(PET_FIELDS)
        + len(HERO_EXTRA_FIELDS)
    )


def test_every_monster_field_passes_through_make_monster():
    """conftest.make_monster builds a monster BY KEYWORD — every shared
    / monster field must be settable that way, so a new field with no
    fixture path is a red test here.  The fixture provides (id/name/pos/
    hp/max_hp/ac/damage) are skipped."""
    for field in dataclasses.fields(Monster):
        if field.name in FIXTURE_PROVIDED:
            continue
        default = (
            field.default
            if field.default is not dataclasses.MISSING
            else field.default_factory()
        )
        make_monster("goblin", **{field.name: default})


def test_pet_extra_fields_are_inside_edog():
    """The edog half of the C struct lives behind Monster.edog (Phase 1
    of the split) — a new C-edog field lands in the Edog dataclass, not
    as an 80th Monster field."""
    from core.types import Edog

    edog_fields = [f.name for f in dataclasses.fields(Edog)]
    assert edog_fields == [
        "hungrytime",
        "mhpmax_penalty",
        "apport",
        "whistletime",
        "ogoal",
        "dropdist",
        "droptime",
    ], (
        f"a field was added to Edog — file it in the frozen list at the "
        f"bottom of tests/test_monster_shape.py (the C edog struct, "
        f"mextra.h 172-184); got {edog_fields}"
    )


def test_you_fields_are_the_hero_half():
    """The C ``struct you`` half lives in the You dataclass behind
    Monster.you (Phase 2 of the split) — the frozen field list."""
    you_fields = [f.name for f in dataclasses.fields(You)]
    assert you_fields == YOU_FIELDS, (
        f"a field was added to You — file it in the frozen YOU_FIELDS "
        f"list of tests/test_monster_shape.py (the C struct you, "
        f"include/you.h); got {you_fields}"
    )


def test_a_plain_monster_has_no_you_half():
    """The type is the guard (the plan's whole point): a monster that is
    not the hero carries NO `struct you` field and no ``Monster.you``,
    so a hero-only read is an AttributeError / the accessor's refusal,
    not a silent zero."""
    mon = make_monster("goblin")
    assert mon.you is None
    for field in YOU_FIELDS:
        assert not hasattr(mon, field), f"Monster still has hero field {field}"
    with pytest.raises(AssertionError):
        you(mon)


def test_the_hero_carries_its_you():
    """conftest.make_hero (like core.worldgen's _make_hero) allocates
    the You extra; a `uhunger=` / `ulevel=` keyword lands in it."""
    hero = make_hero()
    assert hero.is_hero
    assert hero.you is not None
    assert you(hero) is hero.you
    hero2 = make_hero(uhunger=1234, ulevel=3)
    assert you(hero2).uhunger == 1234
    assert you(hero2).ulevel == 3
    # a monster never gets one
    assert make_monster("goblin").you is None


def _bare_hero_field_accesses(path: pathlib.Path):
    """Tokenize-scan a source file for ``.FIELD`` accesses whose field
    is a You field and whose receiver is NOT the ``you(...)`` call.
    A local alias assigned from a ``you(...)`` call (``y = you(mon)``
    then ``y.field``) is ACCEPTED: the scanner checks the two tokens
    before the field, and an alias's ``= you(...)`` assignment is the
    receiver's proof (the Wave-121 lesson's inverse -- the alias is
    data flow the tokenizer cannot see, so the assignment site is the
    only place it can be checked)."""
    toks = list(tokenize.generate_tokens(io.StringIO(path.read_text()).readline))
    # the alias names: a NAME whose assignment's right-hand side is a
    # `you(...)` call.  The scan finds each `you(` call and checks the
    # `=` that follows its closing paren (the Wave-121 lesson's
    # inverse -- an alias is data flow the tokenizer cannot see, so the
    # assignment site is the only place it can be checked).
    # the import lines: a dotted module path (`from .spells import`,
    # `import core.spells`) puts a `.FIELD` token pair on the line
    # without a hero field being read -- the line is not an access.
    # (A real `.spells` access never shares a line with `import`.)
    import_lines = {
        t.start[0]
        for t in toks
        if t.type == tokenize.NAME and t.string in ("import", "from")
    }
    aliases = set()
    for i, t in enumerate(toks):
        if not (t.type == tokenize.NAME and t.string == "you"):
            continue
        # walk forward over the call's parens to its `)`
        depth = 0
        j = i
        while j < len(toks):
            if toks[j].type == tokenize.OP and toks[j].string == "(":
                depth += 1
            elif toks[j].type == tokenize.OP and toks[j].string == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        # the `=` (and not `==`) that follows the call closes it
        if (
            j + 1 < len(toks)
            and toks[j + 1].type == tokenize.OP
            and toks[j + 1].string == "="
            and i >= 1
            and toks[i - 1].type == tokenize.NAME
        ):
            aliases.add(toks[i - 1].string)
    bad = []
    for i, t in enumerate(toks):
        if t.type != tokenize.NAME or t.string not in YOU_FIELDS:
            continue
        if i < 2 or toks[i - 1].type != tokenize.OP or toks[i - 1].string != ".":
            continue
        if not (toks[i - 2].type == tokenize.OP and toks[i - 2].string == ")"):
            # the alias arm: the receiver is a local aliased from you()
            if toks[i - 2].type == tokenize.NAME and toks[i - 2].string in aliases:
                continue
            if t.start[0] not in import_lines:
                bad.append((t.start[0], t.string))
            continue
        depth = 0
        j = i - 2
        while j >= 0:
            if toks[j].type == tokenize.OP and toks[j].string == ")":
                depth += 1
            elif toks[j].type == tokenize.OP and toks[j].string == "(":
                depth -= 1
                if depth == 0:
                    break
            j -= 1
        if j < 1 or toks[j - 1].type != tokenize.NAME or toks[j - 1].string != "you":
            if t.start[0] not in import_lines:
                bad.append((t.start[0], t.string))
    return bad


def test_no_bare_hero_field_access_anywhere():
    """Phase 4's enforcement: after the split a hero field is reachable
    only through ``you(mon)`` -- every ``.FIELD`` access in the source
    and the test suite must sit on a ``you(...)`` call (the attribute
    does not exist on a plain monster, so the type checker and the
    suite enforce the rest)."""
    root = pathlib.Path(__file__).resolve().parent.parent
    files = (
        sorted((root / "core").glob("*.py"))
        + sorted((root / "ui").rglob("*.py"))
        + sorted((root / "tests").glob("*.py"))
        + [root / "conftest.py", root / "main.py"]
    )
    offenders = {}
    for path in files:
        bad = _bare_hero_field_accesses(path)
        if bad:
            offenders[str(path.relative_to(root))] = bad
    assert not offenders, (
        f"a hero field (struct you) is read without the you(mon) "
        f"accessor: {offenders}"
    )
