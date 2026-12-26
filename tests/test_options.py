"""Wave 288: core/options.py -- the option table + rc parser
skeleton (src/options.c), and its three wired read-sites:

- pickup.c 527-529: allow_category's ParanoidAutoAll gate
  (core/invent.py);
- dothrow.c 511: dofire's flags.autoquiver gate (core/throw.py);
- botl.c 481-615: weapon_status / armor_status (core/botl.py).
"""

from core.botl import armor_status, weapon_status
from core.invent import MenuClasses, allow_category
from core.objects import OBJECTS, ObjClass, ObjType
from core.types import ObjectType
from core.objects_defs import W_ARM, W_ARMG
from core.options import (
    PARANOID_AUTOALL,
    PARANOID_PRAY,
    PARANOID_SWIM,
    PARANOID_TRAP,
    DEFAULT_PARANOIA_BITS,
    OptionsState,
    get_option,
    init_options,
    parse_config,
    parse_paranoia,
    paranoid,
    paranoid_autoall,
    set_option,
)
from core.types import Item
from conftest import equip, make_world


_COARSE = {
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.TOOL): ObjectType.TOOL,
}
_ids = iter(range(1, 10**6))


def _item(otyp: ObjType, name=None, quan: int = 1) -> Item:
    o = OBJECTS[otyp.value]
    return Item(
        id=f"it_{next(_ids)}",
        otype=_COARSE[int(o.oclass)],
        name=name if name is not None else o.name,
        otyp=otyp.value,
        oclass=int(o.oclass),
        quan=quan,
    )


def test_init_options_defaults():
    """C: init_options (options.c 7188): paranoia_bits is
    PRAY | SWIM | TRAP; the boolean defaults come from optlist.h
    (autoquiver Off, fireassist On, discover off)."""
    w = make_world()
    state = init_options(w)
    assert isinstance(state, OptionsState)
    assert state.paranoia_bits == (PARANOID_PRAY | PARANOID_SWIM | PARANOID_TRAP)
    assert state.paranoia_bits == DEFAULT_PARANOIA_BITS
    assert state.autoquiver is False
    assert state.fireassist is True
    assert state.discover is False
    assert w.autopickup is False  # opt_in, Off
    assert get_option(w, "autoquiver") is False
    assert get_option(w, "fireassist") is True
    assert get_option(w, "no-such-option") is None


def test_parse_paranoia_bare_resets_then_sets():
    """C 2953-2963: a bare value clears all bits first, then sets
    the named ones; '+foo' keeps the existing bits."""
    assert parse_paranoia("pray", 0xFFFF) == (PARANOID_PRAY, None)
    assert parse_paranoia("+pray", PARANOID_TRAP) == (
        PARANOID_TRAP | PARANOID_PRAY,
        None,
    )
    assert parse_paranoia("-pray", PARANOID_PRAY | PARANOID_TRAP) == (
        PARANOID_TRAP,
        None,
    )


def test_parse_paranoia_prefixes_and_whole_mask_words():
    """C 2965-3014: '!foo' and 'nofoo' negate a token; 'none'
    clears all (a no-op under + / -); 'all' sets every bit; the
    prefix match is case-insensitive and min-length gated."""
    assert parse_paranoia("!pray", 0) == (0, None)
    assert parse_paranoia("nopray", PARANOID_PRAY) == (0, None)
    assert parse_paranoia("none", 0xFFFF) == (0, None)
    assert parse_paranoia("+none", PARANOID_TRAP) == (PARANOID_TRAP, None)
    bits, err = parse_paranoia("all", 0)
    assert err is None and bits == -1  # C's ~0: every bit set
    assert parse_paranoia("p", 0) == (PARANOID_PRAY, None)  # min length 1
    assert parse_paranoia("pr", 0) == (PARANOID_PRAY, None)
    assert parse_paranoia("bogus", 0) == (0, "bogus")


def test_parse_config_booleans_and_paranoia():
    """C: parse_config -- OPTIONS=!name clears, OPTIONS=name sets,
    OPTIONS=paranoid_confirm:<value> runs the paranoia parse."""
    w = make_world()
    assert parse_config(w, "OPTIONS=autoquiver") == []
    assert get_option(w, "autoquiver") is True
    assert parse_config(w, "OPTIONS=!autoquiver") == []
    assert get_option(w, "autoquiver") is False
    assert parse_config(w, "OPTIONS=paranoid_confirm:pray trap") == []
    assert paranoid(w, PARANOID_PRAY) and paranoid(w, PARANOID_TRAP)
    assert not paranoid(w, PARANOID_SWIM)  # bare value reset it
    assert parse_config(w, "OPTIONS=paranoid_confirm:+swim") == []
    assert paranoid(w, PARANOID_SWIM)
    assert parse_config(w, "OPTIONS=unknown_name") == ["Unknown option 'unknown_name'"]
    assert parse_config(w, "OPTIONS=paranoid_confirm:") == [
        "paranoid_confirm requires a value; use 'none' to cancel all"
    ]
    assert parse_config(w, "OPTIONS=!paranoid_confirm:all") == [
        "!paranoid_confirm does not accept a value"
    ]


def test_set_and_get_option_roundtrip():
    w = make_world()
    assert set_option(w, "discover")
    assert get_option(w, "discover") is True
    assert set_option(w, "discover", False)
    assert get_option(w, "discover") is False
    assert not set_option(w, "no-such-option")
    assert set_option(w, "autopickup")
    assert w.autopickup is True


def test_allow_category_paranoid_autoall_gate():
    """pickup.c 527-529: with no menu filter active, allow_category
    answers exactly the ParanoidAutoAll bit."""
    w = make_world()
    sword = _item(ObjType.SHORT_SWORD)
    assert not allow_category(w, sword, MenuClasses())
    w.options = OptionsState(paranoia_bits=PARANOID_AUTOALL)
    assert paranoid_autoall(w)
    assert allow_category(w, sword, MenuClasses())


def test_dofire_autoquiver_off_keeps_the_quiver_empty():
    """dothrow.c 511: with flags.autoquiver off (the default), a
    bare `f` does NOT refill the quiver -- the C 538 refusal, even
    with matched ammo in the pack.  The mutation check: drop the
    gate and the refill runs (the "You ready" line appears)."""
    from core.objects import ObjType as _OT
    from core.throw import dofire
    from conftest import SeqRng

    w = make_world()
    equip(w, w.hero, _item(_OT.BOW), wield=True)
    equip(w, w.hero, _item(_OT.ARROW, quan=3))
    ev = dofire(w, "player", None, 1, 0, 0, SeqRng())
    texts = [e.text for e in ev if hasattr(e, "text")]
    assert "You have nothing appropriate for your quiver." in texts
    assert not any(t.startswith("You ready") for t in texts)


def test_weapon_status_no_weapon_and_gloves():
    """botl.c 486-491: no weapon is Empty-hnd with gloves, else
    Bare-hnds for a humanoid hero (conftest's hero carries
    MONS[PM_HUMAN])."""
    w = make_world()
    assert weapon_status(w) == "Bare-hnds"
    gloves = equip(w, w.hero, _item(ObjType.LEATHER_GLOVES, name="leather gloves"))
    gloves.owornmask = W_ARMG
    assert weapon_status(w) == "Empty-hnd"


def test_weapon_status_sword_and_bimanual():
    """botl.c 516-551: a sword reports 'sword'; a bimanual weapon
    gets the 2H- prefix and the first letter capitalised."""
    w = make_world()
    equip(w, w.hero, _item(ObjType.SHORT_SWORD), wield=True)
    assert weapon_status(w) == "Sword"
    w2 = make_world()
    equip(w2, w2.hero, _item(ObjType.TWO_HANDED_SWORD), wield=True)
    assert weapon_status(w2) == "2H-Sword"


def test_armor_status_naked_single_and_multi():
    """botl.c 559-599: naked with nothing worn; one piece spelled
    out; several pieces as the G/C/A/U/H/B/S letter code."""
    w = make_world()
    assert armor_status(w) == "Naked"
    equip(w, w.hero, _item(ObjType.LEATHER_GLOVES, name="leather gloves"))
    w.hero.inventory[-1].owornmask = W_ARMG
    assert armor_status(w) == "Gloves"
    equip(w, w.hero, _item(ObjType.CHAIN_MAIL, name="chain mail"))
    w.hero.inventory[-1].owornmask = W_ARM
    assert armor_status(w) == "GA"
