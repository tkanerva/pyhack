"""PLAN-ITEMS phase F wave F2 -- the engrave command.

Ground truth: src/engrave.c -- `doengrave` (961-1285), the `engrave`
occupation (1288-1515), the ctx helpers (545-931: `doengrave_ctx_init`
/ `doengrave_sfx_item_WAN` / `doengrave_sfx_item` /
`doengrave_ctx_verb`).

What must hold: the u_can_engrave gate, the getobj / getlin cancels,
the bare-finger and the stylus ladders (the marker's MARK + the ink
burn, the wand of digging's ENGRAVE + the charge burn, the blade's
dulling), the too-silly / too-large refusals, the add / overwrite
ladder (C's 'q' Never mind), the literate conduct, the mix-up
lottery, and the pure prompt helpers the front-ends ask with.
"""

from conftest import SeqRng, make_hero, make_world
from core.commands import EngraveCommand
from core.engrave import (
    BUFSZ,
    E_DUST,
    E_ENGRAVE,
    E_MARK,
    doengrave,
    engrave_add_question,
    engrave_prompt,
)
from core.events import MessageEvent
from core.invent import HANDS_SYM
from core.objects import ObjClass, ObjType
from core.occupation import run_occupation
from core.step import step
from core.types import Engraving, Item, TerrainType, you


def _world(items=(), **kw):
    return make_world(hero=make_hero(), items=list(items), **kw)


def _item(otyp, oclass, name, invlet="x", **kw):
    return Item(
        id=f"{name.replace(' ', '_')}_{invlet}",
        otype=oclass,
        name=name,
        otyp=otyp.value if hasattr(otyp, "value") else otyp,
        oclass=oclass.value if hasattr(oclass, "value") else oclass,
        invlet=invlet,
        carrier="player",
        **kw,
    )


def _marker(spe=96):
    return _item(ObjType.MAGIC_MARKER, ObjClass.TOOL, "magic marker", "m", spe=spe)


def _messages(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


# ------------------------------------------------------------
# the gates (C: doengrave 970-971, 983-987)
# ------------------------------------------------------------


def test_the_u_can_engrave_gate():
    """C 970-971: the u_can_engrave refusal (lava underfoot) --
    ECMD_FAIL, no turn, no draw."""
    w = _world()
    w.map.tiles[4][6].typ = TerrainType.LAVAPOOL
    events, spent = doengrave(w, "player", HANDS_SYM, "Elbereth", SeqRng())
    assert spent is False
    assert "can't write on the" in _messages(events)[0]


def test_the_getobj_cancel():
    """C 983-987: the getobj cancel (None) -- ECMD_CANCEL, no turn,
    no events."""
    w = _world()
    events, spent = doengrave(w, "player", None, "Elbereth", SeqRng())
    assert events == []
    assert spent is False


def test_the_unknown_stylus_is_a_noop():
    """The port's defensive guard: a stylus id that is not carried
    (C's getobj never answers one) is a silent no-op."""
    w = _world()
    events, spent = doengrave(w, "player", "nonexistent", "Elbereth", SeqRng())
    assert events == []
    assert spent is False


# ------------------------------------------------------------
# the bare finger (C: doengrave 989-994 + the DUST occupation)
# ------------------------------------------------------------


def test_the_bare_finger_engraves_dust():
    """C 989-994 + 1197-1206: the finger writes in DUST -- "You write
    in the dust with your fingertip." and the engrave occupation
    starts (C's set_occupation(engrave, "engraving", 0))."""
    w = _world()
    # the DUST mix-up lottery draws rn2(25) per character (C 1245);
    # preset misses (no character flips)
    events, spent = doengrave(
        w, "player", HANDS_SYM, "Elbereth", SeqRng(24, 24, 24, 24, 24, 24, 24, 24)
    )
    assert spent is True
    assert _messages(events) == ["You write in the dust with your fingertip."]
    assert w.occupation is not None
    assert w.occupation.text == "engraving"
    # the occupation writes the engraving on its first tick; C 1504's
    # "You finish ..." prints only when !firsttime, so a single-action
    # engraving prints no finish line
    events = run_occupation(w, SeqRng())
    assert _messages(events) == []
    ep = w.map.tile_at((6, 4)).engr
    assert ep is not None
    assert ep.text == "Elbereth"
    assert ep.type == E_DUST


def test_the_getlin_cancel_spends_a_turn():
    """C 1221-1231: an empty / None getlin answer is C's getlin
    cancel -- ECMD_TIME (a turn), "Never mind.", no engraving."""
    w = _world()
    events, spent = doengrave(w, "player", HANDS_SYM, None, SeqRng())
    assert spent is True
    # C's order: the verb line (1197-1206) prints BEFORE the getlin
    # (1209), so a getlin cancel prints both
    assert _messages(events) == [
        "You write in the dust with your fingertip.",
        "Never mind.",
    ]
    assert w.occupation is None
    assert w.map.tile_at((6, 4)).engr is None


# ------------------------------------------------------------
# the stylus ladders (C: doengrave_sfx_item 746-898)
# ------------------------------------------------------------


def test_the_marker_engraves_mark_and_burns_ink():
    """C 850-855 + 1416-1431: the magic marker writes MARK and the
    occupation burns its ink (ink_cost = max(rate / 2, 1) = 5 for the
    first action; "Your marker dries out." when spe hits 0)."""
    w = _world(items=[_marker(spe=6)])
    events, spent = doengrave(w, "player", "magic_marker_m", "hi", SeqRng())
    assert spent is True
    assert _messages(events) == ["You scribble on the floor with magic marker."]
    # the occupation: rate = min(10, 6*2) = 10; ink_cost = 5; spe 6 -> 1
    run_occupation(w, SeqRng())
    assert w.items["magic_marker_m"].spe == 1
    ep = w.map.tile_at((6, 4)).engr
    assert ep is not None
    assert ep.type == E_MARK


def test_the_wand_of_digging_engraves_and_burns_a_charge():
    """C 690-711 + 797-823: the wand of digging writes ENGRAVE, the
    "Gravel flies up from the floor." post text rides the command, and
    zappable spends one charge (spe 3 -> 2)."""
    wand = _item(ObjType.WAN_DIGGING, ObjClass.WAND, "wand of digging", "w", spe=3)
    w = _world(items=[wand])
    w.obj_tables.name_known.add(ObjType.WAN_DIGGING.value)
    events, spent = doengrave(w, "player", "wand_of_digging_w", "Elbereth", SeqRng())
    assert spent is True
    assert _messages(events) == [
        "You engrave in the floor with wand of digging.",
        "Gravel flies up from the floor.",
    ]
    assert w.items["wand_of_digging_w"].spe == 2
    run_occupation(w, SeqRng())
    ep = w.map.tile_at((6, 4)).engr
    assert ep is not None
    assert ep.type == E_ENGRAVE


def test_the_dagger_carves_and_dulls():
    """C 825-840 + 1361-1404: a blade writes ENGRAVE and the
    occupation dulls it (-1 spe on the 1st action, "Your dagger gets
    dull." on the first tick)."""
    dagger = _item(ObjType.DAGGER, ObjClass.WEAPON, "dagger", "d", spe=2)
    w = _world(items=[dagger])
    events, spent = doengrave(w, "player", "dagger_d", "Elbereth", SeqRng())
    assert spent is True
    assert _messages(events) == ["You engrave in the floor with dagger."]
    # rate 1 (the slow carving method): "Elbereth" is 8 actions; the
    # dull line rides the first tick, the "You finish engraving." line
    # the 8th (C 1504's !firsttime arm)
    first = run_occupation(w, SeqRng())
    assert _messages(first) == ["Your dagger gets dull."]
    for _ in range(6):
        run_occupation(w, SeqRng())
    last = run_occupation(w, SeqRng())
    assert _messages(last) == ["You finish engraving."]
    # spe 2 dulls to -2 over the 8 actions (the -1 per 2 characters);
    # it never reaches C's <= -3 truncate arm
    assert w.items["dagger_d"].spe == -2
    ep = w.map.tile_at((6, 4)).engr
    assert ep is not None
    assert ep.type == E_ENGRAVE
    assert ep.text == "Elbereth"


def test_the_diamond_carves():
    """C 757-765: a hard gem (oc_tough) writes ENGRAVE."""
    diamond = _item(ObjType.DIAMOND, ObjClass.GEM, "diamond", "g")
    w = _world(items=[diamond])
    events, spent = doengrave(w, "player", "diamond_g", "Elbereth", SeqRng())
    assert spent is True
    assert _messages(events) == ["You engrave in the floor with diamond."]
    run_occupation(w, SeqRng())
    assert w.map.tile_at((6, 4)).engr.type == E_ENGRAVE


def test_the_food_refusal():
    """C 780-786: food is too silly -- "Your food ration would get too
    dirty." and ptext FALSE -> the early exit (ECMD_TIME)."""
    food = _item(ObjType.FOOD_RATION, ObjClass.FOOD, "food ration", "f")
    w = _world(items=[food])
    events, spent = doengrave(w, "player", "food_ration_f", "Elbereth", SeqRng())
    assert spent is True
    assert _messages(events) == [
        "Your food ration would get too dirty.",
    ]
    assert w.occupation is None


def test_the_too_large_refusal():
    """C 771-778: a boulder is too large -- "You can't engrave with
    such a large object." and ptext FALSE -> ECMD_TIME."""
    boulder = _item(ObjType.BOULDER, ObjClass.ARMOR, "boulder", "b")
    w = _world(items=[boulder])
    events, spent = doengrave(w, "player", "boulder_b", "Elbereth", SeqRng())
    assert spent is True
    assert _messages(events) == ["You can't engrave with such a large object!"]
    assert w.occupation is None


# ------------------------------------------------------------
# the add / overwrite ladder (C: doengrave 1132-1190)
# ------------------------------------------------------------


def test_the_never_mind_cancel():
    """C 1142-1148: C's 'q' at "Do you want to add to the current
    engraving?" -- Never mind, ECMD_OK (no turn), nothing written."""
    w = _world()
    w.map.tile_at((6, 4)).engr = Engraving(text="Elbereth", type=E_DUST)
    events, spent = doengrave(w, "player", HANDS_SYM, "grom", SeqRng(), confirm=None)
    assert spent is False
    assert _messages(events) == ["Never mind."]
    assert w.map.tile_at((6, 4)).engr.text == "Elbereth"


def test_the_overwrite_wipes_a_dust():
    """C 1150-1165: 'n' over a DUST engraving -- "You wipe out the
    message that was written in the dust here." and the old engraving
    goes (the new one lands via the occupation)."""
    w = _world()
    w.map.tile_at((6, 4)).engr = Engraving(text="Elbereth", type=E_DUST)
    events, spent = doengrave(
        w, "player", HANDS_SYM, "grom", SeqRng(24, 24, 24, 24), confirm=False
    )
    assert spent is True
    assert _messages(events) == [
        "You wipe out the message that was written in the dust here.",
        "You write in the dust with your fingertip.",
    ]
    assert w.map.tile_at((6, 4)).engr is None
    run_occupation(w, SeqRng())
    assert w.map.tile_at((6, 4)).engr.text == "grom"


def test_the_cannot_wipe_out_arm():
    """C 1170-1178: a DUST stylus over an ENGRAVE engraving -- "You
    cannot wipe out the message that is engraved in the floor here."
    (ECMD_TIME), nothing written."""
    w = _world()
    w.map.tile_at((6, 4)).engr = Engraving(text="Elbereth", type=E_ENGRAVE)
    events, spent = doengrave(w, "player", HANDS_SYM, "grom", SeqRng())
    assert spent is True
    assert _messages(events) == [
        "You cannot wipe out the message that is engraved in the floor here.",
    ]
    assert w.map.tile_at((6, 4)).engr.text == "Elbereth"


# ------------------------------------------------------------
# the review-fix wave (PLAN-REVIEW-FIX.md) -- findings 1-3 pins
# ------------------------------------------------------------


def _towel(spe=1):
    return _item(ObjType.TOWEL, ObjClass.TOOL, "towel", "t", spe=spe)


def test_the_blind_towel_wipes_the_dust_engraving():
    """PLAN-REVIEW-FIX finding 1 (C 856-870): a BLIND hero's wet
    towel over a DUST engraving -- the "gets dusty." line prints AND
    ``de->dengr = TRUE`` is unconditional (outside the !Blind test),
    so the engraving is wiped (the C 1080 dengr arm)."""
    w = _world(items=[_towel(spe=1)])
    w.hero.blind = 5
    w.map.tile_at((6, 4)).engr = Engraving(text="Elbereth", type=E_DUST)
    events, spent = doengrave(w, "player", "towel_t", "grom", SeqRng())
    assert spent is True
    msgs = _messages(events)
    assert msgs[0].endswith("dusty.")
    assert "You wipe out the message here." not in msgs
    assert w.map.tile_at((6, 4)).engr is None
    # the wet towel dried out (is_wet_towel -> dry_a_towel(-1))
    assert w.items["towel_t"].spe == 0


def test_the_sighted_towel_wipes_the_dust_engraving():
    """PLAN-REVIEW-FIX finding 1, the regression side (C 865-870):
    the sighted arm keeps "You wipe out the message here." + the
    deletion (ptext FALSE -> the early exit, ECMD_TIME)."""
    w = _world(items=[_towel(spe=1)])
    w.map.tile_at((6, 4)).engr = Engraving(text="Elbereth", type=E_DUST)
    events, spent = doengrave(w, "player", "towel_t", "grom", SeqRng())
    assert spent is True
    assert _messages(events) == ["You wipe out the message here."]
    assert w.map.tile_at((6, 4)).engr is None
    assert w.occupation is None


def test_the_wrest_line_rides_the_last_charge():
    """PLAN-REVIEW-FIX finding 2 (C zap.c 2532-2533): a spe==0 wand
    that wrestles (rn2(121) == 0) prints "You wrest one last charge
    from the worn-out wand." BEFORE the engraving work, spends the
    charge (spe -> -1), and the C 1109 wand-to-dust arm fires
    (zapwand + spe < 0): the wand turns to dust and is used up."""
    wand = _item(ObjType.WAN_DIGGING, ObjClass.WAND, "wand of digging", "w", spe=0)
    w = _world(items=[wand])
    w.obj_tables.name_known.add(ObjType.WAN_DIGGING.value)
    events, spent = doengrave(w, "player", "wand_of_digging_w", "hi", SeqRng(0))
    assert spent is True
    msgs = _messages(events)
    assert msgs[0] == "You wrest one last charge from the worn-out wand."
    assert msgs[-1] == (
        "You are not going to get anywhere trying to write in the dust "
        "with your dust."
    )
    # spe 0 -> -1, the C 1109 arm used the wand up
    assert "wand_of_digging_w" not in w.items
    assert w.occupation is None


def test_the_failed_wrest_wears_out_the_wand():
    """PLAN-REVIEW-FIX finding 2, the failure side (C zap.c 2530:
    rn2(121) != 0 refuses; C 820: "The wand is too worn out to
    engrave."): no wrest line, spe unchanged."""
    wand = _item(ObjType.WAN_DIGGING, ObjClass.WAND, "wand of digging", "w", spe=0)
    w = _world(items=[wand])
    w.obj_tables.name_known.add(ObjType.WAN_DIGGING.value)
    events, spent = doengrave(w, "player", "wand_of_digging_w", "hi", SeqRng(1))
    assert spent is True
    assert _messages(events) == ["The wand is too worn out to engrave."]
    assert w.items["wand_of_digging_w"].spe == 0
    assert w.occupation is None


def test_the_append_room_guard_refuses_at_bufsz():
    """PLAN-REVIEW-FIX finding 3 (C 1184-1189): a 'y' append over an
    existing engraving of BUFSZ - 1 (255) chars -- "There is no room
    to add anything else here." (ECMD_TIME), no occupation, the old
    engraving untouched."""
    assert BUFSZ == 256
    w = _world()
    w.map.tile_at((6, 4)).engr = Engraving(text="x" * (BUFSZ - 1), type=E_DUST)
    events, spent = doengrave(
        w, "player", HANDS_SYM, "grom", SeqRng(24, 24, 24, 24), confirm=True
    )
    assert spent is True
    assert _messages(events) == ["There is no room to add anything else here."]
    assert w.occupation is None
    assert w.map.tile_at((6, 4)).engr.text == "x" * (BUFSZ - 1)


def test_the_append_room_guard_allows_254_chars():
    """PLAN-REVIEW-FIX finding 3, the boundary side: a 254-char
    engraving still appends (the ladder guard is >= BUFSZ - 1) and
    a single char lands whole (the occupation's space_left at 254
    is exactly BUFSZ - 254 - 1 = 1)."""
    w = _world()
    w.map.tile_at((6, 4)).engr = Engraving(text="x" * (BUFSZ - 2), type=E_DUST)
    events, spent = doengrave(w, "player", HANDS_SYM, "g", SeqRng(24), confirm=True)
    assert spent is True
    assert _messages(events) == [
        "You add to the writing in the dust with your fingertip."
    ]
    assert w.occupation is not None
    run_occupation(w, SeqRng())
    assert w.map.tile_at((6, 4)).engr.text == "x" * (BUFSZ - 2) + "g"


def test_the_occupation_runs_out_of_room_at_bufsz():
    """PLAN-REVIEW-FIX finding 3, the occupation side (C 1463-1468):
    space_left is BUFSZ - len(buf) - 1, so appending to a 250-char
    engraving hits "You run out of room to write." at the 255
    boundary and truncates the new text."""
    w = _world()
    w.map.tile_at((6, 4)).engr = Engraving(text="x" * 250, type=E_DUST)
    events, spent = doengrave(
        w, "player", HANDS_SYM, "grommm", SeqRng(24, 24, 24, 24, 24, 24), confirm=True
    )
    assert spent is True
    occ = run_occupation(w, SeqRng())
    msgs = _messages(occ)
    assert "You run out of room to write." in msgs
    assert 'You are only able to write "gromm".' in msgs
    ep = w.map.tile_at((6, 4)).engr
    assert ep is not None
    assert len(ep.text) == BUFSZ - 1
    assert ep.text == "x" * 250 + "gromm"


def test_the_blind_towel_wipes_the_mark_engraving():
    """PLAN-REVIEW-FIX finding 1, the MARK member (C 861-862): the
    (DUST, ENGR_BLOOD, MARK) set wipes blind too -- a MARK engraving
    underfoot goes, the towel's "gets dusty." line prints."""
    w = _world(items=[_towel(spe=0)])
    w.hero.blind = 5
    w.map.tile_at((6, 4)).engr = Engraving(text="hi", type=E_MARK)
    events, spent = doengrave(w, "player", "towel_t", "grom", SeqRng())
    assert spent is True
    assert _messages(events)[0].endswith("dusty.")
    assert w.map.tile_at((6, 4)).engr is None


# ------------------------------------------------------------
# the conduct + the lottery (C: doengrave 1235-1250)
# ------------------------------------------------------------


def test_the_literate_conduct():
    """C 1235-1238: the first non-'x' engraving logs the literate
    conduct line."""
    w = _world()
    doengrave(
        w, "player", HANDS_SYM, "Elbereth", SeqRng(24, 24, 24, 24, 24, 24, 24, 24)
    )
    assert w.conduct_log == ['became literate by engraving "Elbereth"']
    assert you(w.hero).uconduct.literate == 1


def test_the_x_signature_is_not_literate():
    """C 1235: a single 'x' is the illiterate signature -- no conduct
    line."""
    w = _world()
    doengrave(w, "player", HANDS_SYM, "x", SeqRng(24))
    # C 1235-1238: a single 'x' is the illiterate signature -- the
    # conduct counter is NOT even incremented (the ++ rides the if)
    assert w.conduct_log == []
    assert you(w.hero).uconduct.literate == 0


def test_the_blind_mixup_lottery():
    """C 1242-1250: a blind hero's engraving is mixed up (rn2(11) per
    character); the pin presets the dice so every character flips."""
    w = _world()
    w.hero.blind = 5
    # C's lottery draws per non-space char, short-circuiting: for a
    # DUST engraving the rn2(25) arm is drawn first (a MISS: 24), then
    # the Blind rn2(11) arm (a HIT: 0), then rnd(94) for the new
    # character -- 3 draws per character, 6 for "ab"
    rng = SeqRng(24, 0, 40, 24, 0, 41)
    doengrave(w, "player", HANDS_SYM, "ab", rng)
    # the occupation writes the mixed text; 'a'/'b' -> chr(32 + rnd(94))
    run_occupation(w, SeqRng())
    ep = w.map.tile_at((6, 4)).engr
    assert ep is not None
    # rnd(94) = 40 / 41 -> chr(72) 'H' / chr(73) 'I'
    assert ep.text == "HI"
    assert all(33 <= ord(ch) <= 126 for ch in ep.text)


# ------------------------------------------------------------
# the pure prompt helpers (the front-ends ask with these)
# ------------------------------------------------------------


def test_the_engrave_prompt_ladder():
    """C 1209-1211: the getlin query per stylus type -- the finger
    writes in dust, the marker scribbles, the wand of digging
    engraves."""
    w = _world(
        items=[
            _marker(),
            _item(ObjType.WAN_DIGGING, ObjClass.WAND, "wand of digging", "w", spe=3),
        ]
    )
    assert engrave_prompt(w, "player", HANDS_SYM) == (
        "What do you want to write in the dust here?"
    )
    assert engrave_prompt(w, "player", "magic_marker_m") == (
        "What do you want to scribble on the floor here?"
    )
    assert engrave_prompt(w, "player", "wand_of_digging_w") == (
        "What do you want to engrave in the floor here?"
    )
    # no stylus: C's getobj cancel -- no prompt
    assert engrave_prompt(w, "player", None) is None


def test_the_add_question_gate():
    """C 1136-1148: the yn is asked only over a same-type engraving
    (and never over a HEADSTONE)."""
    w = _world(items=[_marker()])
    # no engraving underfoot: no question
    assert engrave_add_question(w, "player", "magic_marker_m") is None
    # a MARK engraving underfoot + a marker: the question
    w.map.tile_at((6, 4)).engr = Engraving(text="hi", type=E_MARK)
    assert engrave_add_question(w, "player", "magic_marker_m") == (
        "Do you want to add to the current engraving?"
    )
    # a HEADSTONE: C's no-choice arm -- no question
    w.map.tile_at((6, 4)).engr = Engraving(text="RIP", type=6)
    assert engrave_add_question(w, "player", "magic_marker_m") is None


# ------------------------------------------------------------
# the step wiring (C: the 'E' key)
# ------------------------------------------------------------


def test_the_step_arm_spends_the_turn():
    """The EngraveCommand arm of core.step: the command spends a turn
    (C's ECMD_TIME) and starts the occupation; the next step ticks
    it (the eat / dig pattern)."""
    w = _world()
    events = step(
        w,
        EngraveCommand(stylus_id=HANDS_SYM, text="Elbereth"),
        SeqRng(24, 24, 24, 24, 24, 24, 24, 24),
    )
    assert _messages(events) == ["You write in the dust with your fingertip."]
    assert w.occupation is not None
    # the next step ticks the occupation (the command is dropped);
    # C 1504's finish line needs !firsttime, so a single-action
    # engraving prints none
    from core.commands import WaitCommand

    events = step(w, WaitCommand(), SeqRng())
    assert _messages(events) == []
    assert w.map.tile_at((6, 4)).engr.text == "Elbereth"
