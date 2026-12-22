"""Tests for core.invent -- the pack, its letters, and the one writer
of "where is this item" (PLAN-INVENT.md phase A).

C provenance (NetHack 5.0, local clone at ../NetHack): src/invent.c --
assigninvlet (693-732), invletter_value (391-399), reorder_invent
(738-767), obj_to_let (2902-2909), let_to_name (4852-4891), addinv /
addinv_core0 (1151-1155, 1055-1148), freeinv (1402-1409), useup
(1320-1333), useupall (1311-1317), delobj / delobj_core (1429-1462),
consume_obj_charge (1336-1346), carry_obj_effects (1186-1196).

The display group at the end RENDERS the pack; its C provenance is
invent.c -- display_pickinv (3097-3470), display_inventory (3473-3499),
dispinv_with_action (3004-3043), xprname (2935-2995), doprgold
(4553-4598), dotypeinv (3872-4078), doprinuse (4791-4809),
is_inuse (2163-2170), inuse_classify (67-142) -- plus objnam.c's
doname/xname tail (1384-1632) and mshot_xname (1089-1102), and
options.c's def_inv_order (118-122).  Where the port renders differently
from C's exact wording (the wield suffix, the ring enchantment, the
`*` list's headings) the test keeps the port's rendering and the C
text is stated in place, in the "Divergences" block of that section.

House conventions: every test asserts world state *and*, where the
function returns one, the value; the `assert_item_locations` invariant
runs after every mutation the pack half makes.
"""

import pytest

from core.invent import (
    BUC_BLESSED,
    BUC_CURSED,
    BUC_UNKNOWN,
    BUC_UNCURSED,
    CONTAINED_SYM,
    GOLD_SYM,
    NOINVSYM,
    addinv,
    assigninvlet,
    carry_obj_effects,
    collect_obj_classes,
    contained_gold,
    consume_obj_charge,
    count_buc,
    count_contents,
    currency,
    delobj,
    display_amulet,
    display_armor,
    display_in_use,
    display_inventory,
    display_rings,
    display_tools,
    display_wielded,
    doname,
    doprgold,
    dotypeinv,
    findgold,
    freeinv,
    gold_wt,
    hidden_gold,
    invletter_value,
    let_to_name,
    money_cnt,
    mshot_xname,
    obj_to_let,
    prinv,
    reorder_invent,
    tally_bucx,
    tool_being_used,
    useup,
    useupall,
    xprname,
)
from core.mkobj import add_to_container, place_object, weight
from core.objects import (
    MAXOCLASSES,
    ObjClass,
    ObjType,
    W_AMUL,
    W_ARM,
    W_ARMC,
    W_RINGL,
    W_RINGR,
    W_SWAPWEP,
    W_TOOL,
    W_WEP,
)
from core.worn import which_armor
from core.pickup import pickup
from core.types import (
    Item,
    ObjectType,
    you,
)
from conftest import SeqRng, assert_item_locations, make_world

HERO_POS = (6, 4)


def thing(id="thing_0", otype=ObjectType.ARMOR, name="thing", **kw):
    """A loose hand-built item (the demo-kit convention: no fine
    identity, so `name` is what the messages say)."""
    return Item(id=id, otype=otype, name=name, **kw)


def floor(w, item, pos=HERO_POS):
    place_object(w, item, pos, w.lev)
    return item


# ------------------------------------------------------------
# invletter_value -- the C rank table
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "letter,value",
    [
        ("$", 1),  # GOLD_SYM
        ("a", 2),
        ("z", 2 + 25),
        ("A", 2 + 26),
        ("Z", 2 + 26 + 25),
        ("#", 1 + 52 + 1),  # NOINVSYM
        ("!", 1 + 52 + 2),  # C: none of the above
        ("", 1 + 52 + 2),  # the pyhack empty letter hits the catchall
    ],
)
def test_invletter_value_ranks(letter, value):
    """C: invletter_value -- '$'==1, 'a'-'z'==2..27, 'A'-'Z'==28..53,
    '#'==54, catchall 55."""
    assert invletter_value(letter) == value


# ------------------------------------------------------------
# assigninvlet -- the a..z A..Z '#' allocation
# ------------------------------------------------------------


def test_first_letter_is_a():
    """C: assigninvlet walks from gl.lastinvnr + 1 and wraps
    (i == invlet_basic -> i = -1, 721-725), so 'a' comes out either
    way: u_init_inventory_attrs parks lastinvnr at 51 (u_init.c 1375,
    the comment says "next inv letter to try to use will be 'a'") and
    51+1 == 52 wraps to -1 then 0, while the port's World.lastinvnr
    starts at -1 and -1+1 == 0 lands on the same slot.  0 is what the
    assignment records too (731), so the next walk starts at 'b'."""
    w = make_world()
    it = addinv(w, "player", thing())
    assert it.invlet == "a"
    assert w.lastinvnr == 0
    assert obj_to_let(it) == "a"


def test_letters_are_allocated_in_order():
    w = make_world()
    letters = [addinv(w, "player", thing(id=f"t{i}")).invlet for i in range(4)]
    assert letters == ["a", "b", "c", "d"]
    assert w.lastinvnr == 3


def test_a_full_pack_gets_noinvsym():
    """C: every one of the 52 letters taken -> NOINVSYM ('#'), and the
    walk cannot loop: it stops when i comes back round to lastinvnr
    (721) with inuse[i] still set, and 729-730 answers `inuse[i] ?
    NOINVSYM : ('a' + i / 'A' + i - 26)` -- lastinvnr stays put."""
    w = make_world()
    items = [addinv(w, "player", thing(id=f"t{i}")) for i in range(52)]
    assert items[-1].invlet == "Z"  # a..z, then A..Z
    assert {it.invlet for it in items} == set(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    )
    overflow = addinv(w, "player", thing(id="t52"))
    assert overflow.invlet == NOINVSYM


def test_the_coin_stack_is_always_gold_sym():
    """C: the COIN_CLASS early return -- there is at most one gold
    pile in the pack."""
    w = make_world()
    gold = thing(
        id="gold_0",
        otype=ObjectType.COIN,
        name="gold piece",
        oclass=ObjClass.COIN.value,
        quan=200,
    )
    addinv(w, "player", gold)
    assert gold.invlet == GOLD_SYM
    assert w.lastinvnr == -1  # the walk never ran


def test_a_kept_letter_survives_a_re_pickup():
    """The letter-drift fix (PLAN-INVENT.md §2.2 defect 1): a letter
    is assigned once.  Drop the SECOND item and pick it up again -- the
    third item must keep the letter the player learned for it, where
    the old index-based UI re-lettered the whole tail of the pack."""
    w = make_world()
    first = addinv(w, "player", thing(id="t_0", name="apple", otype=ObjectType.FOOD))
    second = addinv(w, "player", thing(id="t_1", name="orange", otype=ObjectType.FOOD))
    third = addinv(w, "player", thing(id="t_2", name="melon", otype=ObjectType.FOOD))
    assert (first.invlet, second.invlet, third.invlet) == ("a", "b", "c")

    freeinv(w, "player", second)
    assert_item_locations(w)
    assert second.pos == HERO_POS and second.carrier is None
    assert [it.invlet for it in w.hero.inventory] == ["a", "c"]

    top = addinv(w, "player", second)
    assert top is second
    # C: invlet_constant -- the survivor keeps its learned letter, and
    # nothing else moves
    assert second.invlet == "b"
    assert [it.invlet for it in w.hero.inventory] == ["a", "b", "c"]
    assert [it.id for it in w.hero.inventory] == ["t_0", "t_1", "t_2"]
    assert_item_locations(w)


def test_a_colliding_letter_is_cleared_first():
    """C: the collision branch (708-717) -- the scan of gi.invent marks
    inuse[] AND clears otmp->invlet the moment another object holds
    that same letter; 718-720 then early-returns only for a *free*
    a..z/A..Z letter, so a collided item always falls through to the
    walk (here 'b', the first free slot after lastinvnr 0)."""
    w = make_world()
    holder = addinv(w, "player", thing(id="t_0"))
    assert holder.invlet == "a"
    clone = thing(id="t_1", invlet="a")
    assigninvlet(w, w.hero, clone)
    assert holder.invlet == "a"  # the first one keeps it
    assert clone.invlet == "b"  # the newcomer is re-lettered
    assert w.lastinvnr == 1


def test_lastinvnr_walks_forward_and_wraps():
    """C: the walk starts just after gl.lastinvnr, so a freed letter
    EARLY in the alphabet is not reused while later ones are free.
    (The 52-slot wrap -- `if (i == invlet_basic) { i = -1; continue; }`
    -- is the full-pack test's business, not this one's.)"""
    w = make_world()
    a = addinv(w, "player", thing(id="t_0"))
    b = addinv(w, "player", thing(id="t_1"))
    assert (a.invlet, b.invlet) == ("a", "b")
    freeinv(w, "player", b)
    c = addinv(w, "player", thing(id="t_2"))
    assert c.invlet == "c"  # not the freed 'b'
    assert w.lastinvnr == 2


def test_a_monster_pack_carries_no_letters():
    """C: assigninvlet reads and writes gi.invent, the HERO's pack, and
    is reached only through addinv / hold_another_object; a monster's
    minvent is built with obj_extract_self + list splicing (mongets,
    initweap), which never touch invlet -- so the letter stays 0
    there."""
    from conftest import make_monster

    w = make_world(monsters=[make_monster()])
    it = addinv(w, "goblin_0", thing())
    assert it.invlet == ""
    assert w.lastinvnr == -1


# ------------------------------------------------------------
# reorder_invent / obj_to_let
# ------------------------------------------------------------


def test_reorder_invent_sorts_by_the_inv_rank_key():
    """C: reorder_invent -- inv_rank is `invlet ^ 040`, i.e. '#' and
    '$' first, then a..z, then A..Z."""
    w = make_world()
    items = [
        thing(id="i0", invlet="B"),
        thing(id="i1", invlet="a"),
        thing(id="i2", invlet="A"),
        thing(id="i3", invlet="z"),
        thing(id="i4", invlet=GOLD_SYM),
        thing(id="i5", invlet="b"),
        thing(id="i6", invlet=NOINVSYM),
    ]
    w.hero.inventory = list(items)
    reorder_invent(w.hero)
    assert [it.invlet for it in w.hero.inventory] == ["#", "$", "a", "b", "z", "A", "B"]


def test_obj_to_let_is_the_stored_letter():
    """C: obj_to_let -- with invlet_constant (unconditional here) the
    item's own letter is the answer."""
    assert obj_to_let(thing(invlet="q")) == "q"


# ------------------------------------------------------------
# let_to_name -- the C names[] table
# ------------------------------------------------------------


def test_let_to_name_is_the_c_table():
    """C: names[] (invent.c 4841-4845), indexed by the oclass id."""
    assert let_to_name(int(ObjClass.WEAPON)) == "Weapons"
    assert let_to_name(int(ObjClass.ARMOR)) == "Armor"
    assert let_to_name(int(ObjClass.FOOD)) == "Comestibles"
    assert let_to_name(int(ObjClass.POTION)) == "Potions"
    assert let_to_name(int(ObjClass.SCROLL)) == "Scrolls"
    assert let_to_name(int(ObjClass.SPBOOK)) == "Spellbooks"
    assert let_to_name(int(ObjClass.WAND)) == "Wands"
    assert let_to_name(int(ObjClass.COIN)) == "Coins"
    assert let_to_name(int(ObjClass.GEM)) == "Gems/Stones"
    assert let_to_name(int(ObjClass.ROCK)) == "Boulders/Statues"


def test_let_to_name_the_pseudo_letters():
    """C: oth_symbols / oth_names (4846-4847) -- CONTAINED_SYM ('>') is
    "Bagged/Boxed items", and anything that is neither a class id 1..17
    nor in oth_symbols ('!', say) falls to names[ILLOBJ_CLASS] =
    "Illegal objects" (4861-4866).  Careful: C's let_to_name(0) is
    actually a bug -- strchr(oth_symbols, 0) matches the TERMINATOR and
    answers oth_names[1], one past a 1-element array -- so the 0 case
    here is the port's sane reading of 3.6.x's `let == 0` intent, never
    a C call site."""
    assert let_to_name(ord(CONTAINED_SYM)) == "Bagged/Boxed items"
    assert let_to_name(0) == "Illegal objects"
    assert let_to_name(ord("!")) == "Illegal objects"


def test_let_to_name_unpaid_and_the_glyph_suffix():
    """C: the "Unpaid " prefix, and the showsym padding
    (invbuf_sympadding 8 -- `7 - len` spaces, then `  ('%c')`)."""
    assert let_to_name(int(ObjClass.COIN), unpaid=True) == "Unpaid Coins"
    assert let_to_name(int(ObjClass.WEAPON), showsym=True) == "Weapons  (')')"
    # "Comestibles" is 11 wide: no padding at all (the C loop's
    # `while (--mlen > 0)` never runs)
    assert let_to_name(int(ObjClass.FOOD), showsym=True) == "Comestibles  ('%')"
    # the two pseudo-letters never take a glyph (C: `oclass != 0`)
    assert let_to_name(ord(CONTAINED_SYM), showsym=True) == "Bagged/Boxed items"


def test_the_class_table_covers_the_oclass_space():
    """The table is as long as the class space, so let_to_name can
    never answer a stale index."""
    for oclass in range(1, MAXOCLASSES):
        assert let_to_name(oclass)


# ------------------------------------------------------------
# addinv -- the pack half of the where-state
# ------------------------------------------------------------


def test_addinv_registers_and_marks_the_carrier():
    w = make_world()
    it = addinv(w, "player", thing())
    assert it.carrier == "player"
    assert it.pos is None
    assert it.lev == w.hero.lev
    assert it in w.hero.inventory
    assert w.items[it.id] is it
    assert_item_locations(w)


def test_addinv_extracts_the_item_from_the_floor():
    """C: addinv panics on `obj->where != OBJ_FREE` (1064-1065), so the
    pickup path has to obj_extract_self() first (obj_extract_self's
    OBJ_FLOOR case, mkobj.c 2579-2581, is remove_object).  Here
    clearing `pos` IS the extract, so pickup works through addinv
    unchanged."""
    w = make_world()
    it = floor(w, thing())
    assert it.pos == HERO_POS
    assert pickup(w, "player", SeqRng()) is not None
    assert it.carrier == "player" and it.pos is None
    assert it.invlet == "a"
    assert_item_locations(w)


def test_addinv_refuses_an_item_that_is_already_carried():
    w = make_world()
    it = addinv(w, "player", thing())
    # C: panic("addinv: obj not free") -- the port's ValueError
    with pytest.raises(ValueError, match="already carried"):
        addinv(w, "player", it)


def test_addinv_refuses_an_item_inside_a_container():
    w = make_world()
    box = thing(id="box_0", name="chest")
    chest_item = thing(id="t_0")
    w.items[box.id] = box
    w.items[chest_item.id] = chest_item
    add_to_container(w, box, chest_item)
    # C: the same panic -- a contained object is where == OBJ_CONTAINED,
    # and adding it needs obj_extract_self (which also re-weighs the
    # container, mkobj.c 2582-2586) first
    with pytest.raises(ValueError, match="is inside"):
        addinv(w, "player", chest_item)


# ------------------------------------------------------------
# freeinv -- pack -> floor (C freeinv + the drop path's place_object)
# ------------------------------------------------------------


def test_freeinv_puts_the_item_on_the_carrier_s_square():
    """C's freeinv (1401-1409) only unlinks: extract_nobj(obj,
    &gi.invent) + freeinv_core + update_inventory, leaving the object
    OBJ_FREE -- putting it on the floor is the *caller's* place_object
    (the drop path).  The port folds that in because its one-place
    invariant has no "free" state (conftest.assert_item_locations);
    the worn mask is untouched, exactly as in C.  freeinv_core's own
    side effects are not all ported: a LOADSTONE is cursed on the way
    out (1386-1387), and the luckstone / figurine-timer bookkeeping
    has no counterpart yet.
    """
    w = make_world()
    it = addinv(w, "player", thing())
    freeinv(w, "player", it)
    assert it.carrier is None
    assert it.pos == HERO_POS
    assert it not in w.hero.inventory
    assert w.items[it.id] is it
    assert it.owornmask == 0  # C: freeinv leaves the mask alone
    assert_item_locations(w)


# ------------------------------------------------------------
# useup / useupall / delobj -- the three deletion paths
# ------------------------------------------------------------


def test_useup_takes_one_from_a_stack():
    """C: useup (1319-1333) -- `obj->in_use = FALSE`, quan--, a fresh
    `obj->owt = weight(obj)` and update_inventory; the item stays.
    weight() is quan * oc_weight, or `(quan + 1) >> 1` when oc_weight
    is 0 (mkobj.c 1990) -- a hand-built item has weight 0 there, so 3
    -> 2 changes the total too."""
    w = make_world()
    it = addinv(w, "player", thing(quan=3, owt=30))
    useup(w, "player", it)
    assert it.quan == 2
    assert it in w.hero.inventory
    assert w.items[it.id] is it
    assert it.owt == weight(w, it)  # C: obj->owt = weight(obj)
    assert it.owt != 30
    assert_item_locations(w)


def test_useup_removes_the_last_one():
    """C: the quan == 1 case is useupall -- setnotworn + freeinv +
    obfree."""
    w = make_world()
    it = addinv(w, "player", thing())
    useup(w, "player", it)
    assert w.items.get(it.id) is None
    assert it not in w.hero.inventory
    assert_item_locations(w)


def test_useupall_deletes_the_whole_stack():
    w = make_world()
    it = addinv(w, "player", thing(quan=5))
    useupall(w, "player", it)
    assert w.items.get(it.id) is None
    assert it not in w.hero.inventory


def test_delobj_finds_the_item_wherever_it_is():
    """C: delobj is the "from anywhere" delete -- delobj_core's
    obj_extract_self handles floor, pack, container and monster pack
    alike (mkobj.c 2574-2606), an unknown id is the port's stand-in
    for "no such object".  Not ported: the `obj_resists(obj, 0, 0)`
    guard at 1446-1454, which saves the Amulet, the invocation tools
    and Rider corpses from destruction."""
    w = make_world()
    carried = addinv(w, "player", thing(id="t_0"))
    on_floor = floor(w, thing(id="t_1"), pos=(3, 3))
    box = floor(w, thing(id="box_0", name="chest"), pos=(4, 3))
    inside = thing(id="t_2")
    w.items[inside.id] = inside
    add_to_container(w, box, inside)

    assert delobj(w, carried.id) is carried
    assert delobj(w, on_floor.id) is on_floor
    assert delobj(w, inside.id) is inside
    assert carried.id not in w.items
    assert on_floor.id not in w.items
    assert inside.id not in w.items
    assert inside.id not in box.contents
    assert delobj(w, "nope") is None
    assert_item_locations(w)


def test_delobj_takes_the_contents_with_it():
    """C: obfree "deletes contents also" -- a chest's loot goes with
    the chest (the leak the old consume_item left behind)."""
    w = make_world()
    box = thing(id="box_0", name="chest")
    loot = [thing(id="t_0", name="gem"), thing(id="t_1", name="scroll")]
    floor(w, box, pos=(3, 3))
    for it in loot:
        w.items[it.id] = it
        add_to_container(w, box, it)
    assert_item_locations(w)

    delobj(w, box.id)
    assert w.items == {}
    assert not box.contents


def test_delobj_clears_the_worn_slot():
    """The single clearing point: a destroyed worn item cannot leave a
    slot bit the which_armor scan would answer for.

    In C the clearing is the *caller's*: useupall does `setnotworn(obj);
    freeinv(obj); obfree(obj, 0)` (1310-1317), and obfree repeats it
    only inside an `impossible("obfree: deleting worn obj")` safety net
    (shk.c 1279-1286).  delobj itself never calls setnotworn, so a
    port-side delete has to be the clearing point.
    """
    from core.worn import which_armor

    w = make_world()
    mail = addinv(w, "player", thing(id="t_0", name="chain mail"))
    mail.owornmask = W_ARM
    delobj(w, mail.id)
    assert mail.owornmask == 0
    assert which_armor(w, w.hero, W_ARM) is None


def test_delobj_clears_the_wielded_slot():
    """PLAN-DROP phase C: the W_WEP bit is the wield, so a destroyed
    wielded weapon empties the hands by construction -- the delete path
    clears the mask before the item leaves the world, and there is no
    dangling id left to validate (the old Monster.wielded field is
    gone).  C reaches the same state through uwep: setnotworn zeroes
    the slot globals (uwep = 0) as well as obj->owornmask."""
    w = make_world()
    sword = addinv(
        w, "player", thing(id="t_0", name="short sword", otype=ObjectType.WEAPON)
    )
    sword.owornmask = W_WEP
    delobj(w, sword.id)
    assert sword.owornmask == 0
    assert which_armor(w, w.hero, W_WEP) is None


# ------------------------------------------------------------
# consume_obj_charge / carry_obj_effects
# ------------------------------------------------------------


def test_consume_obj_charge_spends_one_spe():
    """C: consume_obj_charge -- the `spe` decrement (the wand / book /
    tool charge), with the shop's maybe_unpaid accepted and ignored."""
    w = make_world()
    wand = addinv(
        w, "player", thing(id="t_0", otype=ObjectType.WAND, name="wand", spe=3)
    )
    consume_obj_charge(w, "player", wand)
    assert wand.spe == 2
    consume_obj_charge(w, "player", wand, maybe_unpaid=True)
    assert wand.spe == 1


def test_carry_obj_effects_is_the_no_op_hook():
    """STUB: C's cursed-figurine transform timeout needs timeout.c --
    the call site stays, the body does nothing."""
    assert carry_obj_effects(thing()) is None


# ------------------------------------------------------------
# The invariant over a real world
# ------------------------------------------------------------


def test_the_demo_world_satisfies_the_invariant():
    """The starting kit and the floor kit go through addinv /
    place_object, so a fresh world is already consistent -- and the
    heroes' pack is lettered a..e."""
    import random
    from core.worldgen import new_world

    w = new_world(random.Random(42))
    assert_item_locations(w)
    assert [it.invlet for it in w.hero.inventory] == ["a", "b", "c", "d", "e"]
    assert [it.id for it in w.hero.inventory] == [
        "sword_0",
        "mail_0",
        "cloak_0",
        "gloves_0",
        "ring_0",
    ]
    floor_ids = {it.id for it in w.items.values() if it.pos is not None}
    assert "wand_0" in floor_ids and "food_3" in floor_ids


def test_pickup_and_useup_keep_the_invariant():
    import random
    from core.worldgen import new_world

    w = new_world(random.Random(42))
    hero = w.hero
    for _ in range(5):
        pickup(w, "player", SeqRng())
        assert_item_locations(w)
    held = [it for it in hero.inventory if it.invlet and it.invlet != GOLD_SYM]
    for it in list(held):
        useup(w, "player", it)
        assert_item_locations(w)
    assert not hero.inventory


# ------------------------------------------------------------
# The display group (C: display_inventory / xprname / doname)
# ------------------------------------------------------------
#
# A listing is a RENDER: the pack order, the letters and the worn masks
# are read, never written (PLAN-INVENT.md phase F / §6 "rendering
# allocates no state").
#
# Divergences -- where the port's rendering is not C's exact wording.
# The C text is recorded here so a later pass can adopt it; the
# assertions below pin what the port answers.
#
# * The wield suffix.  objnam.c 1571-1621: " (wielded)" is C's text for
#   a STACK (quan != 1), for wielded ammo/missiles, and for a wielded
#   non-weapon; a lone non-ammo weapon gets " (weapon in right hand)"
#   (" (wielded in left hand)" while two-weaponing, " (tethered to
#   hands)" for an aklys).  The test items are hand-built (otyp 0), so
#   C's is_ammo / is_missile / bimanual / twoweap reads have no otyp row
#   to look at; the port derives the suffix from the W_* bits alone and
#   answers "(wielded)".
# * The enchantment.  C renders it as a PREFIX -- xname's
#   Sprintf(eos(prefix), "%+d ", obj->spe) for WEAPON/ARMOR (1424-1426)
#   and for a `known && oc_charged` RING (1502-1504) -- so a known ring
#   of protection +1 reads "+1 ring of protection".  The port prints the
#   bonus as a trailing " (+1)".
# * The `*` list (doprinuse).  C sorts by inuse_classify's rating
#   DESCENDING (sortloot_cmp 413-427) under inuse_headers -- "Inventory
#   in use", then Accessories (4), Wielded/Readied Weapons (3), Worn
#   Armor (2), Miscellaneous (1) (invent.c 62-65, 1490-1505).  The port
#   keeps the i-list's class headings in inv_order instead.
# * `lets`.  C's display_pickinv filters on INVLET characters (3315) and
#   compares class glyphs only in display_inventory's canned-key path
#   (3482-3486); the by-class listing is a different command, dotypeinv
#   -> query_objlist (pickup.c 1104-1130 header = let_to_name(*pack)).
#   The port folds the class listing into display_inventory, so there
#   `lets` is the class glyph and the empty-class answer is dotypeinv's
#   "You have no such objects." (4046-4050 with before = "such ").


def test_doname_counts_a_stack():
    """C: doname -- the count is `quan` and the name is pluralised (C:
    makeplural): "3 arrows", never "3 arrow".  The quan override is C's
    prinv trick (2915-2930): prinv stuffs the wanted quantity into
    obj->quan, calls xprname/doname and restores it, and xprname does
    the same save/restore for its own `quan` argument (2952-2955,
    2991-2992)."""
    w = make_world()
    arrows = addinv(
        w, "player", thing(id="t_0", name="arrow", quan=3, oclass=ObjClass.WEAPON.value)
    )
    assert doname(w.hero, arrows) == "3 arrows"
    # prinv's partial-stack form: the count passed in, not the stored one
    assert doname(w.hero, arrows, quan=1) == "arrow"


def test_doname_marks_the_gear_in_use():
    """C: xname's tail (objnam.c 1384-1632) -- " (being worn)" for a
    worn AMULET/ARMOR/TOOL piece, " (on left hand)" / " (on right
    hand)" for a ring (1494-1501) and the wield suffix for W_WEP.
    PLAN-DROP phase C: the wielded state is read from the W_WEP bit (the
    old Monster.wielded id is gone); see the Divergences block above for
    why a lone short sword reads "(wielded)" here where C would say
    "(weapon in right hand)"."""
    w = make_world()
    mail = addinv(
        w, "player", thing(id="t_0", name="chain mail", oclass=ObjClass.ARMOR.value)
    )
    mail.owornmask = W_ARM
    ring = addinv(
        w,
        "player",
        thing(id="t_1", name="ring of protection", oclass=ObjClass.RING.value),
    )
    ring.owornmask = W_RINGL
    sword = addinv(
        w,
        "player",
        thing(
            id="t_2",
            name="short sword",
            otype=ObjectType.WEAPON,
            oclass=ObjClass.WEAPON.value,
        ),
    )
    sword.owornmask = W_WEP
    cloak = addinv(
        w, "player", thing(id="t_3", name="leather cloak", oclass=ObjClass.ARMOR.value)
    )
    assert doname(w.hero, mail) == "chain mail (being worn)"
    assert doname(w.hero, ring) == "ring of protection (on left hand)"
    assert doname(w.hero, sword) == "short sword (wielded)"
    assert doname(w.hero, cloak) == "leather cloak"


def test_mshot_xname_is_the_volley_name():
    """C: mshot_xname (objnam.c 1089-1102) -- xname with the "the %d%s "
    prefix (ordin's suffix) while a multishot volley is in progress;
    the plain name otherwise.  The C gate is `gm.m_shot.n > 1 &&
    gm.m_shot.o == obj->otyp` -- a volley of ONE takes no prefix, and
    the prefix is "the 2nd arrow", not "2nd arrow"."""
    w = make_world()
    arrow = addinv(
        w, "player", thing(id="t_0", name="arrow", oclass=ObjClass.WEAPON.value)
    )
    assert mshot_xname(arrow) == "arrow"  # no volley
    assert mshot_xname(arrow, shot=1, shots=1) == "arrow"  # a volley of one
    assert mshot_xname(arrow, shot=2, shots=3) == "the 2nd arrow"
    assert mshot_xname(arrow, shot=3, shots=3) == "the 3rd arrow"
    assert mshot_xname(arrow, shot=11, shots=12) == "the 11th arrow"
    # a stack's own count is doname's business, not this function's
    assert mshot_xname(arrow, shot=1, shots=4) == "the 1st arrow"


def test_xprname_is_the_c_letter_line():
    """C: xprname (src/invent.c 2935-2995): `<let> - <name>` plus the
    period `prinv` asks for.  Note 2948-2949 + 2982-2983: with
    `flags.invlet_constant` (the default) and a real object, the `let`
    argument is IGNORED -- xprname prints obj->invlet -- which is why
    passing "a" and the sword's own letter agree here.  A NULL obj
    with `txt` is C's hands/fingers case, whose let is HANDS_SYM '-'
    (``- - bare hands.``); the port takes the obj plus a txt override."""
    w = make_world()
    sword = addinv(w, "player", thing(id="t_0", name="short sword"))
    assert xprname(w.hero, sword, "a") == "a - short sword"
    assert xprname(w.hero, sword, "a", dot=True) == "a - short sword."
    assert xprname(w.hero, sword, "a", txt="bare hands") == "a - bare hands"


def test_display_inventory_lists_the_demo_pack():
    """The `i` list: the class headings of let_to_name (C: sortpack is
    on by default), one line per item, letters ascending, the worn /
    wielded suffixes on the gear in use."""
    import random
    from core.worldgen import new_world

    w = new_world(random.Random(42))
    assert display_inventory(w.hero) == [
        "Weapons",
        "a - short sword (wielded)",
        "Armor",
        "b - chain mail (being worn)",
        "c - leather cloak",
        "d - leather gloves",
        "Rings",
        "e - ring of protection (+1)",
    ]


def test_display_inventory_lists_one_class():
    """`lets` is a string of CLASS GLYPHS (C's display_inventory's
    canned-key path compares lets against def_oc_syms[oclass].sym,
    3482-3486): the `[` list is the carried armor, the `)` list the
    weapons.  A class the hero carries nothing of answers with
    dotypeinv's line -- `You("have no %sobjects%s.", "such ", "")`
    (4046-4050) -- which is *not* display_pickinv's "Not carrying
    anything" (3181-3184): that one is for an empty `lets`."""
    import random
    from core.worldgen import new_world

    w = new_world(random.Random(42))
    assert display_inventory(w.hero, "[") == [
        "Armor",
        "b - chain mail (being worn)",
        "c - leather cloak",
        "d - leather gloves",
    ]
    assert display_inventory(w.hero, ")") == [
        "Weapons",
        "a - short sword (wielded)",
    ]
    assert display_inventory(w.hero, "(") == ["You have no such objects."]


def test_display_inventory_of_an_empty_pack():
    """C: display_pickinv's "Not carrying anything." -- not the class
    message, because `lets` was empty."""
    assert display_inventory(make_world().hero) == ["Not carrying anything."]


def test_display_in_use_is_only_the_worn_and_wielded():
    """C: doprinuse (4791-4809, the `*` command) lists what passes
    is_inuse() -- `carried(obj) && (is_worn(obj) ||
    tool_being_used(obj))` (2163-2170), i.e. any non-zero owornmask
    (worn, wielded, swapped or quivered) plus an active lamp / attached
    leash.  Here the sword is wielded and the mail is worn; the cloak,
    the gloves and the ring are only carried.  C's headings are the
    inuse_headers, not the class names -- see the Divergences block."""
    import random
    from core.worldgen import new_world

    w = new_world(random.Random(42))
    assert display_in_use(w.hero) == [
        "Weapons",
        "a - short sword (wielded)",
        "Armor",
        "b - chain mail (being worn)",
    ]
    assert display_in_use(make_world().hero) == [
        "You are not wearing or wielding anything."
    ]


def test_a_gold_pile_shows_its_count_under_coins():
    """Gold is a COIN-class stack (one Item, `quan` = the amount), so it
    heads the list -- def_inv_order puts COIN_CLASS first (options.c
    118-122) -- and its count is pluralised (doname: "5 gold
    pieces").  money_cnt answers the first COIN_CLASS stack's quan
    (hack.c 4509-4522)."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(
            id="t_0",
            otype=ObjectType.COIN,
            name="gold piece",
            quan=5,
            oclass=ObjClass.COIN.value,
        ),
    )
    assert money_cnt(w.hero) == 5
    assert display_inventory(w.hero) == ["Coins", "$ - 5 gold pieces"]


def test_the_wallet_line():
    """C: doprgold (4553-4598) -- "Your wallet contains N zorkmids." /
    "Your wallet is empty." (the flags.verbose branch, pline("%s."));
    the "stashed away in your pack" tail is hidden_gold() and lands in
    its own test below; the shop report (shopper_financial_report) is
    not ported.  currency() is "zorkmid" singular / makeplural otherwise
    (1545-1554), with the hallucinatory currency list -- unported, no
    Hallucination here."""
    w = make_world()
    assert doprgold(w.hero) == "Your wallet is empty."
    addinv(
        w,
        "player",
        thing(
            id="t_0",
            otype=ObjectType.COIN,
            name="gold piece",
            quan=120,
            oclass=ObjClass.COIN.value,
        ),
    )
    assert doprgold(w.hero) == "Your wallet contains 120 zorkmids."
    assert currency(1) == "zorkmid"
    assert currency(120) == "zorkmids"


def test_gold_wt_is_the_shared_coin_capacity_arm():
    """C: GOLD_WT (pickup.c 60: ((n + 50L) / 100L)) -- the capacity units
    a pile counts as; inv_weight's coin arm (hack.c 4357-4358) reads it."""
    assert gold_wt(0) == 0
    assert gold_wt(50) == 1  # the rounding boundary: 50 coins weigh 1
    assert gold_wt(120) == 1
    assert gold_wt(150) == 2


def test_findgold_ignores_lesser_coins():
    """C: findgold (steal.c 44-52) walks the chain for the first
    ``otyp == GOLD_PIECE`` -- NOT the COIN class ("leprechauns don't care
    for lesser coins") -- so a stack of silver pieces does not count."""
    silver = thing(
        id="t_0",
        otype=ObjectType.COIN,
        name="silver piece",
        oclass=ObjClass.COIN.value,
    )
    assert findgold([silver]) is None
    assert findgold([]) is None
    gold = thing(
        id="t_1",
        otype=ObjectType.COIN,
        name="gold piece",
        otyp=int(ObjType.GOLD_PIECE),
        oclass=ObjClass.COIN.value,
    )
    assert findgold([silver, gold]) is gold


def test_hidden_gold_counts_containers_by_known_state():
    """C: hidden_gold (vault.c 1260-1272) / contained_gold (shk.c
    3067-3083) -- the gold carried inside containers.  Coins count by
    CLASS; a NESTED container only counts when its contents are known
    (``cknown``) or the caller asked for all gold.  No writer of
    ``cknown`` exists yet, so the False arm reads 0 by default."""
    w = make_world()
    box = addinv(
        w,
        "player",
        thing(
            id="box_0",
            name="box",
            otyp=int(ObjType.LARGE_BOX),
        ),
    )
    coins = thing(
        id="t_0",
        otype=ObjectType.COIN,
        name="gold piece",
        quan=80,
        otyp=int(ObjType.GOLD_PIECE),
        oclass=ObjClass.COIN.value,
    )
    w.items[coins.id] = coins
    add_to_container(w, box, coins)

    # unknown contents (the C default): the False arm sees nothing
    assert hidden_gold(w, w.hero) == 0
    # ... but the all-gold arm sees the pile
    assert hidden_gold(w, w.hero, even_if_unknown=True) == 80
    # contents known: the False arm sees them too
    box.cknown = True
    assert hidden_gold(w, w.hero) == 80
    assert_item_locations(w)


def test_hidden_gold_gates_nested_containers_on_their_known_state():
    """C's nested arm (shk.c 3079): the inner container counts only when
    IT is cknown (or even_if_unknown) -- the outer box's knowledge does
    not open it."""
    w = make_world()
    box = addinv(
        w,
        "player",
        thing(
            id="box_0",
            name="box",
            otyp=int(ObjType.LARGE_BOX),
            cknown=True,
        ),
    )
    sack = thing(
        id="box_1",
        name="sack",
        otyp=int(ObjType.LARGE_BOX),
    )
    w.items[sack.id] = sack
    add_to_container(w, box, sack)
    coins = thing(
        id="t_0",
        otype=ObjectType.COIN,
        name="gold piece",
        quan=40,
        otyp=int(ObjType.GOLD_PIECE),
        oclass=ObjClass.COIN.value,
    )
    w.items[coins.id] = coins
    add_to_container(w, sack, coins)

    # outer known, inner not: still invisible (C 3079's inner gate)
    assert contained_gold(w, box) == 0
    # the all-gold arm walks through both levels
    assert contained_gold(w, box, even_if_unknown=True) == 40
    # the inner container known: the False arm sees through as well
    sack.cknown = True
    assert contained_gold(w, box) == 40
    assert hidden_gold(w, w.hero) == 40
    assert_item_locations(w)


def test_the_wallet_line_reports_hidden_gold():
    """C: doprgold's stashed-away tail (invent.c 4574-4579): "and you
    have N more zorkmids stashed away in your pack" when the wallet has
    money, "but you have N zorkmids stashed away in your pack" when it
    does not (umoney ? "and" : "but", umoney ? "more" : currency())."""
    w = make_world()
    assert doprgold(w.hero, 300) == (
        "Your wallet is empty, but you have 300 zorkmids stashed away " "in your pack."
    )
    assert doprgold(w.hero, 1) == (
        "Your wallet is empty, but you have 1 zorkmid stashed away in " "your pack."
    )
    addinv(
        w,
        "player",
        thing(
            id="t_0",
            otype=ObjectType.COIN,
            name="gold piece",
            quan=120,
            otyp=int(ObjType.GOLD_PIECE),
            oclass=ObjClass.COIN.value,
        ),
    )
    assert doprgold(w.hero, 300) == (
        "Your wallet contains 120 zorkmids, and you have 300 more "
        "stashed away in your pack."
    )


def test_rendering_does_not_touch_the_pack():
    """The DoD requirement that a listing allocates no state: the same
    items in the same (invlet) order with the same counts and masks
    afterwards -- sorting for the display is done on a copy."""
    import random
    from core.worldgen import new_world

    w = new_world(random.Random(42))

    def snapshot():
        return [
            (it.id, it.invlet, it.quan, it.owornmask, it.owt) for it in w.hero.inventory
        ]

    before = snapshot()
    display_inventory(w.hero)
    display_inventory(w.hero, "[")
    display_in_use(w.hero)
    doprgold(w.hero)
    assert snapshot() == before


# ------------------------------------------------------------
# The phase-F menu half (Wave 41): prinv, the in-use listings,
# the tallies and dotypeinv's core half
# ------------------------------------------------------------
#
# C provenance (NetHack 5.0): invent.c -- prinv (2915-2931),
# tool_being_used (4749-4763), doprwep (4601-4626), doprarm
# (4652-4690 + noarmor 4629-4649), doprring (4693-4727),
# dopramulet (4730-4746), doprtool (4766-4787), count_buc
# (3593-3621), tally_BUCX (3625-3662), count_contents
# (3665-3697), dotypeinv (3872-4078 + this_type_only
# 3839-3869), collect_obj_classes (pickup.c 101-118); hack.h
# 1278-1281 (the BUC_* types); cmd.c 1748 ('I' -> inventtype).
#
# The Divergences block above still binds: the listings carry the
# i-list's class headings (C's inuse_headers are the menu-mode
# headings), and the BUC prefix in the NAMES is core.objnam's own
# "identification has not landed" reading -- the tallies read the
# Item.bknown field itself (the C default, False).


def test_prinv_is_the_message_form_of_the_line():
    """C: prinv (2915-2931) -- `<prefix> <let> - <name>.`; the prefix
    takes C's space (2928: `*prefix ? " " : ""`), and a PARTIAL stack
    (quan non-0 and under the item's own quan) loses the period and
    gains C's " (N in total)." tail (2918 / 2925-2927, the
    flags.verbose default-on branch)."""
    w = make_world()
    arrows = addinv(
        w,
        "player",
        thing(id="t_0", name="arrow", quan=3, oclass=ObjClass.WEAPON.value),
    )
    assert prinv(w.hero, arrows) == "a - 3 arrows."
    assert prinv(w.hero, arrows, prefix="You picked up") == (
        "You picked up a - 3 arrows."
    )
    # the partial form: the count passed in, the tail C's verbose arm
    assert prinv(w.hero, arrows, quan=1) == "a - arrow (3 in total)."
    # ...and the quiet arm (flags.verbose off): no tail, period stays off
    assert prinv(w.hero, arrows, quan=1, verbose=False) == "a - arrow"
    # a whole stack keeps its period (total_of is False: quan 0)
    assert prinv(w.hero, arrows, quan=3) == "a - 3 arrows."


def test_tool_being_used_is_the_c_tool_arm():
    """C: tool_being_used (4749-4763) -- a W_TOOL / W_SADDLE bit, or a
    TOOL-class item that is wielded; a plain tool in the pack is NOT in
    use (C's "can't simply check obj->owornmask" note).  C's lamplit /
    LEASH arms are named skips (no lamp or leash machinery)."""
    w = make_world()
    spectacles = addinv(
        w, "player", thing(id="t_0", name="spectacles", oclass=ObjClass.TOOL.value)
    )
    assert not tool_being_used(w.hero, spectacles)
    spectacles.owornmask = W_TOOL
    assert tool_being_used(w.hero, spectacles)
    dagger = addinv(
        w,
        "player",
        thing(id="t_1", name="dagger", oclass=ObjClass.WEAPON.value),
    )
    assert not tool_being_used(w.hero, dagger)  # not a tool at all
    dagger.owornmask = W_WEP
    assert not tool_being_used(w.hero, dagger)  # a weapon is not a tool


def test_display_tools_lists_only_the_tools_in_use():
    """C: doprtool (4766-4787): the pack walk under tool_being_used,
    "You are not using any tools." when nothing is."""
    w = make_world()
    addinv(w, "player", thing(id="t_0", name="spectacles", oclass=ObjClass.TOOL.value))
    assert display_tools(w.hero) == ["You are not using any tools."]
    spec = w.items["t_0"]
    spec.owornmask = W_TOOL
    assert display_tools(w.hero) == [
        "Tools",
        "a - spectacles",
    ]


def test_display_wielded_is_c_doprwep():
    """C: doprwep (4601-4626): the wielded weapon's prinv line (C's
    prinv(NULL, uwep, 0L)), the alternate weapon's second line under
    two-weapon combat (4608-4609), and C's empty-hand line
    ("You are %s.", empty_handed() -- wield.c 157-166)."""
    w = make_world()
    sword = addinv(
        w,
        "player",
        thing(id="t_0", name="short sword", oclass=ObjClass.WEAPON.value),
    )
    assert display_wielded(w, w.hero) == ["You are bare handed."]
    sword.owornmask = W_WEP
    # the wielded suffix rides xprname's name (the doname tail)
    assert display_wielded(w, w.hero) == ["a - short sword (wielded)."]
    # two-weapon combat: the alternate weapon rides too (C 4608-4609)
    dagger = addinv(
        w, "player", thing(id="t_1", name="dagger", oclass=ObjClass.WEAPON.value)
    )
    dagger.owornmask = W_SWAPWEP
    assert display_wielded(w, w.hero) == ["a - short sword (wielded)."]
    you(w.hero).twoweap = True
    assert display_wielded(w, w.hero) == [
        "a - short sword (wielded).",
        "b - dagger (wielded).",
    ]


def test_display_armor_and_rings_and_amulet():
    """C: doprarm (4652-4690) / doprring (4693-4727) / dopramulet
    (4730-4746): the worn pieces in C's slot orders (the armor's
    uarm..uarmu, 4671-4684; the rings' right-then-left, 4705-4714) and
    C's empty lines (noarmor's "You are not wearing any armor.",
    4697's rings, 4734's amulet).  The uskin tail and the meat-ring
    menu switch are named skips (the docstrings)."""
    w = make_world()
    assert display_armor(w.hero) == ["You are not wearing any armor."]
    assert display_rings(w.hero) == ["You are not wearing any rings."]
    assert display_amulet(w.hero) == ["You are not wearing an amulet."]
    mail = addinv(
        w,
        "player",
        thing(id="t_0", name="chain mail", oclass=ObjClass.ARMOR.value),
    )
    mail.owornmask = W_ARM
    cloak = addinv(
        w, "player", thing(id="t_1", name="leather cloak", oclass=ObjClass.ARMOR.value)
    )
    cloak.owornmask = W_ARMC
    # the worn suffix rides xprname's name (the doname tail)
    assert display_armor(w.hero) == [
        "Armor",
        "a - chain mail (being worn)",
        "b - leather cloak (being worn)",
    ]
    ring = addinv(
        w,
        "player",
        thing(id="t_2", name="ring of protection", oclass=ObjClass.RING.value),
    )
    ring.owornmask = W_RINGR
    # the ring's slot suffix rides xprname's name (the doname tail)
    assert display_rings(w.hero) == ["Rings", "c - ring of protection (on right hand)"]
    amul = addinv(
        w,
        "player",
        thing(id="t_3", name="Amulet of Yendor", oclass=ObjClass.AMULET.value),
    )
    amul.owornmask = W_AMUL
    assert display_amulet(w.hero) == ["Amulets", "d - Amulet of Yendor (around neck)"]


def test_count_buc_is_the_c_count():
    """C: count_buc (3593-3621): the per-state count over the pack --
    the coin arm (3606-3611: gold counts as UNCURRED, or UNKNOWN under
    flags.goldX), the bknown arm (3612-3618: unknown when !bknown,
    then the BUC states).  The Cleric bknown write (3600-3601) has its
    own pin below."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(
            id="t_0",
            name="gold piece",
            quan=5,
            oclass=ObjClass.COIN.value,
        ),
    )
    sword = addinv(
        w,
        "player",
        thing(id="t_1", name="sword", oclass=ObjClass.WEAPON.value, bknown=True),
    )
    sword.blessed = True
    dagger = addinv(
        w, "player", thing(id="t_2", name="dagger", oclass=ObjClass.WEAPON.value)
    )
    dagger.blessed = True  # blessed but NOT bknown
    assert count_buc(w, w.hero, BUC_BLESSED) == 1  # the sword only
    assert count_buc(w, w.hero, BUC_UNCURSED) == 1  # the gold (default)
    assert count_buc(w, w.hero, BUC_UNKNOWN) == 1  # the dagger
    assert count_buc(w, w.hero, BUC_UNKNOWN, goldx=True) == 2  # gold joins
    # the filter arm (3602-3604)
    assert (
        count_buc(w, w.hero, BUC_UNCURSED, filter_func=lambda it: it.oclass == 2) == 0
    )


def test_tally_bucx_is_the_c_six_out_parameters():
    """C: tally_BUCX (3625-3662): every state at once.  C's ocp is
    dropped (always 0 in C -- its own comment, 3631-3636).  justpicked
    is C's ``jcp``: the ``pickup_prev`` count (3642-3643), counted for
    EVERY item -- the coin included -- before the coin branch.  addinv
    marks what it adds (invent.c 1142), so the three items here all
    read just-picked."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(id="t_0", name="gold piece", quan=5, oclass=ObjClass.COIN.value),
    )
    addinv(
        w,
        "player",
        thing(
            id="t_1",
            name="sword",
            oclass=ObjClass.WEAPON.value,
            bknown=True,
            cursed=True,
        ),
    )
    addinv(w, "player", thing(id="t_2", name="dagger", oclass=ObjClass.WEAPON.value))
    tally = tally_bucx(w, w.hero)
    assert tally.uncursed == 1  # the gold
    assert tally.cursed == 1  # the sword
    assert tally.unknown == 1  # the dagger (no bknown)
    assert tally.blessed == 0
    # C 1142: addinv sets pickup_prev on every item it adds -- the jcp
    # count is 3, the COIN included (3642-3643 sits before the coin arm)
    assert tally.justpicked == 3
    # clearing the flag drops the count (C's reset_justpicked arm)
    w.hero.inventory[0].pickup_prev = False
    assert tally_bucx(w, w.hero).justpicked == 2


def _cleric_role() -> int:
    """The ROLES index of the Priest role (C's PM_CLERIC)."""
    from core.role import PM_CLERIC, ROLES

    return next(i for i, r in enumerate(ROLES) if r.mnum == PM_CLERIC)


def test_count_buc_cleric_forces_bknown_before_the_filter():
    """C: count_buc 3600-3601 -- ``if (Role_if(PM_CLERIC)) list->bknown
    = (list->oclass != COIN_CLASS);``.  A priest(ess) reads every
    non-coin item's BUC state for free, and the write lands BEFORE the
    filterfunc test (3600-3601 precede 3603-3604), so an item the
    filter excludes is marked too.  The ``!= COIN_CLASS`` half leaves
    the coin's bknown alone."""
    w = make_world()
    gold = addinv(
        w,
        "player",
        thing(id="t_0", name="gold piece", quan=5, oclass=ObjClass.COIN.value),
    )
    sword = addinv(
        w, "player", thing(id="t_1", name="sword", oclass=ObjClass.WEAPON.value)
    )
    sword.blessed = True
    dagger = addinv(
        w, "player", thing(id="t_2", name="dagger", oclass=ObjClass.WEAPON.value)
    )
    dagger.cursed = True
    # the Wizard hero: both weapons are unknown (the gold reads uncursed)
    assert count_buc(w, w.hero, BUC_UNKNOWN) == 2
    assert count_buc(w, w.hero, BUC_BLESSED) == 0
    # the Cleric: the write forces bknown, so the states are readable
    w.hero_role = _cleric_role()
    assert count_buc(w, w.hero, BUC_BLESSED) == 1
    assert count_buc(w, w.hero, BUC_CURSED) == 1
    assert count_buc(w, w.hero, BUC_UNKNOWN) == 0
    assert sword.bknown is True and dagger.bknown is True
    assert gold.bknown is False
    # the write is BEFORE the filterfunc test: a filter that rejects
    # everything still marks the item
    club = addinv(
        w, "player", thing(id="t_3", name="club", oclass=ObjClass.WEAPON.value)
    )
    assert count_buc(w, w.hero, BUC_UNKNOWN, filter_func=lambda it: False) == 0
    assert club.bknown is True


def test_tally_bucx_cleric_forces_bknown():
    """C: tally_BUCX 3640-3641 -- the same Cleric bknown write, before
    the coin test (so the unknown bucket empties for a priest(ess))."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(id="t_0", name="gold piece", quan=5, oclass=ObjClass.COIN.value),
    )
    sword = addinv(
        w, "player", thing(id="t_1", name="sword", oclass=ObjClass.WEAPON.value)
    )
    sword.blessed = True
    dagger = addinv(
        w, "player", thing(id="t_2", name="dagger", oclass=ObjClass.WEAPON.value)
    )
    dagger.cursed = True
    tally = tally_bucx(w, w.hero)
    assert (tally.blessed, tally.cursed, tally.unknown) == (0, 0, 2)
    w.hero_role = _cleric_role()
    tally = tally_bucx(w, w.hero)
    assert (tally.blessed, tally.cursed, tally.unknown) == (1, 1, 0)
    assert tally.uncursed == 1  # the gold
    # the Cleric write does not touch pickup_prev: the three addinv'd
    # items stay just-picked (C 1142 / 3642-3643)
    assert tally.justpicked == 3


def test_allow_category_cleric_sets_bknown():
    """C: pickup.c 538-539 -- ``if (Role_if(PM_CLERIC) && !obj->bknown)
    set_bknown(obj, 1);``.  The write sits after the no-filter gate
    (527-529) and the coin early answer (535-536), and before the class
    filter's rejection (561-562)."""
    w = make_world()
    sword = typed(O.DAGGER, "f_0", invlet="a")
    gold = typed(O.GOLD_PIECE, "f_1", quan=5, invlet="$")
    w.hero.inventory.extend([sword, gold])
    w.hero_role = _cleric_role()
    # no filter active: the 527-529 gate returns before the write
    assert not allow_category(w, sword, MenuClasses())
    assert sword.bknown is False
    # a class filter: the item is marked even when the class rejects it
    robes = MenuClasses(classes=frozenset({int(ObjClass.ARMOR)}))
    assert not allow_category(w, sword, robes)
    assert sword.bknown is True
    # the state change is visible through the BUC filter: 'U', not 'X'
    assert not allow_category(w, sword, MenuClasses(buc=frozenset({"X"})))
    assert allow_category(w, sword, MenuClasses(buc=frozenset({"U"})))
    # the coin's early answer (535-536) precedes the write: it keeps
    # its bknown (the coin arm never sets it)
    coins = MenuClasses(classes=frozenset({int(ObjClass.COIN)}))
    assert allow_category(w, gold, coins)
    assert gold.bknown is False


def test_count_contents_counts_the_container():
    """C: count_contents (3665-3697): the pieces inside a container --
    nested=True walks the nested containers (C's Has_contents),
    quantity=False counts one per STACK.  The unpaid / shoppy arms
    (3680-3693) need Item.unpaid -- PLAN-SPECIAL-ROOMS -- so the port
    counts everything (C's everything=TRUE arm)."""
    w = make_world()
    box = addinv(w, "player", thing(id="t_0", name="box", oclass=ObjClass.TOOL.value))
    bag = addinv(w, "player", thing(id="t_1", name="bag", oclass=ObjClass.TOOL.value))
    add_to_container(w, box, bag)
    arrows = addinv(
        w,
        "player",
        thing(id="t_2", name="arrow", quan=3, oclass=ObjClass.WEAPON.value),
    )
    add_to_container(w, bag, arrows)
    assert count_contents(w, box) == 4  # the bag + 3 arrows
    assert count_contents(w, box, quantity=False) == 2  # two stacks
    assert count_contents(w, box, nested=False) == 1  # the bag alone
    assert count_contents(w, bag) == 3


def test_collect_obj_classes_is_the_prompt_vocabulary():
    """C: collect_obj_classes (pickup.c 101-118): the DISTINCT class
    glyphs of the list, in walk order (C fills the caller's buffer;
    the port returns the string, the count is len())."""
    w = make_world()
    addinv(w, "player", thing(id="t_0", name="sword", oclass=ObjClass.WEAPON.value))
    addinv(w, "player", thing(id="t_1", name="mail", oclass=ObjClass.ARMOR.value))
    addinv(w, "player", thing(id="t_2", name="dagger", oclass=ObjClass.WEAPON.value))
    # the WEAPON glyph ')' and the ARMOR glyph '[' -- distinct, walk order
    assert collect_obj_classes(w.hero.inventory) == ")" + "["


def test_dotypeinv_resolves_the_classes_and_the_buc_letters():
    """C: dotypeinv (3872-4078), the core half: the empty pack answers
    before the prompt (3890-3893, "You aren't carrying anything."), a
    class glyph resolves to the class's letters (def_char_to_objclass,
    4008) or C's "You have no such objects." (4046-4050), a BUC letter
    rides this_type_only's filter (3839-3869) with its coin arm
    (3845-3849), and choice None asks the front-end to prompt."""
    w = make_world()
    empty = dotypeinv(w.hero)
    assert empty is not None and empty.text == "You aren't carrying anything."
    assert empty.letters == []

    addinv(w, "player", thing(id="t_0", name="sword", oclass=ObjClass.WEAPON.value))
    addinv(
        w,
        "player",
        thing(id="t_1", name="mail", oclass=ObjClass.ARMOR.value),
    )
    addinv(
        w,
        "player",
        thing(id="t_2", name="gold piece", quan=5, oclass=ObjClass.COIN.value),
    )
    # the class glyph arm
    pick = dotypeinv(w.hero, ")")
    assert pick is not None and pick.letters == ["a"] and pick.text == ""
    pick = dotypeinv(w.hero, "=")  # a class the pack holds nothing of
    assert pick is not None and pick.letters == []
    assert pick.text == "You have no such objects."
    # a key that is not a class glyph and not a BUC letter
    pick = dotypeinv(w.hero, "z")
    assert pick is not None and pick.text == "You have no objects."
    # the BUC letters: the gold counts UNCURRED (the default,
    # 3845-3849: gold matches 'U', never 'X', with goldx off).  The
    # hand-built items carry no bknown (the C default), so 'X' finds
    # them only
    pick = dotypeinv(w.hero, "U")
    assert pick is not None and pick.letters == ["$"]
    pick = dotypeinv(w.hero, "X")
    assert pick is not None and pick.letters == ["a", "b"]
    pick = dotypeinv(w.hero, "U", goldx=True)  # gold wants X now
    assert pick is not None and pick.letters == []
    # ...and under flags.goldX the gold joins the unknown arm
    pick = dotypeinv(w.hero, "X", goldx=True)
    assert pick is not None and pick.letters == ["$", "a", "b"]  # walk order


def test_dotypeinv_asks_when_no_choice_was_given():
    """The decision-7 split: choice None is C's "the front-end must
    ask" -- the core returns None and the caller prompts (C's
    yn_function, 3973-3978).  An EMPTY pack answers first (3890-3893)
    even without a choice."""
    w = make_world()
    addinv(w, "player", thing(id="t_0", name="sword", oclass=ObjClass.WEAPON.value))
    assert dotypeinv(w.hero) is None


def test_the_phase_f_listings_render_the_demo_pack():
    """The demo kit's in-use listings: the wielded short sword
    (doprwep), the worn chain mail (doprarm) -- the same xprname shape
    as the `i` list (the Divergences block: the port's class headings).
    """
    import random

    from core.worldgen import new_world

    w = new_world(random.Random(42))
    assert display_wielded(w, w.hero) == ["a - short sword (wielded)."]
    assert display_armor(w.hero) == [
        "Armor",
        "b - chain mail (being worn)",
    ]
    # the demo kit's ring is CARRIED, not worn (worldgen: only the
    # sword is wielded, only the mail worn), so doprring answers its
    # empty line -- the i-list's "e - ring of protection (+1)" is the
    # carried ring, not a worn one
    assert display_rings(w.hero) == ["You are not wearing any rings."]


# ============================================================
# The selection group (phase G, Wave 42 -- C's getobj / ggetobj /
# askchain; the filter vocabulary pickup.c owns)
# ============================================================

from core.invent import (  # noqa: E402  (the phase-G group, appended)
    MenuClasses,
    allow_category,
    any_obj_ok,
    ckunpaid,
    class_letters,
    count_unpaid,
    ggetobj,
    have_nothing_to,
    is_worn_by_type,
    parse_menu_classes,
    select,
    select_many,
    silly_thing,
    this_type_only,
)
from core.mkobj import coarse_otype  # noqa: E402
from core.objects import OBJECTS, O  # noqa: E402  (O = the ObjType alias)


def typed(otyp: int, id: str, **kw) -> Item:
    """A hand-built item of a REAL OBJECTS row (the test_stacking.py
    convention: the otyp / oclass / weight ride the row, so the
    class-glyph and merge rules read the table, not the fixture)."""
    kw.pop("oclass", None)  # the row decides the class, not the fixture
    return Item(
        id=id,
        otype=coarse_otype(otyp),
        name=OBJECTS[otyp].name,
        otyp=otyp,
        oclass=int(OBJECTS[otyp].oclass),
        **kw,
    )


# ------------------------------------------------------------
# select -- decision 7's CORE half of getobj (C 2002-2088)
# ------------------------------------------------------------


def test_select_finds_the_letter_and_answers_c_retry_lines():
    """C: the letter lookup (2002-2005) and getobj's two retry lines:
    "You don't have that object." (2058-2062, the question comes back)
    and "You don't have that many!  You have only N." (2063-2068,
    also a loop).  The pack is NOT ticked by a refusal (PLAN-INVENT
    §6's last trap -- a selection is pure)."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(
            id="s_0", name="dagger", quan=3, oclass=ObjClass.WEAPON.value, invlet="a"
        ),
    )
    ok = select(w, "player", "a", "drop")
    assert ok.item is not None and ok.item.id == "s_0" and ok.text == ""
    miss = select(w, "player", "z", "drop")
    assert miss.item is None
    assert miss.text == "You don't have that object."
    assert miss.again  # C loops on this line
    many = select(w, "player", "a", "drop", count=5)
    assert many.item is None
    assert many.text == "You don't have that many!  You have only 3."
    assert many.again
    assert_item_locations(w)


def test_select_refuses_an_excluded_object_with_silly_thing():
    """C: getobj checks the chosen object ONCE, after the lookup
    (2071-2073): the callback's GETOBJ_EXCLUDE answers silly_thing's
    "That is a silly thing to %s." and returns NULL -- NO retry."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(id="s_0", name="dagger", oclass=ObjClass.WEAPON.value, invlet="a"),
    )
    pick = select(w, "player", "a", "wear", obj_ok=lambda it: False)
    assert pick.item is None
    assert pick.text == "That is a silly thing to wear."
    assert not pick.again


def test_select_refuses_gold_under_an_excluding_callback():
    """C 2007-2014: a coin stack (or the '$' letter) under an
    excluding callback is "You cannot %s gold." -- C's own line, no
    silly_thing."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(id="s_0", name="gold piece", quan=5, oclass=ObjClass.COIN.value),
    )
    pick = select(w, "player", "$", "eat", obj_ok=lambda it: False)
    assert pick.item is None
    assert pick.text == "You cannot eat gold."
    assert not pick.again
    # any_obj_ok (C 1709-1715, do.c's drop callback) accepts it
    ok = select(w, "player", "$", "drop", obj_ok=any_obj_ok)
    assert ok.item is not None and ok.item.id == "s_0"


def test_select_splits_a_count_prefix():
    """C's split_otmp (2075-2087): a partial count splits the stack
    and the returned item is the fresh free CHILD (mkobj.splitobj);
    a count EQUAL to quan leaves the stack whole.  A cursed
    loadstone does not split (splittable, 1662-1668) -- C's
    corpsenm kludge (2083-2085) is dropped with the belief
    bookkeeping."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(id="s_0", name="arrow", quan=5, oclass=ObjClass.WEAPON.value, invlet="a"),
    )
    pick = select(w, "player", "a", "drop", count=2)
    assert pick.item is not None and pick.item.id != "s_0"
    assert pick.item.quan == 2 and pick.item.carrier is None  # the child
    assert pick.quan == 2
    # C leaves the split child FREE (the caller places it -- C's dropx
    # does); the invariant holds once the caller has
    place_object(w, pick.item, HERO_POS, w.lev)
    assert_item_locations(w)
    whole = select(w, "player", "a", "drop", count=3)
    assert whole.item is not None and whole.item.id == "s_0"
    stone = addinv(
        w, "player", typed(O.LOADSTONE, "s_1", cursed=True, quan=2, invlet="b")
    )
    keep = select(w, "player", "b", "drop", count=1)
    assert keep.item is stone  # not splittable -> the stack stays
    assert stone.quan == 2


def test_select_count_rules_for_throw():
    """C 2028-2047: only "throw" accepts counts, and only for gold
    over one at a time; a non-coin stack over its quan answers
    "You only have N and can only throw one at a time.", and a
    1-stack over 1 answers "You can only throw one at a time."
    """
    w = make_world()
    addinv(
        w,
        "player",
        thing(id="s_0", name="dagger", oclass=ObjClass.WEAPON.value, invlet="a"),
    )
    addinv(
        w,
        "player",
        thing(id="s_1", name="arrow", quan=3, oclass=ObjClass.WEAPON.value, invlet="b"),
    )
    addinv(
        w,
        "player",
        thing(id="s_2", name="gold piece", quan=10, oclass=ObjClass.COIN.value),
    )
    over = select(w, "player", "b", "throw", count=5)
    assert over.text == "You only have 3 and can only throw one at a time."
    assert over.again
    # C 2039-2046: cnt <= quan but > 1 on a NON-coin -> the plain
    # "can only throw one at a time." (the dagger is a 1-stack: cnt
    # 2 > quan 1 takes the "You only have 1." arm -- the tail rides
    # quan > 1 only, C 2042-2043)
    one = select(w, "player", "a", "throw", count=2)
    assert one.text == "You only have 1."
    two = select(w, "player", "b", "throw", count=2)
    assert two.text == "You can only throw one at a time."
    # gold over quan: the "and can only throw" tail is NON-coin only
    # (C 2041-2043), so a coin stack says just "You only have 10."
    gold = select(w, "player", "$", "throw", count=12)
    assert gold.text == "You only have 10."
    # C 2039: a count > 1 on a NON-coin is refused even when it fits
    # (the throw code splits a single item anyway) -- a count of 1 or
    # no count is the legal non-coin answer
    ok = select(w, "player", "b", "throw", count=1)
    assert ok.item is not None and ok.quan == 1
    place_object(w, ok.item, HERO_POS, w.lev)  # the split child is free
    assert_item_locations(w)
    plain = select(w, "player", "b", "throw")
    assert plain.item is not None and plain.quan == 0
    # a command without GETOBJ_ALLOWCNT refuses the count outright
    # (C 1940-1942)
    nc = select(w, "player", "a", "drop", count=1, allow_count=False)
    assert nc.text == "No count allowed with this command."
    assert_item_locations(w)


# ------------------------------------------------------------
# silly_thing (C 2093-2131)
# ------------------------------------------------------------


def test_silly_thing_is_the_generic_line_plus_the_amulet_arm():
    """C: the OBSOLETE_HANDLING block is #ifdef'd off, so the live
    arms are the generic silly_thing_to (decl.c 43) and the Amulet's
    "The Amulet doesn't like being called names." (2125-2128, the
    FAKE arm only when NOT known -- a known fake is just silly)."""
    assert silly_thing("zap") == "That is a silly thing to zap."
    real = typed(O.AMULET_OF_YENDOR, "am", oclass=int(ObjClass.AMULET.value))
    assert silly_thing("call", real) == ("The Amulet doesn't like being called names.")
    # the generic line for any other word or object
    assert silly_thing("call", real) != "That is a silly thing to call."
    assert silly_thing("call", thing(id="x", name="stone")) == (
        "That is a silly thing to call."
    )
    fake_known = typed(O.FAKE_AMULET_OF_YENDOR, "fk", known=True)
    assert silly_thing("call", fake_known) == ("That is a silly thing to call.")


# ------------------------------------------------------------
# the filter vocabulary (allow_category / this_type_only / the
# MenuClasses set)
# ------------------------------------------------------------


def test_parse_menu_classes_categorizes_the_letters():
    """C: add_valid_menu_class (pickup.c 479-503): a class glyph sets
    the class filter, B/U/C/X the BUC filter, 'u' the shop filter,
    'P' the picked filter -- 'P' is NOT a BUC letter."""
    # '=' is the RING glyph, 'B'/'X' the BUC letters, 'u' the shop
    mc = parse_menu_classes("=uBX")
    assert mc.classes == frozenset({int(ObjClass.RING)})
    assert mc.buc == frozenset({"B", "X"})
    assert mc.unpaid and not mc.picked
    assert mc.any()
    assert not parse_menu_classes("").any()


def test_allow_category_is_the_filter_ladder():
    """C: allow_category (pickup.c 523-592).  With NO filter active
    NOTHING matches (527-529).  The class list, then the unpaid
    filter (a container holding an unpaid object counts -- C 563-567,
    ckunpaid), then the BUC filter (572-587: the object's own bucx
    letter; COINS are 'U' -- or 'X' under goldX -- whatever else is
    filtered).  The coin special case (535-536): with a CLASS filter
    active a coin is accepted exactly when coins are in the list,
    REGARDLESS of the BUC filter."""
    w = make_world()
    sword = typed(O.DAGGER, "f_0", invlet="a")
    gold = typed(O.GOLD_PIECE, "f_1", quan=5, invlet="$")
    w.hero.inventory.extend([sword, gold])
    # no filter -> nothing matches
    none = MenuClasses()
    assert not allow_category(w, sword, none)
    # the class list
    swords = MenuClasses(classes=frozenset({int(ObjClass.WEAPON)}))
    assert allow_category(w, sword, swords)
    assert not allow_category(w, gold, swords)
    coins = MenuClasses(classes=frozenset({int(ObjClass.COIN)}), buc=frozenset({"B"}))
    # the coin special case: coins in the class list ride even a 'B'
    assert allow_category(w, gold, coins)
    assert not allow_category(w, sword, coins)
    # the BUC filter: an unbknown object is 'X'; the coin is 'U' (the
    # goldX default)
    bucx = MenuClasses(buc=frozenset({"X"}))
    assert allow_category(w, sword, bucx)
    assert not allow_category(w, gold, bucx)
    bucu = MenuClasses(buc=frozenset({"U"}))
    assert allow_category(w, gold, bucu)
    assert not allow_category(w, sword, bucu)
    # the unpaid filter (C 563-567, the container arm through
    # ckunpaid / count_unpaid)
    unpaid_only = MenuClasses(unpaid=True)
    assert not allow_category(w, sword, unpaid_only)
    sword.unpaid = True
    assert allow_category(w, sword, unpaid_only)
    box = addinv(
        w, "player", thing(id="f_2", name="box", oclass=ObjClass.TOOL.value, invlet="b")
    )
    sword.carrier = None
    add_to_container(w, box, sword)
    assert allow_category(w, box, unpaid_only)  # holds the unpaid sword
    # C's count_unpaid recurses through the container (3579-3581):
    # the unpaid sword inside the box counts too
    assert count_unpaid(w, w.hero.inventory) == 2  # the sword + the box
    # ...and ckunpaid reads the container arm
    assert ckunpaid(w, box)
    assert_item_locations(w)


def test_is_worn_by_type_and_this_type_only():
    """C: is_worn_by_type (pickup.c 608-612) = is_worn AND
    allow_category.  this_type_only (invent.c 3839-3869) is
    dotypeinv's callback: the BUC letters with their coin arm, 'P'
    (just picked -- 3843-3844 answers ``pickup_prev``), every other
    spec the plain class comparison."""
    w = make_world()
    mail = typed(O.CHAIN_MAIL, "t_0", invlet="a", bknown=True, cursed=True)
    addinv(w, "player", mail)
    from core.worn import setworn

    setworn(w.hero, mail, W_ARM)
    swords = MenuClasses(classes=frozenset({int(ObjClass.ARMOR)}))
    assert is_worn_by_type(w, mail, swords)
    assert not is_worn_by_type(w, mail, MenuClasses())
    # this_type_only: the BUC arms
    assert this_type_only(mail, "C")
    assert not this_type_only(mail, "B")
    assert this_type_only(mail, "U") is False
    gold = typed(O.GOLD_PIECE, "t_1", quan=5, invlet="$")
    assert this_type_only(gold, "U")
    assert not this_type_only(gold, "X")
    assert this_type_only(gold, "X", goldx=True)
    # 'P' answers pickup_prev (3843-3844): the addinv'd mail is
    # just-picked (invent.c 1142), and clearing the flag answers False
    assert this_type_only(mail, "P")
    mail.pickup_prev = False
    assert not this_type_only(mail, "P")
    # the class-glyph arm
    assert this_type_only(mail, "[")
    assert not this_type_only(mail, "(")  # rings
    assert not this_type_only(mail, "z")  # no such class


def test_have_nothing_to_is_the_getobj_give_up_line():
    """C 1912-1914, the inaccess counter's "else " arm."""
    assert have_nothing_to("wear") == "You don't have anything to wear."
    assert have_nothing_to("wear", inaccess=True) == (
        "You don't have anything else to wear."
    )


# ------------------------------------------------------------
# class_letters / ggetobj / select_many (C 2201-2541)
# ------------------------------------------------------------


def test_class_letters_is_the_prompt_vocabulary():
    """C: ggetobj's ilets[] (2233-2258): the class glyphs, then 'u'
    when anything is unpaid, the BUC letters whose count_buc is
    non-zero, then 'a', 'i', 'm'.  A hand-built pack has no bknown
    (the C default), so 'X' rides; the gold counts UNCURRED."""
    w = make_world()
    addinv(w, "player", typed(O.DAGGER, "c_0", invlet="a"))
    addinv(w, "player", typed(O.CHAIN_MAIL, "c_1", invlet="b"))
    addinv(w, "player", typed(O.GOLD_PIECE, "c_2", quan=5))
    # the gold's '$' letter sorts FIRST (the pack is letter-ordered),
    # so its '$' glyph leads; the walk order is the pack's
    assert class_letters(w, w.hero) == "$)[ UXaim"
    # an unpaid item adds the 'u'
    w.hero.inventory[0].unpaid = True
    assert "u" in class_letters(w, w.hero)


def test_ggetobj_parses_the_kind_answer():
    """C: ggetobj's answer loop (2297-2349): 'a' the all-flag, 'm'
    the menu request, the category letters, a class glyph joins the
    class list (de-duplicated), and any other letter is C's "You
    don't have any %c's." (2341).  Spaces are skipped (2300-2301)."""
    w = make_world()
    mon = w.hero
    kind = ggetobj(w, mon, "= =a")
    assert kind.classes == [int(ObjClass.RING)]  # de-duplicated ('=')
    assert kind.allflag and kind.mc is None
    kind = ggetobj(w, mon, "m")
    assert kind.menu
    kind = ggetobj(w, mon, "BUCXPu")
    assert kind.mc is not None
    assert kind.mc.buc == frozenset({"B", "U", "C", "X"})
    assert kind.mc.picked and kind.mc.unpaid
    kind = ggetobj(w, mon, "q")
    assert kind.lines == ["You don't have any q's."]


def test_select_many_walks_the_pack_and_answers_the_tails():
    """C: ggetobj + askchain (2201-2541) as the PURE half: the empty
    pack answers "You have nothing to %s." (2215-2219); the filters
    (class / BUC) and obj_ok narrow the walk; the 'm' answer is the
    menu request (C's -2 / -3, no port widget); and the tail lines
    are C's own (2530-2533): "That was all." after any answered or
    declined item, "No applicable objects." when nothing was
    applicable."""
    w = make_world()
    empty = make_world()
    out = select_many(empty, "player", word="drop")
    assert out.picks == [] and out.lines == ["You have nothing to drop."]

    addinv(w, "player", typed(O.DAGGER, "m_0", invlet="a"))
    addinv(w, "player", typed(O.CHAIN_MAIL, "m_1", invlet="b"))
    addinv(w, "player", typed(O.WAN_TELEPORTATION, "m_2", invlet="c"))
    # the class filter: only the weapons
    out = select_many(w, "player", answer=")", word="drop")
    assert [it.id for it, _ in out.picks] == ["m_0"]
    # the all-flag skips the questions
    out = select_many(w, "player", answer="a", word="drop")
    assert [it.id for it, _ in out.picks] == ["m_0", "m_1", "m_2"]
    # the chooser: y / n / count / q / a
    out = select_many(
        w,
        "player",
        word="drop",
        choose=lambda it: "y" if it.id == "m_0" else "n",
    )
    assert [it.id for it, _ in out.picks] == ["m_0"]
    assert out.lines[-1] == "That was all."
    # C 2530-2533: every item DECLINED still counts as dud -> "That
    # was all."; "No applicable objects." only when NOTHING was even
    # asked about (the rings filter matches nothing)
    out = select_many(w, "player", word="drop", choose=lambda it: "n")
    assert out.picks == [] and out.lines == ["That was all."]
    out = select_many(w, "player", answer="(", word="drop", choose=lambda it: "y")
    assert out.picks == [] and out.lines == ["No applicable objects."]
    out = select_many(w, "player", word="drop", choose=lambda it: "q")
    assert out.picks == []
    # the count answer rides the pair (C's '#' arm, 2475-2487)
    out = select_many(
        w,
        "player",
        answer=")",
        word="drop",
        choose=lambda it: "2" if it.id == "m_0" else "n",
    )
    assert out.picks == [(w.items["m_0"], 2)]
    # mx caps the walk (C's 2509-2510)
    out = select_many(w, "player", answer="a", word="drop", mx=2)
    assert len(out.picks) == 2
    # the menu answer
    out = select_many(w, "player", answer="m", word="drop")
    assert out.menu and out.picks == []
    assert_item_locations(w)


def test_selection_refusals_do_not_tick_the_world():
    """PLAN-INVENT §6's last trap: a refusal is a line, never a turn --
    a failed select / select_many leaves the pack AND the turn count
    untouched (the core functions touch neither by construction; the
    pin is that nothing raised and nothing moved)."""
    w = make_world()
    addinv(
        w,
        "player",
        thing(id="q_0", name="dagger", oclass=ObjClass.WEAPON.value, invlet="a"),
    )
    turn = w.turn
    select(w, "player", "z", "drop")
    select(w, "player", "a", "wear", obj_ok=lambda it: False)
    select_many(w, "player", answer=",", word="drop")
    assert w.turn == turn
    assert len(w.hero.inventory) == 1


# ============================================================
# The just-picked state (Wave 229 -- C's obj->pickup_prev)
# ============================================================

from core.invent import merged as _merged  # noqa: E402
from core.mkobj import splitobj  # noqa: E402


def test_addinv_and_freeinv_write_pickup_prev():
    """C: invent.c 1142 -- addinv's `added:` label sets
    ``obj->pickup_prev = 1`` -- and 1406: freeinv clears it.  A fresh
    object is born clear (mkobj.c 1195, the mksobj default)."""
    w = make_world()
    sword = typed(O.SHORT_SWORD, "t_0")
    assert sword.pickup_prev is False  # C's mksobj default (1195)
    addinv(w, "player", sword)
    assert sword.pickup_prev is True
    freeinv(w, "player", sword)
    assert sword.pickup_prev is False


def test_the_merge_arms_keep_the_just_picked_flag():
    """C: 1142 marks the merge SURVIVOR too (C's `obj` is the survivor
    after ``merged(&otmp, &obj)``), and 847-848: a just-picked stack
    merged into a HERO-pack survivor (``otmp->where == OBJ_INVENT``)
    hands its flag over -- a monster's pack (OBJ_MINVENT) does not."""
    w = make_world()
    carried = addinv(w, "player", typed(O.DAGGER, "d_0"))
    carried.pickup_prev = False  # no longer "just picked up"
    newcomer = typed(O.DAGGER, "d_1")
    addinv(w, "player", newcomer)  # merges into `carried`
    assert carried.quan == 2
    assert carried.pickup_prev is True  # C 1142 on the survivor

    # merged() alone: the 847-848 hand-over, gated on the hero's pack
    w2 = make_world()
    survivor = addinv(w2, "player", typed(O.DAGGER, "d_2"))
    survivor.pickup_prev = False
    just = typed(O.DAGGER, "d_3")
    just.pickup_prev = True
    just.carrier = "player"
    just.invlet = "b"
    w2.hero.inventory.append(just)
    w2.items[just.id] = just
    assert _merged(w2, survivor, just) is True
    assert survivor.quan == 2 and survivor.pickup_prev is True

    # a monster's pack: otmp->where is OBJ_MINVENT, so no hand-over
    from conftest import make_monster

    w3 = make_world(monsters=[make_monster(kind="orc", pos=(8, 4))])
    orc = w3.actors["orc_0"]
    monster_survivor = addinv(w3, "orc_0", typed(O.DAGGER, "d_4"))
    # addinv_core0 is C's HERO function: a monster's pack (add_to_minv)
    # never writes pickup_prev
    assert monster_survivor.pickup_prev is False
    monster_just = typed(O.DAGGER, "d_5")
    monster_just.pickup_prev = True
    monster_just.carrier = "orc_0"
    monster_just.invlet = "b"
    orc.inventory.append(monster_just)
    w3.items[monster_just.id] = monster_just
    assert _merged(w3, monster_survivor, monster_just) is True
    assert monster_survivor.pickup_prev is False


def test_splitobj_child_is_not_just_picked():
    """C: mkobj.c 478 -- ``otmp->pickup_prev = 0``: the split-off
    portion is a fresh object and is NOT just-picked; the parent keeps
    its own flag (C copies the struct, then clears the child)."""
    w = make_world()
    stack = addinv(w, "player", typed(O.DAGGER, "d_0", quan=3))
    assert stack.pickup_prev is True
    child = splitobj(w, stack, 1)
    assert stack.pickup_prev is True
    assert child.pickup_prev is False


def test_allow_category_picked_filter_is_the_last_gate():
    """C: pickup.c 588-589 -- ``if (gp.picked_filter &&
    !obj->pickup_prev) return FALSE;``: the last gate of the ladder, so
    the 'P' filter rejects an item that is not just-picked whatever
    else matched -- and the other gates still reject a just-picked item
    that fails them."""
    w = make_world()
    sword = addinv(w, "player", typed(O.DAGGER, "f_0", invlet="a"))
    picked = MenuClasses(picked=True)
    assert parse_menu_classes("P").picked
    assert allow_category(w, sword, picked)  # addinv marked it (1142)
    sword.pickup_prev = False
    assert not allow_category(w, sword, picked)
    sword.pickup_prev = True
    armor_only = MenuClasses(classes=frozenset({int(ObjClass.ARMOR)}), picked=True)
    assert not allow_category(w, sword, armor_only)


def test_dotypeinv_P_lists_the_just_picked_letters():
    """C: dotypeinv's 'P' arm -- the prompt vocabulary offers 'P' only
    when tally_BUCX's justpicked count is non-zero (3946-3947), the
    filter is this_type_only's pickup_prev answer (3843-3844) and the
    empty answer rides the switch's after phrase (4032-4034): the
    "You have no objects that were just picked up." line."""
    w = make_world()
    addinv(w, "player", typed(O.DAGGER, "t_0", invlet="a"))
    addinv(w, "player", typed(O.CHAIN_MAIL, "t_1", invlet="b"))
    pick = dotypeinv(w.hero, "P")
    assert pick is not None and pick.letters == ["a", "b"] and pick.text == ""
    w.hero.inventory[1].pickup_prev = False
    pick = dotypeinv(w.hero, "P")
    assert pick is not None and pick.letters == ["a"]
    w.hero.inventory[0].pickup_prev = False
    pick = dotypeinv(w.hero, "P")
    assert pick is not None and pick.letters == []
    assert pick.text == "You have no objects that were just picked up."


def test_the_new_game_kit_is_not_just_picked():
    """C allmain.c 70: ``reset_justpicked(gi.invent)`` right after the
    starting gear -- C's ini_inv fills the pack through addinv
    (u_init.c 1355), which marks every piece just-picked (invent.c
    1142), and the moveloop preamble clears the flags again."""
    import random

    from core.worldgen import new_world

    w = new_world(random.Random(42))
    assert w.hero.inventory  # the kit is there ...
    assert all(not it.pickup_prev for it in w.hero.inventory)  # ... unmarked
