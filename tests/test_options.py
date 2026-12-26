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
from core.objects_defs import (
    W_AMUL,
    W_ARM,
    W_ARMC,
    W_ARMF,
    W_ARMH,
    W_ARMG,
    W_ARMS,
    W_ARMU,
    W_RINGL,
    W_RINGR,
    W_SWAPWEP,
)
from core.options import (
    PARANOID_AUTOALL,
    PARANOID_BREAKWAND,
    PARANOID_CONFIRM,
    PARANOID_EATING,
    PARANOID_HIT,
    PARANOID_PRAY,
    PARANOID_REMOVE,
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
from core.types import Item, you
from conftest import equip, make_hero, make_world

_COARSE = {
    int(ObjClass.WEAPON): ObjectType.WEAPON,
    int(ObjClass.ARMOR): ObjectType.ARMOR,
    int(ObjClass.RING): ObjectType.RING,
    int(ObjClass.AMULET): ObjectType.AMULET,
    int(ObjClass.TOOL): ObjectType.TOOL,
    int(ObjClass.FOOD): ObjectType.FOOD,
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


def _wear(w, otyp: ObjType, mask: int) -> Item:
    """Carry `otyp` and put it in the worn slot `mask`."""
    item = equip(w, w.hero, _item(otyp))
    item.owornmask = mask
    return item


def test_init_options_pickup_thrown_and_stolen_default_on():
    """optlist.h 586-591: pickup_stolen / pickup_thrown are `opt_out`
    rows, whose initval is On -- initoptions copies initval into the
    addr (options.c 7186-7189).  The two are the ONLY wired booleans
    whose default is On besides fireassist."""
    w = make_world()
    state = init_options(w)
    assert state.pickup_thrown is True
    assert state.pickup_stolen is True
    assert get_option(w, "pickup_thrown") is True
    assert get_option(w, "pickup_stolen") is True
    assert set_option(w, "pickup_thrown", False)
    assert get_option(w, "pickup_thrown") is False
    assert get_option(w, "pickup_stolen") is True  # the two are separate


def test_weapon_status_joust_aklys_and_the_skill_shortenings():
    """botl.c 507-541: a mounted lance is "joust"; an aklys keeps its
    own name; the four skill shortenings (staff / mrng-star / pole /
    unihorn) and the cream pie's "food" -> "pie" fix."""
    # the mounted lance (507-509); unmounted it is just its skill name
    w = make_world()
    equip(w, w.hero, _item(ObjType.LANCE), wield=True)
    assert weapon_status(w) == "Lance"
    you(w.hero).usteed = "steed_0"
    assert weapon_status(w) == "Joust"
    # aklys (510-515)
    w = make_world()
    equip(w, w.hero, _item(ObjType.AKLYS), wield=True)
    assert weapon_status(w) == "Aklys"
    # the four shortenings (522-534); three of the four are bimanual
    # (objects.h's `bi` field: quarterstaff, halberd, unicorn horn), so
    # they take C's 2H- prefix as well (544-546)
    for otyp, expected in (
        (ObjType.QUARTERSTAFF, "2H-Staff"),
        (ObjType.MORNING_STAR, "Mrng-star"),
        (ObjType.HALBERD, "2H-Pole"),
        (ObjType.UNICORN_HORN, "2H-Unihorn"),
    ):
        w = make_world()
        equip(w, w.hero, _item(otyp), wield=True)
        assert weapon_status(w) == expected, otyp.name
    # the cream pie's "food" -> "pie" fix (538-539)
    w = make_world()
    equip(w, w.hero, _item(ObjType.CREAM_PIE), wield=True)
    assert weapon_status(w) == "Pie"


def test_weapon_status_dual_wielding_and_dual_joust():
    """botl.c 492-499: two-weapon combat is "Dual-weps", and
    "Dual+joust" when mounted with a lance in EITHER hand (the swap
    weapon counts: ``weapon_type(uswapwep) == P_LANCE``)."""
    w = make_world()
    equip(w, w.hero, _item(ObjType.SHORT_SWORD), wield=True)
    equip(w, w.hero, _item(ObjType.DAGGER))
    you(w.hero).twoweap = True
    assert weapon_status(w) == "Dual-weps"
    # a mounted hero with the lance as the ALTERNATE weapon
    w = make_world()
    equip(w, w.hero, _item(ObjType.SHORT_SWORD), wield=True)
    swap = equip(w, w.hero, _item(ObjType.LANCE))
    swap.owornmask = int(W_SWAPWEP)
    you(w.hero).twoweap = True
    you(w.hero).usteed = "steed_0"
    assert weapon_status(w) == "Dual+joust"
    # the same pair on foot: no joust
    w = make_world()
    equip(w, w.hero, _item(ObjType.SHORT_SWORD), wield=True)
    swap = equip(w, w.hero, _item(ObjType.LANCE))
    swap.owornmask = int(W_SWAPWEP)
    you(w.hero).twoweap = True
    assert weapon_status(w) == "Dual-weps"


def test_weapon_status_a_nonhumanoid_hero_is_no_weapon():
    """botl.c 486-491: the three no-weapon answers -- "Empty-hnd"
    (gloves), "Bare-hnds" (a humanoid hero) and "No-weapon" for a hero
    that is neither."""
    w = make_world(hero=make_hero(mdata=None))
    assert weapon_status(w) == "No-weapon"


def test_armor_status_single_piece_names_and_the_hat_helm_split():
    """botl.c 569-577: one piece is spelled out; a lone helmet is
    helm_simple_name's answer, which is ``hard_helmet`` (objnam.c
    5547-5562) and NOT the item's name -- a leather helm is a "hat",
    an iron helm a "helm"."""
    for otyp, mask, expected in (
        (ObjType.LEATHER_CLOAK, W_ARMC, "Cloak"),
        (ObjType.CHAIN_MAIL, W_ARM, "Suit"),
        (ObjType.HAWAIIAN_SHIRT, W_ARMU, "Shirt"),
        (ObjType.LOW_BOOTS, W_ARMF, "Boots"),
        (ObjType.SMALL_SHIELD, W_ARMS, "Shield"),
        (ObjType.ELVEN_LEATHER_HELM, W_ARMH, "Hat"),
        (ObjType.FEDORA, W_ARMH, "Hat"),
        (ObjType.DWARVISH_IRON_HELM, W_ARMH, "Helm"),
    ):
        w = make_world()
        _wear(w, otyp, mask)
        assert armor_status(w) == expected, otyp.name


def test_armor_status_mc_plus_reads_both_ring_slots():
    """botl.c 606-612: the `+` MC hint comes from a ring of protection
    in EITHER hand (C reads uright and uleft separately), an amulet of
    guarding or a cloak of protection.  Two pieces of armor so the
    letters (not the spelled-out single name) are what is under test."""
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC)
    _wear(w, ObjType.LOW_BOOTS, W_ARMF)
    assert armor_status(w) == "CB"
    _wear(w, ObjType.RIN_PROTECTION, W_RINGR)
    assert armor_status(w) == "CB+"
    # an unrelated ring on the LEFT hand must not mask the right-hand one
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC)
    _wear(w, ObjType.LOW_BOOTS, W_ARMF)
    _wear(w, ObjType.RIN_TELEPORTATION, W_RINGL)
    _wear(w, ObjType.RIN_PROTECTION, W_RINGR)
    assert armor_status(w) == "CB+"
    # and a ring of protection on the LEFT hand answers on its own
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC)
    _wear(w, ObjType.LOW_BOOTS, W_ARMF)
    _wear(w, ObjType.RIN_PROTECTION, W_RINGL)
    assert armor_status(w) == "CB+"
    # the amulet of guarding (608)
    w = make_world()
    _wear(w, ObjType.LEATHER_CLOAK, W_ARMC)
    _wear(w, ObjType.LOW_BOOTS, W_ARMF)
    _wear(w, ObjType.AMULET_OF_GUARDING, W_AMUL)
    assert armor_status(w) == "CB+"
    # the cloak of protection (609) -- also the single-piece spelling
    w = make_world()
    _wear(w, ObjType.CLOAK_OF_PROTECTION, W_ARMC)
    assert armor_status(w) == "Cloak+"


def test_parse_paranoia_synonyms_and_the_attack_precedence():
    """options.c 136-181: every row's synonym matches as well as its
    argname (hit / break-wand / continue / move-trap / Takeoff /
    autoselect-all / Paranoia), case-insensitively; and "a" is
    "attack", which comes first in the table."""
    assert parse_paranoia("hit", 0) == (PARANOID_HIT, None)
    assert parse_paranoia("break-wand", 0) == (PARANOID_BREAKWAND, None)
    assert parse_paranoia("continue", 0) == (PARANOID_EATING, None)
    assert parse_paranoia("Move-Trap", 0) == (PARANOID_TRAP, None)
    assert parse_paranoia("takeoff", 0) == (PARANOID_REMOVE, None)
    assert parse_paranoia("autoselect-all", 0) == (PARANOID_AUTOALL, None)
    assert parse_paranoia("paranoia", 0) == (PARANOID_CONFIRM, None)
    assert parse_paranoia("a", 0) == (PARANOID_HIT, None)  # not Autoall


def test_parse_config_value_separators_and_the_c_option_name():
    """C splits an option's value at ':' OR '=' (options.c 6771-6784),
    and the option is ``paranoid_confirmation`` in this clone (optlist.h
    566); the 3.6 spelling ``paranoid_confirm`` is accepted too."""
    w = make_world()
    assert parse_config(w, "OPTIONS=paranoid_confirm=all") == []
    assert paranoid(w, PARANOID_PRAY) and paranoid(w, PARANOID_TRAP)
    assert parse_config(w, "OPTIONS=paranoid_confirmation:pray") == []
    assert paranoid(w, PARANOID_PRAY)
    assert not paranoid(w, PARANOID_TRAP)  # a bare value resets first
    # a boolean takes no value; an unknown name is an error
    assert parse_config(w, "OPTIONS=autoquiver:true") == [
        "autoquiver does not accept a value"
    ]
    assert parse_config(w, "OPTIONS=nope:x") == ["Unknown option 'nope'"]
    # a line that is not an OPTIONS= line is not this parser's business
    assert parse_config(w, "HACKOPTIONS=autoquiver") == []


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
