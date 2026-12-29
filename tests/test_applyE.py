"""PLAN-APPLY phase E pins: the rest of `doapply` (apply.c 4244-4416).

The arms land as message heads (the deep machinery -- Blindf_on /
use_whip / use_leash_core / magic_whistled / mstatusline /
do_blinding_ray / lifedrain / the unicorn-horn cure table /
do_play_instrument -- is named in core/apply.py's ledger rows).
The saddle and crystal-ball arms delegate to their live bodies.
"""

from core.apply import doapply
from core.events import MessageEvent
from core.objects import OBJECTS, O
from core.types import Item
from conftest import SeqRng, equip, make_hero, make_world


def _item(otyp, hero_id="player", **kw):
    return Item(
        id=f"it_{otyp}",
        otype=__import__("core.mkobj", fromlist=["coarse_otype"]).coarse_otype(
            int(otyp)
        ),
        name=f"item {otyp}",
        otyp=int(otyp),
        oclass=int(OBJECTS[int(otyp)].oclass),
        carrier=hero_id,
        **kw,
    )


def _texts(events):
    return [e.text for e in events if isinstance(e, MessageEvent)]


def test_phase_E_message_heads():
    """Each landed arm answers its C line and spends the turn."""
    cases = [
        (O.BULLWHIP, "You crack the bullwhip."),
        (O.GRAPPLING_HOOK, "You swing the grappling hook."),
        (O.MAGIC_WHISTLE, "You blow a strange, high-pitched humming noise."),
        (O.TIN_WHISTLE, "You blow a high-pitched humming noise."),
        (O.MIRROR, "You hold up the mirror."),
        (O.BELL, "You ring the bell."),
        (O.TOWEL, "You use the towel."),
        (O.FIGURINE, "You apply the figurine."),
        (O.UNICORN_HORN, "You apply the unicorn horn."),
        (O.WOODEN_FLUTE, "You play the instrument."),
        (O.HORN_OF_PLENTY, "You blow the horn of plenty."),
        (O.LAND_MINE, "You set the trap."),
        (O.FLINT, "You apply the stone."),
    ]
    for otyp, want in cases:
        hero = make_hero()
        item = _item(otyp)
        w = make_world(hero=hero, items=[item])
        equip(w, hero, item)
        events, spent = doapply(w, "player", item.id, 1, 0, SeqRng())
        assert spent is True, otyp
        assert _texts(events) == [want], otyp


def test_phase_E_blindfold_dons_and_blinds():
    """PLAN-EQUIPMENT phase B wave B2: the BLINDFOLD apply arm is the
    real Blindf_on (C apply.c 4244-4258) -- the don sets W_TOOL and
    blinds the hero; the phase-E "You put on the blindfold." head is
    replaced by the prinv line + the blindness transition."""
    hero = make_hero()
    item = _item(O.BLINDFOLD)
    w = make_world(hero=hero, items=[item])
    equip(w, hero, item)
    events, spent = doapply(w, "player", item.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["blindfold (being worn)", "You can't see any more."]


def test_phase_E_camera_spe_gate():
    """C 88-90: a camera with spe <= 0 answers `nothing_happens`."""
    hero = make_hero()
    cam = _item(O.EXPENSIVE_CAMERA, spe=0)
    w = make_world(hero=hero, items=[cam])
    equip(w, hero, cam)
    events, spent = doapply(w, "player", cam.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["Nothing happens."]
    cam.spe = 2
    events, spent = doapply(w, "player", cam.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You take a picture."]


def test_phase_E_leash_self_is_no_turn():
    """C 799-807: leashing yourself answers the quip, ECMD_OK."""
    hero = make_hero()
    leash = _item(O.LEASH)
    w = make_world(hero=hero, items=[leash])
    equip(w, hero, leash)
    events, spent = doapply(w, "player", leash.id, 0, 0, SeqRng())
    assert spent is False
    assert _texts(events) == ["Leash yourself?  Very funny..."]


def test_phase_E_stethoscope_self_and_direction():
    """C 380-381 / 386-389: self answers the heartbeat line; a
    direction answers the faint typing noise."""
    hero = make_hero()
    scope = _item(O.STETHOSCOPE)
    w = make_world(hero=hero, items=[scope])
    equip(w, hero, scope)
    events, spent = doapply(w, "player", scope.id, 0, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You listen to your own heartbeat."]
    events, spent = doapply(w, "player", scope.id, 1, 0, SeqRng())
    assert spent is True
    assert _texts(events) == ["You hear a faint typing noise."]


def test_phase_E_unknown_class_still_refuses():
    """The default arm's refusal survives phase E (a wand is not
    in the switch -- the WAND_CLASS head is a named row)."""
    hero = make_hero()
    # a dagger: not a pick/axe, not any landed arm
    dagger = _item(O.DAGGER)
    w = make_world(hero=hero, items=[dagger])
    equip(w, hero, dagger)
    events, spent = doapply(w, "player", dagger.id, 1, 0, SeqRng())
    assert spent is False
    assert _texts(events) == ["Sorry, I don't know how to use that."]
