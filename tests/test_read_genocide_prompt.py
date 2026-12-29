"""PLAN-ITEMS phase E wave E1 pins: the genocide prompt -- the
getlin ladder of ``do_genocide`` (read.c 2827-3017) and the blessed
class prompt of ``do_class_genocide`` (read.c 2639-2821), over the
new ``name_to_monclass`` (mondata.c 1090-1176).

C ground truth: src/read.c, src/mondata.c, include/defsym.h.
The front-end asks the prompt (scrolls.genocide_prompt + the TEXT
question); the core answers one pass of the ladder per typed line.
"""

from core.events import DeathEvent, MessageEvent
from core.mondata import name_to_monclass
from core.monst import MONS
from core.monst_defs import G_GENOD, PM_HUMAN, S_DEMON, S_KOBOLD
from core.scrolls import (
    CLASS_GENOCIDE_PROMPT,
    GENOCIDE_PROMPT,
    REALLY,
    do_class_genocide,
    do_genocide,
    genocide_prompt,
    read_scroll,
)
from core.types import Item, ObjectType, ScrollType
from conftest import SeqRng, make_world


def _texts(ev):
    return [e.text for e in ev if isinstance(e, MessageEvent)]


def _scroll(blessed=False, cursed=False):
    it = Item(
        id="scr_g",
        otype=ObjectType.SCROLL,
        name="genocide",
        blessed=blessed,
        cursed=cursed,
        scroll_type=ScrollType.GENOCIDE,
        carrier="player",
    )
    return it


def _add(world, scroll):
    world.items[scroll.id] = scroll
    world.hero.inventory.append(scroll)
    return scroll


# ------------------------------------------------------------
# name_to_monclass (mondata.c 1090-1176)
# ------------------------------------------------------------


def test_name_to_monclass_single_letters():
    """C 1128-1139: single letters go through def_char_to_monclass,
    with ']' -> mimic (S_MIMIC_DEF collapses), '~' -> worm with the
    long-worm mndx, and 'I' -> S_invisible."""
    assert name_to_monclass("k") == (S_KOBOLD, -1)
    assert name_to_monclass("]") == (13, -1)  # S_MIMIC
    assert name_to_monclass("~") == (23, 114)  # S_WORM, PM_LONG_WORM
    assert name_to_monclass("I") == (35, -1)  # S_invisible
    assert name_to_monclass("?") == (0, -1)  # no sym


def test_name_to_monclass_words():
    """C 1140-1175: 'long' alone is rejected (the long-worm-tail
    guard), the falsematch words are rejected, the truematch table
    answers 'demon' / 'devil' as the class and 'long worm' as the
    specific monster, and the def_monsyms explain scan answers by
    word boundary ('dragon', 'giant ant' singularises first)."""
    assert name_to_monclass("long") == (0, -1)
    assert name_to_monclass("or") == (0, -1)
    assert name_to_monclass("demon") == (S_DEMON, -1)
    assert name_to_monclass("devil") == (S_DEMON, -1)
    assert name_to_monclass("long worm") == (23, 114)
    assert name_to_monclass("dragon") == (30, -1)
    assert name_to_monclass("giant ants")[0] == 1  # ant class
    assert name_to_monclass("kobold")[0] == S_KOBOLD
    assert name_to_monclass("zorkmid") == (0, -1)
    assert name_to_monclass("") == (0, -1)


# ------------------------------------------------------------
# do_genocide (read.c 2827-3017)
# ------------------------------------------------------------


def test_do_genocide_wipes_a_named_species():
    """C 2965-2967: a named G_GENO species is marked G_GENOD and
    'Wiped out all %s.' prints with the plural."""
    w = make_world()
    scr = _scroll()
    ev = do_genocide(w, w.hero, scr, SeqRng(), REALLY, "giant ant")
    assert _texts(ev) == ["Wiped out all giant ants."]
    from core.monst_defs import PM_GIANT_ANT

    assert w.mon_state.mvitals[PM_GIANT_ANT].mvflags & G_GENOD


def test_do_genocide_unknown_and_already_genocided():
    """C 2892-2896: an unknown name and an already-genocided species
    answer 'Such creatures do not / no longer exist in this world.'"""
    w = make_world()
    scr = _scroll()
    assert _texts(do_genocide(w, w.hero, scr, SeqRng(), REALLY, "zorkmid")) == [
        "Such creatures do not exist in this world."
    ]
    assert _texts(do_genocide(w, w.hero, scr, SeqRng(), REALLY, "giant ant")) == [
        "Wiped out all giant ants."
    ]
    assert _texts(do_genocide(w, w.hero, scr, SeqRng(), REALLY, "giant ant")) == [
        "Such creatures no longer exist in this world."
    ]


def test_do_genocide_none_and_help_answer_silently():
    """C 2874-2882 / 2884-2888: 'none' declines (the livelog is a
    named skip, no line) and '?' runs the '#genocided' listing (a
    named skip, no line)."""
    w = make_world()
    scr = _scroll()
    assert do_genocide(w, w.hero, scr, SeqRng(), REALLY, "none") == []
    assert do_genocide(w, w.hero, scr, SeqRng(), REALLY, "'none'") == []
    assert do_genocide(w, w.hero, scr, SeqRng(), REALLY, "?") == []
    assert do_genocide(w, w.hero, scr, SeqRng(), REALLY, "'?'") == []


def test_do_genocide_own_race_kills_the_hero():
    """C 2905-2908 + 2978-2990: the pick IS the hero's own race
    (human -- G_NOGEN in the table, so the own-species check must
    precede the !G_GENO divine refusal, C's own order), uhp = -1
    through the DeathEvent with the 'scroll of genocide' killer."""
    w = make_world()
    scr = _scroll()
    ev = do_genocide(w, w.hero, scr, SeqRng(), REALLY, "human")
    assert _texts(ev) == ["Wiped out all humans."]
    deaths = [e for e in ev if isinstance(e, DeathEvent)]
    assert [(d.target, d.by) for d in deaths] == [("player", "scroll of genocide")]
    assert w.hero.hp == -1 and not w.hero.alive
    assert w.mon_state.mvitals[PM_HUMAN].mvflags & G_GENOD


def test_do_genocide_non_genocidable_refused():
    """C 2914-2928: a species without G_GENO (the medusa row) is
    refused with the divine pronouncement line (the voice / Deaf
    half is a named skip)."""
    from core.monst import PM_NAMES
    from core.monst_defs import G_GENO

    w = make_world()
    scr = _scroll()
    medusa = MONS[PM_NAMES.index("Medusa")]
    assert medusa is not None and not (medusa.geno & G_GENO)
    assert _texts(do_genocide(w, w.hero, scr, SeqRng(), REALLY, "Medusa")) == [
        "No, mortal!  That will not be done."
    ]


def test_do_genocide_cursed_sends_in():
    """C 2878 + 2996-3016: a cursed read takes one free rndmonst()
    pass on a 'none' answer, then sends rn1(3, 4) makemons at the
    hero's feet; the marking rides after the summon."""
    from core.makemon import rndmonst

    class _PickRng:
        """All-zero C-shaped stream (test_scroll.py's precedent): rn2
        answers 0, rnd / rn1 / d / randint ride the same stream."""

        def _draw(self, x):
            return 0 % x if x else 0

        def rn2(self, x):
            return self._draw(x)

        def rnd(self, x):
            return self._draw(x) + 1

        def rn1(self, x, y):
            return self._draw(x) + y

        def d(self, n, x):
            return n + sum(self._draw(x) for _ in range(n))

        def randint(self, a, b):
            return a + self._draw(b - a + 1)

        def choice(self, seq):
            return seq[0]

    w = make_world()
    cand = rndmonst(w, _PickRng())
    assert cand is not None
    scr = _scroll(cursed=True)
    ev = do_genocide(w, w.hero, scr, _PickRng(), 0, "none")
    assert _texts(ev) == [f"Sent in some {cand.pmnames[2]}s."]
    assert w.mon_state.mvitals[cand.pmidx].mvflags & G_GENOD
    assert sum(1 for a in w.actors.values() if a.alive) >= 2


# ------------------------------------------------------------
# do_class_genocide (read.c 2639-2821)
# ------------------------------------------------------------


def test_do_class_genocide_wipes_the_class():
    """C 2725-2752: every G_GENO species of the class is marked and
    one 'Wiped out all %s.' prints per species (the kobolds)."""
    w = make_world()
    scr = _scroll(blessed=True)
    ev = do_class_genocide(w, w.hero, scr, SeqRng(), "k")
    assert _texts(ev) == [
        "Wiped out all kobolds.",
        "Wiped out all large kobolds.",
        "Wiped out all kobold leaders.",
        "Wiped out all kobold shamans.",
    ]
    assert w.hero.alive


def test_do_class_genocide_again_answers_already_nonexistent():
    """C 2702-2703: re-genociding a class with nothing left answers
    'All such monsters are already nonexistent.'"""
    w = make_world()
    scr = _scroll(blessed=True)
    do_class_genocide(w, w.hero, scr, SeqRng(), "k")
    assert _texts(do_class_genocide(w, w.hero, scr, SeqRng(), "k")) == [
        "All such monsters are already nonexistent."
    ]


def test_do_class_genocide_own_race_class_kills_the_hero():
    """C 2771-2780: the class '@' contains the hero's own race
    (human); the sweep wipes the class and the own species kills
    the hero through the DeathEvent (scroll of genocide)."""
    w = make_world()
    scr = _scroll(blessed=True)
    ev = do_class_genocide(w, w.hero, scr, SeqRng(), "@")
    assert "Wiped out all humans." in _texts(ev)
    deaths = [e for e in ev if isinstance(e, DeathEvent)]
    assert [(d.target, d.by) for d in deaths] == [("player", "scroll of genocide")]
    assert w.hero.hp == -1 and not w.hero.alive


def test_do_class_genocide_unknown_and_invisible():
    """C 2719-2721 / 2704-2705: an unknown answer answers 'That
    response / symbol does not represent any monster.' (the length
    picks the word) and the 'I' class is refused as not permitted."""
    w = make_world()
    scr = _scroll(blessed=True)
    assert _texts(do_class_genocide(w, w.hero, scr, SeqRng(), "zzz")) == [
        "That response does not represent any monster."
    ]
    assert _texts(do_class_genocide(w, w.hero, scr, SeqRng(), "?")) == []
    assert _texts(do_class_genocide(w, w.hero, scr, SeqRng(), "I")) == [
        "You aren't permitted to genocide such monsters."
    ]


# ------------------------------------------------------------
# the prompt gate + the answer channel
# ------------------------------------------------------------


def test_genocide_prompt_names_the_right_prompt():
    """C 2652 (blessed class) / 2855 (species)."""
    w = make_world()
    assert genocide_prompt(w, _scroll()) == GENOCIDE_PROMPT
    assert genocide_prompt(w, _scroll(blessed=True)) == CLASS_GENOCIDE_PROMPT
    assert genocide_prompt(w, _scroll(cursed=True)) == GENOCIDE_PROMPT


def test_read_with_answer_runs_the_prompt_ladder():
    """The front-end's answer rides ReadCommand.answer -> doread ->
    seffects -> _seffect_genocide; a named answer wipes that
    species, not the band-scan first pick."""
    w = make_world()
    scr = _add(w, _scroll())
    scr.otyp = 1  # un-discovered, so the C 1732 disclosure line prints
    ev = read_scroll(w, "player", scr.id, SeqRng(), None, "giant ant")
    assert _texts(ev) == [
        "As you read the scroll, it disappears.",
        "You have found a scroll of genocide!",
        "Wiped out all giant ants.",
    ]
    from core.monst_defs import PM_GIANT_ANT

    assert w.mon_state.mvitals[PM_GIANT_ANT].mvflags & G_GENOD
