"""Tests for the object table initialization (core.o_init).

Ground truth is src/o_init.c: init_objects() 150-235 (bases[], the
oc_name_known repair, init_oclass_probs, shuffle_all, the one-shot
WAN_NOTHING roll), init_oclass_probs() 239-265, setgemprobs() 53-81,
randomize_gem_colors() 84-109, shuffle() 112-148, shuffle_all() 321-347,
obj_shuffle_range() 268-318, oinit() 367-372, observe_object() 441-451,
discover_object() 453-494, undiscover_object() 497-523,
interesting_to_discover() 525-540, and the name helper disco_typename()
660-689 (which is obj_typename(), objnam.c 201-293, plus the Samurai
brackets).  Class ids and MAXOCLASSES = 18 come from include/defsym.h
466-485; the rows the walk visits come from include/objects.h.
"""

from core.objects import (
    IMMEDIATE,
    MAXOCLASSES,
    NODIR,
    NUM_OBJECTS,
    O,
    OBJECTS,
    ObjClass,
)
from core.o_init import (
    ObjTables,
    discover_object,
    interesting_to_discover,
    obj_shuffle_range,
    oinit,
    observe_object,
    randomize_gem_colors,
    setgemprobs,
    shuffle,
    typename,
    undiscover_object,
)
from core.rnd import Rng


def test_class_probability_totals_are_positive():
    state = ObjTables(Rng(b"probs"))
    # init_oclass_probs (o_init.c 239-265) sums oc_prob from
    # bases[oclass] through bases[oclass+1]-1.  Every real class is
    # non-empty and has a positive total (heavy iron ball and iron chain
    # are 1000 each, the two venoms 500 each, objects.h 1624-1642), so
    # C's "zero/negative" impossible() + repair (253-262) never fires.
    for oclass in range(2, MAXOCLASSES):
        assert state.prob_totals[oclass] > 0, oclass
    # ILLOBJ is the one documented exception (o_init.c 253).  The class
    # walk starts at first = MAXOCLASSES (168), so bases[ILLOBJ] never
    # gets a range of its own; the gap-filling loop (206-208) copies
    # bases[WEAPON] (= FIRST_OBJECT = 18) into it, making the range
    # EMPTY.  Whichever way a port reads it (empty, or objects[0..17] =
    # the strange object plus the generic slots), every oc_prob in it is
    # 0, so the total is 0 and no repair fires either.
    assert state.prob_totals[ObjClass.ILLOBJ] == 0


def test_gem_probs_at_level_zero():
    """setgemprobs(NULL) means lev 0 (o_init.c 58-62): the first
    `9 - lev/3` = 9 real gem rows get oc_prob 0 and the remaining 13
    share the fixed budget of 171:
    (171 + k) / (LAST_REAL_GEM + 1 - first) = (171 + k) / 13, i.e.
    eleven 13s followed by two 14s."""
    state = ObjTables(Rng(b"gem0"))
    first = state.bases[ObjClass.GEM]
    # objects.h 1526-1543: dilithium crystal ... citrine
    for j in range(9):
        assert state.prob[first + j] == 0
    # citrine is row 8, so the tail is aquamarine (row 9) .. jade (row 21)
    tail, jade = first + 9, O.JADE.value + 1
    rest = state.prob[tail:jade]
    assert len(rest) == 13  # NUM_REAL_GEMS - 9
    assert all(p in (13, 14) for p in rest)
    assert rest[0] == 13 and rest[-1] == 14


def test_gem_probs_at_high_level():
    """Once lev >= 27 the `9 - lev/3` count is <= 0, so nothing is
    suppressed and all 22 real gems (dilithium crystal .. jade) share the
    171 points over a divisor of LAST_REAL_GEM + 1 - bases[GEM] = 22:
    (171 + k) / 22.  C clamps lev to maxledgerno() first (o_init.c
    58-60), which makes no difference anywhere in 27..30."""
    state = ObjTables(Rng(b"gem30"))
    setgemprobs(state, 30)
    first = state.bases[ObjClass.GEM]
    for idx in range(first, O.JADE.value + 1):
        assert state.prob[idx] > 0
    assert state.prob[first] == 7  # 171 // 22


def test_oinit_uses_current_ledger_level():
    """C's oinit() is exactly one call, setgemprobs(&u.uz) (o_init.c
    367-372), so the gem probabilities always describe the level the
    hero is on.  The port passes the ledger number instead of a d_level,
    so two calls must give the two different answers."""
    state = ObjTables(Rng(b"oinit"))
    first = state.bases[ObjClass.GEM]
    oinit(state, Rng(b"oinit"), ledger_level=30)
    assert state.prob[first] == 7  # no gems suppressed: 171 // 22
    oinit(state, Rng(b"oinit"), ledger_level=0)
    assert state.prob[first] == 0  # the nine best gems are gone again


def test_init_is_deterministic():
    # init_objects consumes its randomness from one stream (the
    # shuffle_all() draws plus the final WAN_NOTHING roll, o_init.c
    # 229-234), so an identical seed must reproduce every shuffled
    # column.
    a = ObjTables(Rng(b"same"))
    b = ObjTables(Rng(b"same"))
    assert a.descr == b.descr
    assert a.color == b.color
    assert a.material == b.material
    assert a.prob == b.prob
    assert a.wand_nothing_dir == b.wand_nothing_dir


def test_wand_nothing_dir():
    # o_init.c 234: objects[WAN_NOTHING].oc_dir = rn2(2) ? NODIR :
    # IMMEDIATE.  Those are the only two values it can ever take, so
    # this is a smoke test for the field, not a question with a wrong
    # answer; which one you get depends on the tail of the seed.
    state = ObjTables(Rng(b"nothing"))
    assert state.wand_nothing_dir in (NODIR, IMMEDIATE)


class ScriptedRng:
    def __init__(self, *values):
        self.values = list(values)

    def rn2(self, x):
        return self.values.pop(0)


def test_randomize_gem_colors():
    state = ObjTables(Rng(b"gemc"))
    # reset to the unshuffled static descriptions/colors first
    state.descr = [o.descr for o in OBJECTS]
    state.color = [o.color for o in OBJECTS]
    # randomize_gem_colors (o_init.c 84-109) is three independent rolls:
    # rn2(2) != 0 -> turquoise copies sapphire, rn2(2) != 0 -> aquamarine
    # copies sapphire, rn2(4) == 1 -> fluorite copies sapphire.
    randomize_gem_colors(state, ScriptedRng(1, 1, 1))
    assert state.descr[O.TURQUOISE.value] == "blue"  # sapphire's
    assert state.descr[O.AQUAMARINE.value] == "blue"
    assert state.descr[O.FLUORITE.value] == "blue"
    # COPY_OBJ_DESCR copies oc_descr_idx *and* oc_color (87-88), so the
    # colour has to travel with the description.
    assert state.color[O.TURQUOISE.value] == state.color[O.SAPPHIRE.value]
    assert state.color[O.AQUAMARINE.value] == state.color[O.SAPPHIRE.value]
    assert state.color[O.FLUORITE.value] == state.color[O.SAPPHIRE.value]

    # all three rolls 0: turquoise and aquamarine keep their own "green"
    # and fluorite keeps its own "violet" (case 0 of the switch, 96-97).
    state.descr = [o.descr for o in OBJECTS]
    state.color = [o.color for o in OBJECTS]
    randomize_gem_colors(state, ScriptedRng(0, 0, 0))
    assert state.descr[O.FLUORITE.value] == "violet"
    assert state.descr[O.TURQUOISE.value] == "green"  # unchanged
    assert state.descr[O.AQUAMARINE.value] == "green"  # unchanged

    # rn2(4) == 3: fluorite takes emerald's "green" (104-106); the two
    # rn2(2) rolls on 0 leave turquoise alone.
    state.descr = [o.descr for o in OBJECTS]
    state.color = [o.color for o in OBJECTS]
    randomize_gem_colors(state, ScriptedRng(0, 0, 3))
    assert state.descr[O.FLUORITE.value] == "green"  # emerald's
    assert state.color[O.FLUORITE.value] == state.color[O.EMERALD.value]
    assert state.descr[O.TURQUOISE.value] == "green"  # unchanged


def test_shuffle_permutes_unknown_descriptions():
    """shuffle() (o_init.c 112-148) only ever exchanges oc_descr_idx
    between two rows of [o_low, o_high], so the multiset of descriptions
    in a range is invariant.  That is a necessary condition and nothing
    more -- a no-op shuffle satisfies it too; the next test pins the
    actual permutation."""
    state = ObjTables(Rng(b"shuf"))
    # rings: all unknown, all described -> descriptions are permuted
    lo = state.bases[ObjClass.RING]
    hi = state.bases[ObjClass.RING + 1] - 1
    upper = hi + 1
    static = sorted(d for d in (OBJECTS[i].descr for i in range(lo, upper)) if d)
    current = sorted(d for d in state.descr[lo:upper] if d)
    assert static == current


def test_shuffle_moves_descriptions():
    """The C loop, verbatim (o_init.c 125-147): for each unknown row j it
    draws i = j + rn2(o_high - j + 1) (retrying past known rows) and
    swaps.  Over two unknown rows that is one rn2(2) and one rn2(1), so
    the presets 1 and 0 exchange the pair."""
    state = ObjTables(Rng(b"swap"))
    lo = O.RIN_PROTECTION.value  # "black onyx"
    hi = lo + 1  # RIN_REGENERATION, "moonstone"
    assert OBJECTS[lo].descr != OBJECTS[hi].descr
    assert lo not in state.name_known and hi not in state.name_known
    before = (state.descr[lo], state.descr[hi])
    assert before[0] != before[1]  # a permutation of distinct stones
    shuffle(state, ScriptedRng(1, 0), lo, hi, True)
    assert (state.descr[lo], state.descr[hi]) == (before[1], before[0])


def test_known_objects_do_not_move():
    state = ObjTables(Rng(b"shuf2"))
    # force one potion known, then re-shuffle just the potion range
    otyp = O.POT_HEALING.value
    state.name_known.add(otyp)
    fixed = state.descr[otyp]
    lo, hi = obj_shuffle_range(state, O.POT_HEALING)
    shuffle(state, Rng(b"shuf3"), lo, hi, True)
    # a known row is skipped twice: by the counting loop (119-121) and by
    # the swapping loop (126-127), and the retry loop (128-130) will not
    # land on it either, so its description cannot move.
    assert state.descr[otyp] == fixed
    # water keeps its fixed description (outside the shuffle range)
    assert obj_shuffle_range(state, O.POT_WATER) == (O.POT_WATER, O.POT_WATER)
    assert hi == O.POT_WATER.value - 1


def test_obj_shuffle_ranges():
    state = ObjTables(Rng(b"range"))
    # RING/WAND/VENOM are shuffled as an entire class (304-310).
    assert obj_shuffle_range(state, O.RIN_PROTECTION) == (
        state.bases[ObjClass.RING],
        state.bases[ObjClass.RING + 1] - 1,
    )
    assert obj_shuffle_range(state, O.WAN_LIGHT) == (
        state.bases[ObjClass.WAND],
        state.bases[ObjClass.WAND + 1] - 1,
    )
    assert obj_shuffle_range(state, O.BLINDING_VENOM) == (
        state.bases[ObjClass.VENOM],
        state.bases[ObjClass.VENOM + 1] - 1,
    )
    # SCROLL is "everything up to the first non-magic or unique row"
    # (294-303).  In C that first non-magic scroll is SCR_MAIL
    # (objects.h 1263, inside #ifdef MAIL_STRUCTURES), so the range ends
    # with the last of the 20 extra labels, SC20.  The port's table has
    # no mail row -- tests/test_objects.py pins SCR_BLANK_PAPER == 364,
    # the index C gives the mail scroll -- so blank paper is its first
    # non-magic scroll and the range is the same 21 real scrolls + 20
    # extra labels = 42 rows either way.
    assert obj_shuffle_range(state, O.SCR_IDENTIFY) == (
        state.bases[ObjClass.SCROLL],
        O.SCR_BLANK_PAPER.value - 1,
    )
    # SPBOOK likewise stops at the first non-magic book, blank paper
    # (objects.h 1425); the novel and the Book of the Dead come after it
    # and are excluded anyway.
    assert obj_shuffle_range(state, O.SPE_HEALING) == (
        state.bases[ObjClass.SPBOOK],
        O.SPE_BLANK_PAPER.value - 1,
    )
    # Amulets stop at the deliberately non-magic fake Amulet of Yendor,
    # which "must come before real one because selection for description
    # shuffling stops when a non-magic amulet is encountered"
    # (objects.h 861-869), so all eleven magic amulets shuffle.
    assert obj_shuffle_range(state, O.AMULET_OF_GUARDING) == (
        state.bases[ObjClass.AMULET],
        O.FAKE_AMULET_OF_YENDOR.value - 1,
    )
    # POTION_CLASS is special: it is not scanned for magic at all
    # (289-293), it just stops one short of the potion of water, the one
    # fixed description.  Non-magic potions (sickness, fruit juice, acid,
    # oil) are inside the range and do get shuffled.
    assert obj_shuffle_range(state, O.POT_HEALING) == (
        state.bases[ObjClass.POTION],
        O.POT_WATER.value - 1,
    )
    # ARMOR_CLASS has four sub-ranges (279-288) and nothing else.
    assert obj_shuffle_range(state, O.HELMET) == (
        O.HELMET.value,
        O.HELM_OF_TELEPATHY.value,
    )
    assert obj_shuffle_range(state, O.LEATHER_GLOVES) == (
        O.LEATHER_GLOVES.value,
        O.GAUNTLETS_OF_DEXTERITY.value,
    )
    assert obj_shuffle_range(state, O.CLOAK_OF_PROTECTION) == (
        O.CLOAK_OF_PROTECTION.value,
        O.CLOAK_OF_DISPLACEMENT.value,
    )
    assert obj_shuffle_range(state, O.SPEED_BOOTS) == (
        O.SPEED_BOOTS.value,
        O.LEVITATION_BOOTS.value,
    )
    # a suit of armour falls through the switch and stays on its own
    # (the default at 275-276, re-checked at 315-316)
    assert obj_shuffle_range(state, O.PLATE_MAIL) == (
        O.PLATE_MAIL.value,
        O.PLATE_MAIL.value,
    )


def test_discovery_tracking():
    state = ObjTables(Rng(b"disco"))
    t = O.RIN_PROTECTION.value

    def class_disco(ocls):
        lo = state.bases[ocls]
        hi = state.bases[ocls + 1]
        return [state.disco[i] for i in range(lo, hi) if state.disco[i] is not None]

    # unknown, unencountered, but described (ring) -> not interesting
    assert not interesting_to_discover(state, t)
    assert discover_object(state, t, True, True)
    assert not discover_object(state, t, True, True)  # already recorded
    assert t in state.name_known and t in state.encountered
    # flat disco[]: the discovered otyp sits in the first free slot of
    # the class range, in discovery order (o_init.c 469-475)
    assert class_disco(ObjClass.RING) == [t]
    assert interesting_to_discover(state, t)
    # a second discovery in the same class goes into the next slot
    t2 = O.RIN_WARNING.value
    discover_object(state, t2, True, False)
    assert class_disco(ObjClass.RING) == [t, t2]
    # Encounter-only discovery: the whole disco[] block (463-493) is
    # entered by either half of the condition, so water does take the
    # first potion slot -- only oc_name_known is left alone.
    t3 = O.POT_WATER.value
    discover_object(state, t3, False, True)
    assert t3 in state.encountered and t3 not in state.name_known
    assert class_disco(ObjClass.POTION) == [t3]
    # ... and "encountered && described" is enough to be interesting
    # (536-539), the '*' rather than 'known' case.
    assert interesting_to_discover(state, t3)
    # purging a fully forgotten type shifts the rest forward
    state.name_known.discard(t)
    state.encountered.discard(t)
    undiscover_object(state, t)
    assert class_disco(ObjClass.RING) == [t2]


def test_generic_objects_cannot_be_discovered():
    # FIRST_OBJECT is LAST_GENERIC + 1 = 18 (objects.h 107-108), so the
    # guard at o_init.c 460 rejects STRANGE_OBJECT (0) and every generic
    # slot 1..17; observe_object has the same guard plus the
    # Hallucination check (447).
    state = ObjTables(Rng(b"gen"))
    assert not discover_object(state, O.GENERIC_WEAPON, True, True)
    assert not observe_object(state, O.STRANGE_OBJECT)


def test_uname_wins_in_typename():
    """C never replaces a name with a description: obj_typename()
    (objnam.c 281-292) says "potion of healing" once the type is known,
    appends " called slime" for the player's own name (xcalled, 288-289)
    and then the description in parentheses.  The port's flat helper
    returns just the most specific label, so the precedence pinned here
    is: description while unknown < real name once known < "called".  The
    Samurai bracket in disco_typename (o_init.c 665-687) rides on top of
    the first two."""
    state = ObjTables(Rng(b"name"))
    t = O.POT_HEALING.value
    # unknown: the current description (init shuffles the potion
    # descriptions, so pin the lookup, not a specific string)
    assert typename(state, t) == state.descr[t]
    discover_object(state, t, True, False)
    assert typename(state, t) == "healing"  # known: real name
    state.uname[t] = "slime"
    assert typename(state, t) == "slime"  # called: user name


def test_base_class_order():
    """init_objects (o_init.c 170-193) panics unless objects[] is in
    ascending oc_class order once the walk starts at MAXOCLASSES, and it
    derives every class range from that order.  The generic slots
    [1..17] are outside the walk (their oclass == i by construction,
    pinned by tests/test_objects.py::test_generic_slots)."""
    prev = -1
    seen = set()
    for i in range(MAXOCLASSES, NUM_OBJECTS):
        cls = int(OBJECTS[i].oclass)
        assert cls >= prev, i
        prev = cls
        seen.add(cls)
    # every real class owns at least one row, so the gap-filling loop
    # (203-208) has nothing to fill in 2..17
    assert seen == set(range(2, MAXOCLASSES))
