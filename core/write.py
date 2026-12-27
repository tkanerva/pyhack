"""Writing: the MAGIC_MARKER apply arm (port of src/write.c).

PLAN-ITEMS phase G.  C's `dowrite` (write.c 73-385) is the MAGIC_MARKER
apply arm (apply.c 4362-4364), NOT a standalone command (PLAN-ITEMS §4
decision 10): it is reached by applying a magic marker, and it asks its
own getobj("write on", write_ok) + getlin("What type of %s do you want
to write?") inside.

C provenance (verified against nethack_index/symbols/write.json):

  src/write.c  cost() 13-57, write_ok() 60-70, dowrite() 73-385,
               new_book_description() 394-418

  SKIP: write.c 253 -- needs shop-billing -- check_unpaid (the marker's shop bill; the shop-billing machinery does not run on a write)
  SKIP: write.c 333 -- needs plname -- svp.plname (the player's name in the "X was here!" line; the port uses the hero Monster's name)
  SKIP: write.c 380 -- needs hold-another-object -- hold_another_object's encumbered-drop arm (the port's addinv has no capacity check, so the new object always joins the pack)

The port's shape: `dowrite(world, hero_id, pen_id, paper_id, text,
rng)` takes the two getobj / getlin answers from the front-end (the
"write on" object and the typed line) and returns `(events, spent)`,
the doapply house shape.  `paper_id is None` is C's getobj cancel
(ECMD_CANCEL, no turn); `text is None` is C's getlin cancel (ECMD_TIME,
a turn, no line).

Named divergences (documented, not bugs):

- `check_unpaid(pen)` (253) is a named skip -- the shop-billing
  machinery does not run on a write;
- `hold_another_object`'s encumbered-drop arm (380) is a named skip --
  the port's `addinv` has no capacity check, so the new object always
  joins the pack;
- `update_inventory()` (275 / 327) is a no-op -- the port's renderer
  repaints the whole frame;
- `svp.plname` (333) is the hero Monster's name (the `plname` token's
  stand-in, the botl._plname precedent);
- C's `impossible()` in `cost`'s default arm (54) is a no-op -- the
  port returns 1000 like C's fall-through;
- `fingers_or_gloves(FALSE)` (92) is always "fingers" (do_wear.c 60-65
  -- the FALSE arm never looks at uarmg).
"""

from __future__ import annotations

from typing import List, Optional

from .attrib import A_WIS, exercise, luck
from .drop import dropx
from .engrave import wipeout_text
from .events import DiscoveryEvent, Event, MessageEvent
from .hacklib import is_blind, is_hallucinating, mungspaces
from .hacklib_inflection import an, upstart, vtense
from .invent import addinv, delobj, doname, type_name_known, useup
from .mkobj import bcsign, mksobj
from .objects import OBJECTS, ObjClass, ObjType, object_type
from .role import PM_WIZARD, role_if
from .rules import process_events
from .spells import SpeKnow, known_spell
from .types import MAXULEV, Item, World, you

__all__ = ["cost", "write_ok", "write_prompt", "dowrite", "new_book_description"]


def _rn1(rng, n: int, off: int) -> int:
    """C ``rn1(n, off)``: rn2(n) + off (the house rng duck-type -- the
    core.potions._rn1 precedent; the rng exposes randint only)."""
    return rng.randint(0, n - 1) + off


def _rn2(rng, n: int) -> int:
    """C ``rn2(n)`` (the house rng duck-type -- the core.hunger._rn2
    precedent; the rng exposes randint only)."""
    return rng.randint(0, n - 1)


# C: cost (write.c 13-57) -- the base price of a scroll or spellbook.
# SPBOOK_CLASS -> 10 * oc_level; the SCR_* ladder; BLANK_PAPER and the
# default -> 1000 (C's impossible() + return 1000).
_SCROLL_COSTS = {
    int(ObjType.SCR_MAIL): 2,
    int(ObjType.SCR_LIGHT): 8,
    int(ObjType.SCR_GOLD_DETECTION): 8,
    int(ObjType.SCR_FOOD_DETECTION): 8,
    int(ObjType.SCR_MAGIC_MAPPING): 8,
    int(ObjType.SCR_AMNESIA): 8,
    int(ObjType.SCR_FIRE): 8,
    int(ObjType.SCR_EARTH): 8,
    int(ObjType.SCR_DESTROY_ARMOR): 10,
    int(ObjType.SCR_CREATE_MONSTER): 10,
    int(ObjType.SCR_PUNISHMENT): 10,
    int(ObjType.SCR_CONFUSE_MONSTER): 12,
    int(ObjType.SCR_IDENTIFY): 14,
    int(ObjType.SCR_ENCHANT_ARMOR): 16,
    int(ObjType.SCR_REMOVE_CURSE): 16,
    int(ObjType.SCR_ENCHANT_WEAPON): 16,
    int(ObjType.SCR_CHARGING): 16,
    int(ObjType.SCR_SCARE_MONSTER): 20,
    int(ObjType.SCR_STINKING_CLOUD): 20,
    int(ObjType.SCR_TAMING): 20,
    int(ObjType.SCR_TELEPORTATION): 20,
    int(ObjType.SCR_GENOCIDE): 30,
}


def cost(otyp: int) -> int:
    """C: cost (write.c 13-57) -- the base cost of a scroll / spellbook
    the marker can write."""
    row = object_type(otyp)
    if int(row.oclass) == int(ObjClass.SPBOOK):
        return 10 * row.oc2
    otyp = int(otyp)
    if otyp in _SCROLL_COSTS:
        return _SCROLL_COSTS[otyp]
    # SCR_BLANK_PAPER and every other otyp: C's impossible() + 1000
    return 1000


def write_ok(item: Item) -> bool:
    """C: write_ok (write.c 60-70) -- the getobj("write on") callback.

    C EXCLUDEs anything that is not a scroll or spellbook, SUGGESTs the
    two blank papers, and DOWNPLAYs the rest.  The port's collapse
    (the apply_ok precedent): the callback answers the SUGGEST set --
    the blank papers -- and the class gate rides the front-end's
    `_after_item` (a wrong-class answer is C's silly_thing refusal)."""
    return int(item.otyp) in (
        int(ObjType.SCR_BLANK_PAPER),
        int(ObjType.SPE_BLANK_PAPER),
    )


def write_prompt(world: World, paper_id: Optional[str]) -> str:
    """C's getlin query (write.c 126): "What type of %s do you want to
    write?" -- the typeword is C's 103-105 (the novel says "book", a
    spellbook "spellbook", anything else "scroll").  The front-end asks
    the shared TEXT question with this line."""
    paper = world.items.get(paper_id) if paper_id is not None else None
    if paper is None:
        return "What type of scroll do you want to write?"
    typeword = (
        "book"
        if int(paper.otyp) == int(ObjType.SPE_NOVEL)
        else ("spellbook" if int(paper.oclass) == int(ObjClass.SPBOOK) else "scroll")
    )
    return f"What type of {typeword} do you want to write?"


def new_book_description(otyp: int) -> str:
    """C: new_book_description (write.c 394-418) -- the spellbook
    description slot of the warp line: the composition descriptions
    (parchment / vellum / cloth) take an "into " prefix, the cover
    descriptions do not."""
    descr = OBJECTS[otyp].descr or ""
    prefix = "into " if descr.lower() in ("parchment", "vellum", "cloth") else ""
    return prefix + descr


def _fingers() -> str:
    """C: fingers_or_gloves(FALSE) (do_wear.c 60-65) -- always
    "fingers" (the FALSE arm never looks at uarmg)."""
    return "fingers"


def _obj_slip(hero, item: Item) -> str:
    """C: Tobjnam(obj, "slip") -- "The <name> slips" (the article'd
    name with the verb conjugated; the throw._tobjnam precedent)."""
    name = doname(hero, item)
    return f"The {name} {vtense(name, 'slip')}"


def _name_known(tables, otyp: int) -> bool:
    """C: objects[otyp].oc_name_known -- the runtime flag when the
    table's own name_known is not already true (the o_init._obj_known
    shape)."""
    row = OBJECTS[otyp]
    if row.name_known and not row.uses_known:
        return True
    return otyp in tables.name_known


def dowrite(
    world: World,
    hero_id: str,
    pen_id: str,
    paper_id: Optional[str],
    text: Optional[str],
    rng,
) -> tuple:
    """C: dowrite (write.c 73-385) -- the MAGIC_MARKER apply arm.

    ``paper_id`` is C's getobj("write on", write_ok) answer (None =
    C's ECMD_CANCEL, no turn); ``text`` is C's getlin answer (None =
    C's getlin cancel, ECMD_TIME, a turn).  Returns ``(events,
    spent)`` -- the doapply house shape."""
    hero = world.actors[hero_id]
    pen = world.items.get(pen_id)
    if pen is None or pen.carrier != hero_id:
        return [], False
    events: List[Event] = []

    # C 87-95: the nohands refusal (ECMD_OK) and the Glib arm
    # (dropx, ECMD_TIME)
    from .mondata import nohands

    if hero.mdata is not None and nohands(hero.mdata):
        return [MessageEvent("You need hands to be able to write!")], False
    if hero.glib:
        events.append(MessageEvent(f"{_obj_slip(hero, pen)} from your {_fingers()}."))
        events += dropx(world, hero, pen, rng)
        return events, True

    # C 97-100: the paper (getobj cancel -> ECMD_CANCEL, no turn)
    paper = world.items.get(paper_id) if paper_id is not None else None
    if paper is None or paper.carrier != hero_id:
        return [], False

    # C 101-105: the typeword (the novel says "book", not "spellbook")
    typeword = (
        "book"
        if int(paper.otyp) == int(ObjType.SPE_NOVEL)
        else ("spellbook" if int(paper.oclass) == int(ObjClass.SPBOOK) else "scroll")
    )

    # C 106-116: the Blind gates
    if is_blind(hero):
        if not paper.dknown:
            events.append(
                MessageEvent(f"You don't know whether that {typeword} is blank or not.")
            )
            return events, False
        if int(paper.oclass) == int(ObjClass.SPBOOK):
            # C 112-114: upstart(ysimple_name(pen)) -- "Your magic
            # marker" (the port's doname stand-in for ysimple_name)
            events.append(
                MessageEvent(
                    f"{upstart('your ' + doname(hero, pen))} "
                    "can't create braille text."
                )
            )
            return events, False

    # C 117: observe_object(paper) -- the discovery choke point (the
    # item's dknown + the type's encountered half)
    process_events(
        world,
        [DiscoveryEvent(otyp=int(paper.otyp), item_id=paper.id, mark_encountered=True)],
        rng,
    )

    # C 118-122: the blank check + the wisdom abuse
    if int(paper.otyp) not in (
        int(ObjType.SCR_BLANK_PAPER),
        int(ObjType.SPE_BLANK_PAPER),
    ):
        events.append(MessageEvent(f"That {typeword} is not blank!"))
        events += exercise(world, A_WIS, False, rng)
        return events, True

    # C 123: makeknown(SCR_BLANK_PAPER) -- discover_object(x, TRUE,
    # TRUE, TRUE): the exercise rides the discovery when the name was
    # not already known (o_init.c 480-483)
    was_known = type_name_known(world, int(ObjType.SCR_BLANK_PAPER))
    process_events(
        world,
        [
            DiscoveryEvent(
                otyp=int(ObjType.SCR_BLANK_PAPER),
                mark_known=True,
                mark_encountered=True,
            )
        ],
        rng,
    )
    if not was_known:
        events += exercise(world, A_WIS, True, rng)

    # C 125-142: the getlin answer is the front-end's (``text``); the
    # normalisation is C's
    if text is None:
        # C 129-130: ESC or an empty line -> ECMD_TIME, no line
        return [], True
    nm = mungspaces(text)
    if not nm:
        return [], True
    low = nm.lower()
    if low.startswith("scroll "):
        nm = nm[7:]
    elif low.startswith("spellbook "):
        nm = nm[10:]
    if nm.lower().startswith("of "):
        nm = nm[3:]
    # C 139-142: " armour" -> " armor " (the extra space munged away)
    idx = nm.lower().find(" armour")
    if idx != -1:
        rest = idx + 7
        tail = mungspaces(nm[rest:])
        nm = nm[:idx] + " armor " + tail

    # C 144-208: the two match loops
    tables = world.obj_tables
    oclass = int(paper.oclass)
    first = tables.bases[oclass]
    last = tables.bases[oclass + 1] - 1
    deferred = 0
    real = 0
    deferralchance = 0
    by_descr = False
    found = -1
    nm_low = nm.lower()
    # the first loop: by name / description
    for i in range(first, last + 1):
        row = OBJECTS[i]
        if row.name is None:
            continue
        if row.name.lower() == nm_low:
            if _name_known(tables, i) or oclass == int(ObjClass.SPBOOK):
                found = i
                break
            # C 161-163: save it in case there are no better by_descr
            # matches, then keep looking
            real = deferred = i
            break
        descr = tables.descr[i]
        if descr is not None and descr.lower() == nm_low:
            by_descr = True
            found = i
            break
    # the second loop: by user-assigned name (the deferral chance)
    if found == -1:
        for i in range(first, last + 1):
            un = tables.uname.get(i)
            if (
                un is not None
                and un.lower() == nm_low
                and not (real and _name_known(tables, i))
            ):
                deferralchance += 1
                if not rng.randint(0, deferralchance - 1):
                    deferred = i
                    by_descr = True
        if deferred:
            found = deferred
    if found == -1:
        events.append(MessageEvent(f"There is no such {typeword}!"))
        return events, True
    i = found

    # C 209-242: the found: labels
    if i in (int(ObjType.SCR_BLANK_PAPER), int(ObjType.SPE_BLANK_PAPER)):
        events.append(MessageEvent("You can't write that!"))
        events.append(MessageEvent("It's obscene!"))
        return events, True
    if i == int(ObjType.SPE_NOVEL):
        # C 215-233: the fanfic lottery (two rn2(3) draws)
        fanfic = not _rn2(rng, 3)
        tearup = not _rn2(rng, 3)
        hallucinating = is_hallucinating(hero)
        if not fanfic:
            events.append(
                MessageEvent(
                    f"You {'try' if tearup else 'prepare'} to write the "
                    "Great Yendorian Novel, but "
                    f"{'have too much' if hallucinating else 'lack'} inspiration."
                )
            )
        else:
            events.append(
                MessageEvent(
                    f"You {'start to ' if not tearup else ''}produce really "
                    f"{'awesome' if hallucinating else 'lame'} fan-fiction."
                )
            )
        if not tearup:
            events.append(MessageEvent("You give up on the idea."))
        else:
            events.append(MessageEvent("You tear it up."))
            useup(world, hero_id, paper)
        return events, True
    if i == int(ObjType.SPE_BOOK_OF_THE_DEAD):
        events.append(MessageEvent("No mere dungeon adventurer could write that."))
        return events, True
    if by_descr and oclass == int(ObjClass.SPBOOK) and not _name_known(tables, i):
        # C 237-242: an unknown spellbook cannot be written by description
        events.append(
            MessageEvent("Unfortunately you don't have enough information to go on.")
        )
        return events, True

    # C 244-247: the literate conduct -- C logs an(typeword)
    # ("became literate by writing a scroll"), not the bare word
    if not you(hero).uconduct.literate:
        world.conduct_log.append(f"became literate by writing {an(typeword)}")
    you(hero).uconduct.literate += 1

    # C 249-250: the new object (mksobj(i, FALSE, FALSE)) + bknown
    new_obj = mksobj(world, rng, i, init=False)
    new_obj.bknown = bool(paper.bknown and pen.bknown)

    # C 252-253: check_unpaid(pen) -- named skip (no shop billing here)

    # C 255-261: the dry-marker gate
    basecost = cost(i)
    if pen.spe < basecost // 2:
        events.append(MessageEvent("Your marker is too dry to write that!"))
        delobj(world, new_obj.id)
        return events, True

    # C 263-283: the real cost, the curseval, the exercise, the burn
    half = basecost // 2
    actualcost = _rn1(rng, half, half)  # C 265: rn1(basecost/2, basecost/2)
    curseval = bcsign(pen) + bcsign(paper)
    events += exercise(world, A_WIS, True, rng)
    if pen.spe < actualcost:
        pen.spe = 0
        events.append(MessageEvent("Your marker dries out!"))
        if oclass == int(ObjClass.SPBOOK):
            events.append(
                MessageEvent("The spellbook is left unfinished and your writing fades.")
            )
        else:
            events.append(MessageEvent("The scroll is now useless and disappears!"))
            useup(world, hero_id, paper)
        delobj(world, new_obj.id)
        return events, True
    pen.spe -= actualcost

    # C 307-339: the knowledge gate
    if oclass == int(ObjClass.SPBOOK):
        spell_knowledge = known_spell(world, i)
    else:
        spell_knowledge = SpeKnow.Unknown
    roll_die = (
        5
        if (role_if(world, PM_WIZARD) and oclass != int(ObjClass.SPBOOK))
        or spell_knowledge == SpeKnow.GoingStale
        else 15
    )
    if (
        not _name_known(tables, i)
        and not (by_descr and i in tables.encountered)
        and spell_knowledge != SpeKnow.Fresh
        # C 318-321: the chain REFUSES on a TRUTHY rnl (good luck
        # biases rnl toward 0, i.e. toward the override PASSING).
        and rng.rnl(roll_die, luck(hero))
    ):
        verb = "fail" if by_descr else "don't know how"
        events.append(MessageEvent(f"You {verb} to write that."))
        if oclass == int(ObjClass.SPBOOK):
            events.append(
                MessageEvent(
                    'You write in your best handwriting:  "My Diary", '
                    "but it quickly fades."
                )
            )
        else:
            if by_descr:
                namebuf = tables.descr[i] or ""
                # C 331: wipeout_text(namebuf, (6 + MAXULEV - u.ulevel)
                # / 6, 0) -- the seed-0 (random) branch
                namebuf = wipeout_text(
                    namebuf, (6 + MAXULEV - you(hero).ulevel) // 6, rng
                )
            else:
                namebuf = f"{world.hero.name} was here!"
            events.append(
                MessageEvent(f'You write "{namebuf}" and the scroll disappears.')
            )
            useup(world, hero_id, paper)
        delobj(world, new_obj.id)
        return events, True

    # C 340-352: the Blind gate (scrolls only; books were caught
    # above).  C 342 refuses INSIDE `if (Blind && rnl(3))` -- a
    # TRUTHY rnl fails the write (bad luck biases rnl toward 2).
    if is_blind(hero) and rng.rnl(3, luck(hero)):
        events.append(
            MessageEvent("You fail to write the scroll correctly and it disappears.")
        )
        useup(world, hero_id, paper)
        delobj(world, new_obj.id)
        return events, True

    # C 354-384: the success tail
    useup(world, hero_id, paper)
    if int(new_obj.oclass) == int(ObjClass.SPBOOK):
        events.append(
            MessageEvent(
                f"The spellbook warps strangely, then turns "
                f"{new_book_description(i)}."
            )
        )
    new_obj.blessed = curseval > 0
    new_obj.cursed = curseval < 0
    if i == int(ObjType.SCR_MAIL):
        # C 365-370: the written mail scroll carries spe = 2
        new_obj.spe = 2
    new_obj.dknown = False
    if _name_known(tables, i) or by_descr:
        # C 377-378: observe_object(new_obj) -- the discovery choke point
        process_events(
            world,
            [DiscoveryEvent(otyp=i, item_id=new_obj.id, mark_encountered=True)],
            rng,
        )
    # C 380-383: hold_another_object -- the port's addinv (the
    # encumbered-drop arm is a named skip)
    addinv(world, hero_id, new_obj)
    return events, True
