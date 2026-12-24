"""Gold theft (port of src/steal.c's gold half: ``somegold`` +
``stealgold``).

The leprechaun (and the leprechaun-shaped hero) steals GOLD PIECES only
-- "leprechauns don't care for lesser coins" (C's ``findgold`` tests
``otyp == GOLD_PIECE``, not the COIN class).  ``findgold`` and
``money_cnt`` already live in ``core.invent`` (invent.c's gold group,
Wave 27); this module adds the two remaining gold functions:

- ``somegold`` (steal.c 13-34): the proportional subset of a purse --
  C's six-bucket ``rn1`` ladder (the port's ``rn1(x, y)`` is
  ``rng.randint(y, x + y)``; ONE draw per purse, exactly the bucket the
  amount falls in).

- ``stealgold`` (steal.c 57-116): a monster steals gold from the hero
  at the hero's square -- the floor-pile arm (the first gold pile at the
  hero's square, when it beats the purse in quantity or the ``!rn2(5)``
  coin flip lands) or the proportional arm (a ``somegold`` subset of the
  purse), then the ``rloc`` (RLOC_MSG) + ``monflee`` tail.

The port shape: ``stealgold`` is a plain EVENT-RETURNING function (not a
generator -- C's ``stealgold`` draws only ``rn2(5)`` / the ``somegold``
ladder / the ``rloc`` destination draws and never yields, so a list
producer fits); ``rloc``'s draws ride the same rng through ``teleport``.

Divergences (named at the sites): C's ``mbodypart(who, FOOT)`` has no
port namer -- the line reads "feet" (C's "hooves/claws" per species and
the "rear " strip have no port table; the slithy "coils" override IS
ported).  C's ``disp.botl = TRUE`` is the status-line redraw -- no port
state.  C's ``g_at`` floor walk reads ``nexthere``; the port reads
``world.items_at(pos)`` filtered through ``findgold``.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .events import Event, MessageEvent
from .hacklib_inflection import makeplural, s_suffix
from .types import Item, Monster, World, you

GOLD_PIECE_COST = 1000  # C: objects[GOLD_PIECE].oc_cost (objects_data.py)


def _rn2(rng, n: int) -> int:
    """C rn2(n): a roll in 0..n-1 (the house duck-typed adapter)."""
    return rng.randint(0, n - 1)


def somegold(lmoney: int, rng) -> int:
    """C: somegold (src/steal.c 13-34): a proportional subset of the
    purse.  C's six-bucket ladder, ONE ``rn1`` draw per purse (the
    bucket is decided by the amount, so only one bucket's draw is ever
    spent).  C's ``rn1(x + 1, y)`` is ``rng.randint(y, x + y)`` here;
    C's ``LARGEST_INT`` clamp is inert (a purse never approaches it --
    the port keeps the draw on the bucket bound)."""
    igold = lmoney
    if igold < 50:
        pass  # C: all gold
    elif igold < 100:
        igold = rng.randint(25, igold)  # C: rn1(igold - 25 + 1, 25)
    elif igold < 500:
        igold = rng.randint(50, igold)  # C: rn1(igold - 50 + 1, 50)
    elif igold < 1000:
        igold = rng.randint(100, igold)  # C: rn1(igold - 100 + 1, 100)
    elif igold < 5000:
        igold = rng.randint(500, igold)  # C: rn1(igold - 500 + 1, 500)
    elif igold < 10000:
        igold = rng.randint(1000, igold)  # C: rn1(igold - 1000 + 1, 1000)
    else:
        igold = rng.randint(5000, igold)  # C: rn1(igold - 5000 + 1, 5000)
    return igold


def _floor_gold(world: World, hero: Monster) -> Optional[Item]:
    """C 66-68: the first gold pile at the hero's square (``g_at`` +
    the ``otyp != GOLD_PIECE`` skip walk -- C's ``nexthere`` chain is
    the port's floor pile list)."""
    from .invent import findgold  # local import: the cycle guard

    return findgold(world.items_at(hero.pos))


def _snatch_words(world: World, hero: Monster) -> Tuple[str, str]:
    """C 77-91: the ``whose`` / ``what`` pair of the snatch line.  The
    steed arm (``u.usteed``): "your <steed>'s" + the plural foot part
    (C's ``mbodypart(FOOT)`` has no port namer -- "feet", the named
    divergence; the "rear " strip is dead with it).  The slithy override
    (``slithy(who->data)``) reads the WHO (the steed when mounted)."""
    from .mondata import slithy

    steed_id = you(world.hero).usteed
    if steed_id is not None and steed_id in world.actors:
        steed = world.actors[steed_id]
        whose = s_suffix(f"your {steed.name}")  # C: s_suffix(y_monnam)
        what = makeplural("feet")  # C: mbodypart(who, FOOT) -- "feet"
        who = steed
    else:
        whose = "your"
        what = makeplural("feet")  # C: body_part(FOOT) -- "feet"
        who = hero
    # C: the slithy override -- "[avoid "between your rear regions" :-]"
    if who.mdata is not None and slithy(who.mdata):
        what = "coils"
    return whose, what


def stealgold(world: World, mtmp: Monster, rng) -> List[Event]:
    """C: stealgold (src/steal.c 57-116): a monster steals gold from
    the hero.  Returns the message events (C's ``pline`` / ``Your``
    lines); the world mutations (the pack move, the rloc, the flee)
    happen here directly -- the callers that need the scratch flushed
    between phases apply through their own driver.

    C's draw order: the floor-pile gate's ``rn2(5)`` (ONLY when a purse
    exists and the pile is NOT bigger), the ``somegold`` ladder (one
    draw) and the ``rloc`` destination draws (inside ``teleport.rloc``).
    """
    from .display import newsym
    from .invent import addinv, findgold, freeinv, money_cnt
    from .mkobj import splitobj
    from .monmove import monflee
    from .props import has_property
    from .objects import Prop
    from .teleport import rloc, tele_restrict
    from .worn import setnotworn

    hero = world.hero
    fgold = _floor_gold(world, hero)  # C 60-68
    ygold = findgold(hero.inventory)  # C 71: "Do you have real gold?"
    events: List[Event] = []

    # C 73: the floor-pile arm -- a bigger pile always wins; else the
    # coin flip (the draw is spent ONLY when a purse exists and the pile
    # is not bigger -- C's || short-circuit)
    take_floor = fgold is not None and (
        ygold is None or fgold.quan > ygold.quan or _rn2(rng, 5) == 0
    )
    if take_floor:
        assert fgold is not None
        fgold.carrier = None  # C 74: obj_extract_self
        fgold.pos = None
        # C 75: add_to_minv -- the port's monster pack is
        # registry-backed, so the stack goes through addinv (its merge
        # walk == C's add_to_minv merge walk)
        addinv(world, mtmp.id, fgold)  # C 75: add_to_minv (merge walk)
        newsym(world, hero.pos)  # C 76
        whose, what = _snatch_words(world, hero)
        # C 92-93: the snatches line -- "(Levitation || Flying)" reads
        # the HERO (the flight state of the one being robbed)
        beneath = has_property(world, hero, Prop.LEVITATION) or has_property(
            world, hero, Prop.FLYING
        )
        events.append(
            MessageEvent(
                f"{mtmp.name} quickly snatches some gold "
                f"{'beneath' if beneath else 'between'} {whose} {what}!"
            )
        )
        # C 94-98: the tail -- the purse-less thief teleports home more
        # often (the draw is spent ONLY when a purse exists)
        if ygold is None or _rn2(rng, 5) == 0:
            restricted, restr_events = tele_restrict(world, mtmp)
            events += restr_events
            if not restricted:
                events += rloc(world, mtmp, rng, msg=True)  # C: RLOC_MSG
            release = monflee(mtmp, 0, False, False, world=world)  # C 97
            if release is not None:
                # C's release_hero events (the Wave-256 ustuck head)
                events.extend(e for batch in release for e in batch)
    elif ygold is not None:
        # C 99-115: the proportional arm -- a somegold subset of the
        # purse, split off, handed to the thief
        purse = money_cnt(hero)  # C: money_cnt(gi.invent)
        tmp = (somegold(purse, rng) + GOLD_PIECE_COST - 1) // GOLD_PIECE_COST
        tmp = min(tmp, ygold.quan)
        if tmp < ygold.quan:
            ygold = splitobj(world, ygold, tmp)  # C 105: the child is free
        else:
            setnotworn(hero, ygold)  # C 107
        # C 108-109: freeinv + add_to_minv.  The split child is
        # already free (carrier / pos None), so freeinv's unlink is a
        # no-op for it; the whole-stack arm needs the real unlink.
        # addinv's merge walk == C's add_to_minv merge walk.
        freeinv(world, hero.id, ygold)  # C 108
        addinv(world, mtmp.id, ygold)  # C 109: add_to_minv
        events.append(MessageEvent("Your purse feels lighter."))  # C 110
        restricted, restr_events = tele_restrict(world, mtmp)
        events += restr_events
        if not restricted:
            events += rloc(world, mtmp, rng, msg=True)  # C: RLOC_MSG
        release = monflee(mtmp, 0, False, False, world=world)  # C 113
        if release is not None:
            # C's release_hero events (the Wave-256 ustuck head)
            events.extend(e for batch in release for e in batch)
        # C 114: disp.botl -- the named skip above
    return events
