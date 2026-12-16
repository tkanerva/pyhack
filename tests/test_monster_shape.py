"""Phase 0 of PLAN-MONSTER-SPLIT.md: the Monster shape ledger.

One test per group plus one partition check. The frozen lists are the
guard — the plan's "the next wrong-shaped add is a red test instead of
a review comment".  Adding a field to ``core.types.Monster`` means
filing it in the right group here (or deleting it); the failure
messages say exactly that.

The groups (C's grouping, PLAN-MONSTER-SPLIT.md §1):
  - SHARED  -- the shape the whole port shares (id / pos / hp / the
               timers ...)
  - MONSTER -- the C ``struct monst`` half (mnum / female / ...)
  - PET     -- the C ``struct edog`` half (``Monster.edog`` -- the Edog
               extra; Phase 1 of the split)
  - HERO    -- the C ``struct you`` half (ulevel / ustr / ...)
"""

from __future__ import annotations

import dataclasses

from conftest import make_monster

from core.types import Monster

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
    "m_lev",
    "movement",
    "inventory",
    "sleeping",
    "stuck",
    "poisoned",
    "confused",
    "blind",
    "hallucinating",
    "stunned",
    "mflee",
    "mfleetim",
    "meating",
]

MONSTER_FIELDS = [
    "mnum",
    "female",
    "mpeaceful",
    "malign",
    "mavenge",
    "mcan",
    "seen_resistance",
    "mspec_used",
    "mstrategy",
    "mgoal",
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
    "in_shop",
]

PET_FIELDS = [
    "edog",  # the C edog extra (struct edog, mextra.h 172-184)
]

MONSTER_EXTRAS = ["epri", "eshk", "edog"]

HERO_FIELDS = [
    "uhunger",
    "uhs",
    "fainted",
    "umconf",
    "twoweap",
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
    "skills",
    "intrinsics",
]

GROUPS = {
    "SHARED": SHARED_FIELDS,
    "MONSTER": MONSTER_FIELDS,
    "PET": PET_FIELDS,
    "HERO": HERO_FIELDS,
}

# the fields the fixture itself provides (id/name/pos from the kind,
# hp/max_hp/ac/damage from MONSTER_STATS): a fixture smoke shot of the
# remaining fields must go through the ACCEPTABLE keyword path
FIXTURE_PROVIDED = {"id", "name", "pos", "hp", "max_hp", "ac", "damage"}


def test_monster_shape_is_as_pinned():
    fields = [f.name for f in dataclasses.fields(Monster)]
    flat = set(SHARED_FIELDS) | set(MONSTER_FIELDS) | set(PET_FIELDS) | set(HERO_FIELDS)
    unlisted = set(fields) - flat
    extra = flat - set(fields)
    assert not unlisted and not extra, (
        f"a field was added or removed from Monster — a new field belongs "
        f"to a group in the frozen lists of tests/test_monster_shape.py "
        f"(shared / monster / pet / hero); unlisted={sorted(unlisted)} "
        f"extra={sorted(extra)}"
    )
    # and the groups are disjoint
    assert len(flat) == (
        len(SHARED_FIELDS) + len(MONSTER_FIELDS) + len(PET_FIELDS) + len(HERO_FIELDS)
    )


def test_every_monster_field_passes_through_make_monster():
    """conftest.make_monster builds a monster BY KEYWORD — every shared
    / monster field must be settable that way, so a new field with no
    fixture path is a red test here.  The fixture provides (id/name/pos/
    hp/max_hp/ac/damage) are skipped; hero-half fields are skipped
    (Phase 2 — the plan's whole point)."""
    for field in dataclasses.fields(Monster):
        if field.name in FIXTURE_PROVIDED:
            continue
        if field.name in HERO_FIELDS:
            continue  # a hero-half field is not settable on a monster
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
