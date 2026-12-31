"""The heart of the architecture: one function advances the game.

    step(world, command, rng) -> list[Event]

This is the ONLY entry point for gameplay.  State may only change
through this function (which delegates to the systems in this package).
There is no broadcast bus, no global state, and no I/O.
"""

from __future__ import annotations

from typing import Generator, List, Optional, Tuple

from .commands import (
    ApplyCommand,
    CastCommand,
    CloseCommand,
    Command,
    ContainerCommand,
    DipCommand,
    DropCommand,
    EatCommand,
    EngraveCommand,
    FireCommand,
    KickCommand,
    ListCommand,
    LookCommand,
    MoveCommand,
    OfferCommand,
    PayCommand,
    PickupCommand,
    PrayCommand,
    QuaffCommand,
    QuiverCommand,
    ReadCommand,
    RideCommand,
    SearchCommand,
    StairsCommand,
    SwapCommand,
    TakeOffAllCommand,
    TakeOffCommand,
    TalkCommand,
    TeleportCommand,
    ThrowCommand,
    TwoWeaponCommand,
    WearCommand,
    WieldCommand,
    ZapCommand,
)
from .apply import doapply
from .detect import autosearch, dosearch
from .hack import nomul, unmul
from .ball import drag_ball, move_bc, punished
from .attrib import exerchk
from .teleport import dotele
from .doors import close_door, open_door
from .engrave import doengrave
from .drop import doddrop
from .energy import tick_energy
from .polymorph import tick_polymorph
from .events import Event, GameOverEvent, MessageEvent
from .hacklib import (
    dist2,
    distmin,
    is_asleep,
    is_fainted,
    is_stuck,
    is_stunned,
    is_stoned,
)
from .hunger import eat_food, tick_hunger
from .spells import age_spells
from .kick import dokick
from .mhitu import mattacku
from .mondata import is_hider, ranged_attk
from .monmove import (
    MMOVE_MOVED,
    mmove,
    monster_pickup_hook,
    monster_search_hook,
    refill_movement,
    set_mon_lastmove,
)
from .monst import AT_WEAP, LOW_PM
from .occupation import run_occupation
from .pickup import after_hero_move, dolook, doloot, encumber_msg, pickup, use_container
from .potions import dodip, dodrink
from .priest import do_offer, do_pray, intemple
from .region import run_regions
from .rings import tick_rings
from .scrolls import read_scroll
from .shk import block_door, do_pay, paybill, talk, track_shop
from .stairs import go_stairs
from .steed import current_steed, doride, exercise_steed
from .throw import dofire, dothrow
from .uhitm import uhitm
from .rules import (
    apply_damage,
    is_polymorphed,
    melee_attack,
    process_events,
    regen_hp,
    run_effects,
    tick_actor,
)
from .spells import cast_spell
from .traps import check_traps
from .timeout import nh_timeout
from .types import (
    DamageType,
    Monster,
    Pos,
    RoomType,
    TerrainType,
    TrapType,
    World,
    is_door,
    you,
)
from .vision import m_can_see_u, vision_recalc
from .weapon import BOLT_LIM
from .track import settrack
from .wield import dotwoweapon, dowield, doquiver_core, doswapweapon
from .worn import can_wear, doddoremarm, dotakeoff, dowear
from .zap import use_wand
from .were import were_change, you_were


def step(world: World, cmd: Command, rng) -> List[Event]:
    if world.over:
        return []

    if isinstance(cmd, ListCommand):
        # A listing is a render, not a turn (C: ddoinv / dotypeinv return
        # ECMD_OK, so the clock does not advance).  The console answers
        # it from core.invent's formatters before step is ever called;
        # the guard is here so that the "costs nothing" rule holds for
        # any front-end, and so a test can assert it (PLAN-INVENT.md §6:
        # a plain `i` must not tick the world).
        return []

    if isinstance(cmd, LookCommand):
        # C: ':' -> dolook (invent.c 4370-4383) -- an explicit look is
        # ECMD_OK too (the clock does not advance), but unlike a
        # listing its LINES come out of the core (the "You see here ...
        # report), so step answers it with the events and no turn
        # (PLAN-PICKUP.md phase E).  The front-ends print the lines
        # without stepping.
        return dolook(world)

    # C: a wear refusal is ECMD_OK -- canwearobj answers 0 and the command
    # returns before anything moves (do_wear.c 2225-2226): no per-turn
    # upkeep, no monster turn, no clock.  The check up front (the same
    # can_wear() dowear gates on) so a refused wear leaves the world
    # exactly as it was but for the message.
    if isinstance(cmd, WearCommand):
        mon = world.hero
        refused = None
        item = world.items.get(cmd.item_id)
        if item is not None and item.carrier == mon.id:
            refused = can_wear(world, mon, item)
        if refused is not None:
            return [MessageEvent(refused)]

    hero = world.hero
    # the unconsciousness gate (C: gm.multi / Sleeping): an asleep,
    # fainted or STUNNED hero takes no action (the fainted half is the
    # hunger port, PLAN-HUNGER.md decision 3; the stunned half is C's
    # nomul(-duration) occupation -- make_stunned, potion.c 106-131 --
    # which also suspends the autosearch hook below, C allmain.c 343).
    # The movement multiplier itself (C's ``gm.multi == 0`` action gate,
    # allmain.c 533-537) is read AFTER the per-turn countdown below.
    # (the petrifying hero is the same gate: C's stoned_dialogue case 3
    # nomul(-3) occupation, timeout.c 163-171 -- a stoned hero cannot
    # act either)
    was_asleep = (
        is_asleep(hero) or is_fainted(hero) or is_stunned(hero) or is_stoned(hero)
    )
    events: List[Event] = []

    # --- player turn ---
    # C: run_regions() from nh_timeout (allmain.c's moveloop timeout
    # block) -- the gas clouds age, expire and hurt BEFORE the hero's
    # action (the port's per-turn upkeep; the Wave-131 gas-cloud wave)
    events += run_regions(world, rng)
    # C: nh_timeout's polymorph timer half (timeout.c 641-648): the
    # mtimedone decrement + the rehumanize at 0 (PLAN-POLYMORPH.md
    # phase D item 8).  Draw-free for a non-polymorphed hero.
    events += tick_polymorph(world, "player", rng)
    events += tick_actor(world, "player", rng)
    # the hero's per-turn hit-point regeneration (C: allmain.c 288-296's
    # "maybe heal" block -> regen_hp, after nh_timeout and before
    # regen_pw) -- the hero heals (ulevel + CON)% of the time while hurt,
    # plus the guaranteed +1 of a regeneration ring; silent, and the
    # rn2(100) roll is spent on every hurt turn (allmain.c 665-671)
    events += regen_hp(world, rng)
    events += tick_energy(world, world.turn + 1, rng)
    # per-turn ring effects (C: the RIN_* cases of allmain.c) -- the ring
    # half of the upkeep, after the status tick
    events += tick_rings(world, "player", rng)
    # C: allmain.c 328-330 -- the lycanthropy-change lottery: a hero
    # whose u.ulycn is set (and who is not polymorphed) has a
    # 1-in-(80 - 20*night) chance per turn to change (core.were).
    # DRAW-FREE while u.ulycn is NON_PM (the demo hero), so the pinned
    # draw streams are untouched.
    if you(hero).ulycn >= LOW_PM and not is_polymorphed(hero):
        if rng.randint(1, 80 - (20 if world.night else 0)) == 1:
            events += you_were(world, "player", rng)
    # per-turn hunger (C: gethungry() from the main loop, once per
    # round -- it runs while fainted / asleep too, that is how a
    # faint deepens into starvation)
    events += tick_hunger(world, "player", rng)
    # C: age_spells() from the moveloop (spell.c 668-682, the hero's
    # per-turn spell-knowledge decay): every live memory slot's
    # retention is decremented.  Hero-only (the C comment at 672-677:
    # the hero's speed / rest / conscious status does not alter the
    # loss); draw-free.  C's allmain.c order: the gethungry at 355,
    # the exerchk at 357 -- age_spells rides between them.
    age_spells(world)
    # C: exerchk() from the per-turn block (allmain.c 357, after the
    # gethungry at 355): the attribute-exercise accumulation (exerper)
    # and the every-800-1000-move attribute test (core.attrib, Wave
    # 205).  Draw-free while no exercise has accumulated and the
    # status checks are quiet.
    events += exerchk(world, rng)
    # C: the moveloop clears u.umoved before the next command is read
    # (allmain.c 514); regen_hp above has just read the finished turn's
    # value (the encumbrance gate at allmain.c 636)
    world.hero_moved = False
    if not world.hero.alive:
        return _finish(world, events)
    # C allmain.c 380-389: when immobile, the count is in turns -- the
    # movement multiplier runs towards zero in the per-turn block and
    # ``unmul`` ("You can move again." / the stored nomovemsg) fires on
    # the turn the counter reaches it.  C's placement is the per-turn
    # block's tail (after exerchk, 357), and the hero acts that same
    # turn (allmain.c 533-537's ``else if (gm.multi == 0) rhack(0)``),
    # which is why the gate below reads the counter AFTER the step.
    # ``multi_before`` is the value C's autosearch hook sees: that gate
    # sits at 343-345, ABOVE the countdown.
    multi_before = world.multi
    if world.multi < 0:
        world.multi += 1
        if world.multi == 0:
            events += unmul(world)
    if not was_asleep and world.multi == 0:
        if world.occupation is not None:
            # A long-duration task consumes the whole turn (C: the
            # moveloop's `if (gm.multi >= 0 && go.occupation)` block,
            # allmain.c:486): the command is dropped (C queues it for
            # later; the demo is one command per turn), the task ticks
            # (run_occupation also runs the C monster_nearby()
            # interruption check after the tick), and the per-turn
            # upkeep above (the hunger included) already ran -- the C
            # order (the per-hero-time things before the occupation
            # block).  A fainted / asleep hero suspends the task (the
            # gm.multi >= 0 half of the C guard).
            events += run_occupation(world, rng)
        elif isinstance(cmd, MoveCommand):
            if is_stuck(world.hero):
                events.append(MessageEvent("🕸️ You are stuck and cannot move."))
            else:
                events += _do_move(world, "player", cmd.dx, cmd.dy, rng)
        elif isinstance(cmd, ZapCommand):
            events += use_wand(
                world, "player", cmd.wand_type, cmd.direction, rng, cmd.dz
            )
        elif isinstance(cmd, QuaffCommand):
            # C: dodrink (potion.c 525-615) -- the #quaff command.  The
            # phase-A dispatcher (dopotion -> PEFFECTS) is the effect
            # path; the old quaff() ladder stays for the demo's
            # PotionType axis (the existing test_potions.py pins).
            events += dodrink(world, "player", cmd.item_id, rng)
        elif isinstance(cmd, DipCommand):
            # C: '#dip' -> dodip (potion.c 2266-2372; PLAN-ITEMS phase
            # B) -- the two object ids come from the front-end's getobj
            # answers.  The fountain / sink / pool arms are named skips
            # in core.potions.dodip; potion_dip's ``spent`` flag is C's
            # ECMD_TIME / ECMD_OK split (the Klein-bottle / hands
            # refusals spend no turn, the ApplyCommand.confirm
            # precedent).
            _dip_events, _dip_spent = dodip(
                world, "player", cmd.obj_id, cmd.potion_id, rng
            )
            if not _dip_spent:
                return events + _dip_events  # C: ECMD_OK -- no turn
            events += _dip_events
        elif isinstance(cmd, EatCommand):
            events += eat_food(world, "player", cmd.item_id, rng)
        elif isinstance(cmd, CastCommand):
            events += cast_spell(
                world, "player", cmd.book_id, cmd.direction, rng, cmd.coord
            )
        elif isinstance(cmd, ReadCommand):
            # C: doread; ``cmd.coord`` is the getpos answer the
            # front-end asked for a coordinate-prompting scroll and
            # ``cmd.answer`` the getlin line for a genocide scroll
            events += read_scroll(
                world, "player", cmd.item_id, rng, cmd.coord, cmd.answer
            )
        elif isinstance(cmd, WearCommand):
            events += dowear(world, "player", cmd.item_id, rng)
        elif isinstance(cmd, TakeOffCommand):
            events += dotakeoff(world, "player", cmd.item_id, rng)
        elif isinstance(cmd, PickupCommand):
            # C: 'g' -> dopickup -> pickup(0); ',' -> the whole pile
            # (PLAN-PICKUP.md phase A: the what argument, 0 = topmost,
            # 1 = everything on the square)
            events += pickup(world, "player", rng, 1 if cmd.all else 0)
        elif isinstance(cmd, ContainerCommand):
            # C: 'l' -> doloot -> use_container (src/pickup.c;
            # PLAN-PICKUP.md phases C + D, decision 5).  The container
            # is a carried letter (l<letter>) -- use_container direct --
            # or the floor container the direction resolved: the C walk
            # (doloot_core, 2181-2353 -- the check_capacity / reach
            # gates, the refusals; (0, 0) is the hero's own square,
            # C's getdir SELF)
            cont = world.items.get(cmd.item_id) if cmd.item_id else None
            if cont is not None and cont.carrier == "player":
                events += use_container(world, world.hero, cont, cmd.action, cmd.put_id)
            else:
                events += doloot(world, cmd.dx, cmd.dy, cmd.action, cmd.put_id, rng)
        elif isinstance(cmd, WieldCommand):
            # C: 'w' -> dowield (src/wield.c; PLAN-DROP.md phase C) --
            # item_id None is the hands entry (unwield)
            events += dowield(world, "player", cmd.item_id, rng)
        elif isinstance(cmd, DropCommand):
            # C: 'd' / 'D' -> dodrop / doddrop (src/do.c; PLAN-DROP.md
            # phases A + B) -- one turn for the whole batch
            events += doddrop(world, "player", cmd.items, rng, cmd.force)
        elif isinstance(cmd, SwapCommand):
            # C: 'x' -> doswapweapon (src/wield.c; PLAN-DROP.md phase D)
            events += doswapweapon(world, "player", rng)
        elif isinstance(cmd, QuiverCommand):
            # C: 'Q' -> dowieldquiver -> doquiver_core (src/wield.c;
            # PLAN-DROP.md phase D) -- item_id None empties the quiver
            events += doquiver_core(world, "player", cmd.item_id, rng)
        elif isinstance(cmd, TwoWeaponCommand):
            # C: '#twoweapon' -> dotwoweapon (src/wield.c; PLAN-DROP.md
            # phase E) -- the console's 'X' key
            events += dotwoweapon(world, "player", rng)
        elif isinstance(cmd, TakeOffAllCommand):
            # C: 'A' -> doddoremarm (src/do_wear.c; PLAN-DROP.md
            # phase F) -- one turn for the whole loop
            events += doddoremarm(world, "player", rng)
        elif isinstance(cmd, StairsCommand):
            events += go_stairs(world, cmd.up, rng)
        elif isinstance(cmd, CloseCommand):
            events += close_door(
                world, (world.hero.pos[0] + cmd.dx, world.hero.pos[1] + cmd.dy), rng
            )
        elif isinstance(cmd, SearchCommand):
            # C: 's' -> dosearch (src/detect.c; core.detect) -- the 3x3
            # ring: secret doors, secret corridors, unseen traps
            events += dosearch(world, rng)
        elif isinstance(cmd, RideCommand):
            # C: '#ride' -> doride (src/steed.c 177-193) -- mount the
            # adjacent monster, or dismount when already riding
            events += doride(world, cmd.dx, cmd.dy, rng)
        elif isinstance(cmd, TeleportCommand):
            # C: '#teleport' -> dotele (src/teleport.c 1033-1162).
            # ``destination`` is C's getlin answer for the controlled
            # level teleport (PLAN-ITEMS phase P); ``trigger`` is C's
            # y_n answer for the level-teleporter trap under the hero
            # (C 1046-1053).
            # the TrapDestroyedEvent (level_tele_trap's deltrap) is an
            # intent: process_events applies it through the choke point
            # (the producer pattern, ARCHITECTURE.md)
            events += process_events(
                world,
                dotele(world, rng, destination=cmd.destination, trigger=cmd.trigger),
                rng,
            )
        elif isinstance(cmd, KickCommand):
            # C: '#kick' -> dokick (src/dokick.c; PLAN-KICK.md phase A)
            # -- the producer emits its DamageEvent intents (the
            # kickdmg / kick_ouch damage, the thitmonst hand-off), the
            # choke point applies them (the dothrow pattern).  The
            # polymorph kick-attack loop (Wave 134) may return a
            # GENERATOR instead (the _mdamagem reuse needs the
            # yield-to-apply protocol): run_effects pumps it through
            # the same choke point (the mhitm pattern).  `cmd.confirm`
            # is C's "Kick your steed?" yn answer (dokick.c 1274,
            # Wave 276) -- only the mounted hero's front-end asks it;
            # False is C's ECMD_OK (the direction keystroke cancelled,
            # no turn), so the step skips the clock for it too.
            if cmd.confirm is False and you(world.hero).usteed is not None:
                return events  # C: ECMD_OK -- no turn, no clock tick
            _kick = dokick(world, "player", cmd.dx, cmd.dy, rng, cmd.confirm)
            if isinstance(_kick, Generator):
                _bits, _kick = run_effects(world, _kick, rng)
            events += process_events(world, _kick, rng)
        elif isinstance(cmd, ApplyCommand):
            # C: 'a' -> doapply (src/apply.c 4214-4426; PLAN-APPLY phase
            # 0) -- the dispatcher skeleton: the lock-tool branch
            # (apply.c 4286-4290) routes through core.lock.pick_lock
            # (the picklock occupation, the eat pattern); every other
            # class answers C's default refusal ("Sorry, I don't know
            # how to use that.") until its phase lands.  doapply's
            # ECMD_OK early-outs (nohands / check_capacity) spend NO
            # turn -- the KickCommand.confirm precedent: return before
            # the clock.
            _apply_events, _spent = doapply(
                world,
                "player",
                cmd.item_id,
                cmd.dx,
                cmd.dy,
                rng,
                cmd.confirm,
                cmd.paper_id,
                cmd.write_text,
            )
            if not _spent:
                return events + _apply_events  # C: ECMD_OK / ECMD_FAIL
            events += _apply_events
        elif isinstance(cmd, EngraveCommand):
            # C: 'E' -> doengrave (src/engrave.c 961-1285; PLAN-ITEMS
            # phase F wave F2) -- the engrave command: the stylus +
            # the typed line ride in the command (the front-end asked
            # them); the engraving itself runs as the
            # core.engrave._engrave_occupation generator (the eat /
            # dig occupation pattern).  doengrave's ECMD_OK / ECMD_FAIL
            # early-outs (the u_can_engrave gate, the getobj cancel,
            # the altar / grave arms, C's 'q' Never mind) spend NO turn
            # -- the same before-the-clock return as the apply arm.
            _eng_events, _eng_spent = doengrave(
                world,
                "player",
                cmd.stylus_id,
                cmd.text,
                rng,
                cmd.confirm,
            )
            if not _eng_spent:
                return events + _eng_events  # C: ECMD_OK / ECMD_FAIL
            events += _eng_events
        elif isinstance(cmd, PrayCommand):
            events += do_pray(world)
        elif isinstance(cmd, OfferCommand):
            events += do_offer(world)
        elif isinstance(cmd, PayCommand):
            events += do_pay(world, rng)
        elif isinstance(cmd, TalkCommand):
            # C: '#talk' -> dotal, the shopkeeper half (core.shk.talk)
            # -- the lone `t` is C's own throw key now (PLAN-THROW.md
            # phase B; the move is the keymap commit of §3.8)
            events += talk(world, rng)
        elif isinstance(cmd, ThrowCommand):
            # C: 't' -> dothrow (src/dothrow.c; PLAN-THROW.md phase B).
            # Wave 262: dothrow is a DRIVER now (run_effects pumps the
            # hit pipeline through the choke points itself), so the
            # returned stream is ALREADY applied -- wrapping it in
            # process_events here would double-apply every DamageEvent
            # (the Wave-263 tracer caught it: the goblin took its damage
            # twice)
            events += dothrow(
                world,
                "player",
                cmd.item_id,
                cmd.dx,
                cmd.dy,
                cmd.dz,
                rng,
                cmd.shotlimit,
            )
        elif isinstance(cmd, FireCommand):
            # C: 'f' -> dofire (src/dothrow.c 468-586; PLAN-THROW.md
            # phase D) -- the quiver, the autoquiver refill, then the
            # same throw_obj the `t` path runs.  Wave 262: dofire is a
            # DRIVER now (the same double-apply note as ThrowCommand)
            events += dofire(
                world,
                "player",
                cmd.item_id,
                cmd.dx,
                cmd.dy,
                cmd.dz,
                rng,
                cmd.shotlimit,
            )
        # WaitCommand: a deliberate pass (no trap re-roll, unlike the old demo)

    # C: the autosearch intrinsic (allmain.c 343-345) -- the Searching
    # property runs dosearch0(1) every turn the hero is not multi-acting:
    # the fainted / asleep half is C's own `gm.multi >= 0` (the port's
    # `was_asleep`), and the port reads C's "an occupation is running"
    # as ALSO multi-acting (C's occupation block at 486-511 `return`s
    # before rhack, so a command during a meal is never even read --
    # the hook sits in the per-turn block ABOVE that return, but the
    # meal test's contract is that a meal turn changes nothing else).
    # C runs the hook BEFORE the monster phase, which is where it sits
    # here too.
    if not was_asleep and world.occupation is None and multi_before >= 0:
        events += autosearch(world, rng)

    # --- monster turns ---
    # Refresh the hero's view before the monster phase: m_can_see_u()
    # answers "can the monster see the hero?" from the hero's could-see
    # array (C: vision_recalc() runs after the hero's action and after
    # the monster move, in moveloop()).
    vision_recalc(world)
    for mon_id in list(world.actors.keys()):
        if mon_id == "player":
            continue
        mon = world.actors[mon_id]
        if not mon.alive:
            continue
        if mon.lev != world.lev:
            # frozen: a monster on another level (C: it lives in the
            # saved level and only acts when the hero is there)
            continue
        if mon.id == you(world.hero).usteed:
            # C: the steed is in fmon but NOT on the map (mon.c 273-275)
            # -- it acts WITH the hero, never on its own (core.steed)
            continue
        if not world.hero.alive:
            break
        # C: mon_regen's special-ability cooldown (monmove.c 311-312,
        # run for EVERY monster every turn through mcalcdistress --
        # a sleeping or off-screen monster's cooldown still runs down;
        # PLAN-BREATH.md decision 12).  The rest of mon_regen (the
        # 20-turn healmon and the meal digest) has its own owners
        # (energy / hunger) and is not duplicated here.
        if mon.mspec_used:
            mon.mspec_used -= 1
        # C: mon_regen's meal digest (monmove.c 313-318): the meating
        # counter runs down every monster turn.
        # The m_move head (1747-1752) reads the counter and stands still
        # while it is live (core.monmove.mmove).
        if mon.meating:
            mon.meating -= 1
            if mon.meating <= 0:
                # C 317: finish_meating(mtmp) at 0 (dogmove.c 1449-1459 --
                # the mimic disguise reset; Wave 258).
                from .dogmove import (
                    finish_meating,
                )  # local import: dogmove reads no cycle

                finish_meating(world, mon)
        # C: the hider's restrap gate (mon.c 1291-1299, the is_hider
        # arm of movemon_singlemon): an unwatched hider that hides again
        # spends the turn standing still (restrap returns TRUE -> the
        # move is skipped), and a hider that is already detected does
        # not move either (the `if (mtmp->mundetected) return FALSE`).
        # Only the hider kinds restrap can arm are touched, so the
        # pinned demo monsters (goblins / orcs / bats -- no M1_HIDE) are
        # unperturbed and the suite's empty-SeqRng tripwires hold.
        if mon.mdata is not None and is_hider(mon.mdata):
            if restrap(world, mon, rng):
                continue  # C: restrap() hid it -- no move this turn
            if mon.mundetected:
                continue  # C: detected hiders do not move (mon.c 1298)
        events += tick_actor(world, mon_id, rng)
        if not mon.alive:
            continue
        if not world.hero.alive:
            break
        # C: m_calcdistress's were_change(mtmp) (mon.c 1198) -- the
        # were-creature's moon-gated form change, once a turn for every
        # monster.  DRAW-FREE for a non-were (were.c 11-12's early
        # return: no demo monster is a were-creature).
        events += were_change(world, mon_id, rng, mon_moving=True)
        # per-turn ring effects (uniform for monsters, PLAN-ARMOR.md
        # decision 1; a no-op for the ring-less demo monsters)
        events += tick_rings(world, mon_id, rng)
        # C: set_mon_lastmove (dog.c 286-290) -- every monster that
        # takes its turn stamps the move clock (C's mlstmv, the port's
        # world.turn); the catchup wave's reader is the level revisit
        # (core.stairs' getlev half, PLAN-CATCHUP.md).  The stamp sits
        # at the turn call (the move that follows), draw-free.
        set_mon_lastmove(mon, world.turn)
        events += _monster_turn(world, mon_id, rng)

    # C: encumber_msg() once per hero turn (allmain.c 404, after the
    # hero's action and the monster phase -- "we do need two checks
    # here so that the player gets feedback immediately if their own
    # action encumbered them"); prints the "movements are (now)
    # burdened" pair on a level crossing and updates go.oldcap
    # (World.hero_encumbrance).  PLAN-PICKUP.md phase B.
    events += encumber_msg(world)

    # C: the end-of-round movement ration (allmain.c 231-235):
    # ``mtmp->movement += mcalcmove(mtmp, TRUE)`` for every monster.
    # C runs it only when nobody can act; the port's every-monster-
    # acts-every-turn model (tests/test_step.py's header) makes the
    # refill unconditional here -- it sits AFTER the monster phase so a
    # monster that acted this turn is refilled for the NEXT one (C's
    # order).  Draw-free for the flat-stat demo monsters (no mdata).
    refill_movement(world, rng)

    # C: settrack() (allmain.c 243, the moveloop's round block --
    # after the hero's action and the monster phase): the hero's
    # POST-action square goes onto the footprint track the tracking
    # wave's readers (core.track.gettrack) answer from.  The
    # ring-of-stealth gate lives inside (track.c 26-28).  DRAW-FREE.
    settrack(world)

    world.turn += 1
    # C: svm.moves++ (allmain.c 245), then nh_timeout() (274), which ends
    # in run_timers() (timeout.c 947).  A2a lands the spell-protection arm;
    # A2b-1 reconciled the shared property state; A2b-2 will add the property
    # countdown and supported expiry arms.  Existing tick sites are unchanged.
    events += nh_timeout(world, rng)
    return _finish(world, events)


def _do_move(world: World, actor_id: str, dx: int, dy: int, rng) -> List[Event]:
    actor = world.actors[actor_id]
    oldpos = actor.pos
    dest = (actor.pos[0] + dx, actor.pos[1] + dy)
    if actor.is_hero:
        # C: the shopkeeper blocks the shop door (shk.block_door) -- a
        # refused move, the hero does not step onto the door
        block = block_door(world, dest[0], dest[1])
        if block is not None:
            return [block]
    if not world.map.is_walkable(dest):
        if (
            actor.is_hero
            and world.map.in_bounds(dest)
            and is_door(world.map.tile_at(dest).typ)
        ):
            # C: domove() -- walking into a closed door opens it instead
            # of moving (the doopen() case; a locked one still refuses)
            return open_door(world, dest, rng)
        if actor.is_hero:
            return [MessageEvent("You can't go that way.")]
        # STUB: C's mmove() lets a monster open doors; monsters path
        # around them until the monmove.c port (see core.doors)
        return []
    if actor.is_hero:
        # C: hack.c 2780-2781 -- domove records the square the move
        # STARTED from (u.ux0 / u.uy0); core.mthrowu's URETREATING roll
        # reads it (mthrowu.c 18-19).  C sets it BEFORE the attack arm
        # below (2787), so a bump-and-attack records it too.  Wave 235.
        you(actor).ux0, you(actor).uy0 = oldpos
    target = world.monster_at(dest)
    drag = None
    if actor.is_hero and punished(world):
        # C: hack.c 2860-2864 -- the ball and chain move with the hero (the
        # drag rules of core.ball.drag_ball); a refused drag ends the move
        drag_events, drag = drag_ball(world, dest[0], dest[1], rng)
        if not drag.keep_going:
            return drag_events
    if target is not None:
        # bumping a monster attacks it (NetHack behaviour)
        return _melee_combat(world, actor_id, target.id, rng)
    actor.pos = dest
    move_events: List[Event] = []
    if actor.is_hero:
        # C: domove sets u.umoved when the hero's square actually changes
        # (hack.c 2968); regen_hp's encumbrance gate reads it next turn
        # (allmain.c 636)
        world.hero_moved = True
        # C: hack.c 2879-2884 -- the steed moves with the hero and the
        # riding skill is exercised (core.steed, Wave 202)
        steed = current_steed(world)
        if steed is not None:
            steed.pos = dest
            move_events += exercise_steed(world, rng)
        if drag is not None:
            # C: hack.c 2976-2977 + 2984-2987 -- put the ball and chain
            # back down (move_bc(0, ...)) and, when the drag cost time,
            # nomul(-2) "dragging an iron ball" with C's silent
            # nomovemsg ("") -- the hero loses the next turn.
            move_bc(world, 0, drag.control, drag.ball, drag.chain)
            if drag.cause_delay:
                move_events += nomul(world, -2)
                world.multi_reason = "dragging an iron ball"
                world.nomovemsg = ""
    # check_traps is an EFFECT-YIELDING PRODUCER (PLAN-TRAP-PURE.md):
    # the driver applies its batches before the move's hooks read the
    # world
    _, events = run_effects(world, check_traps(world, actor_id, rng), rng)
    events = move_events + events
    if actor.is_hero:
        # C: the spoteffects() -> check_special_room() half of a hero
        # move (hack.c) -- the special-room entry message
        events += _room_entry(world, oldpos, dest, rng)
        # C: the after-a-move hook (PLAN-PICKUP.md decisions 8 + F):
        # C reaches it through spoteffects -> pickup(1) (hack.c 3381):
        # the autopickup grab (flags.pickup_types, default "$"), then
        # check_here(n_picked > 0)'s look tail (pickup.c 903-904).  The
        # port's after_hero_move IS that pickup(1) half -- the "You see
        # here ..." line of the destination square, the engraving on an
        # empty one, and the auto-grabbed gold when one lies here.  C
        # runs it only on a successful move (u.umoved), which is exactly
        # where this sits -- the refusals above returned.
        events += after_hero_move(world, rng)
    return events


def _room_entry(world: World, oldpos: Pos, newpos: Pos, rng) -> List[Event]:
    """C: check_special_room() (hack.c) -- the special-room entry
    message of a hero move.

    Phase 1 (PLAN-SPECIAL-ROOMS.md): only the TEMPLE branch is live
    (priest.intemple); the zoo / swamp / court / ... messages land
    with their phases, and a level entry through the stairs does not
    re-fire the hook (C's move_update(newlev) half is not ported).
    Crossing the room boundary is what stands in for C's u.urooms /
    u.uentered bookkeeping: moving inside the room (or staying in it)
    never re-enters it.

    Phase 4b adds the SHOP half: the hero's `in_shop` is updated and
    the no_charge marks are set / cleared on entering / leaving a shop
    (core.shk.track_shop) -- C's u.ushops bookkeeping.  Phase 4d adds
    the shop dialogue on the same hook: the keeper's greeting on entry
    (core.shk.shk_entered) and the "please pay" warning + the 4c
    robbery on a leave with an unsettled bill (core.shk.shk_left /
    rob_shop).
    """
    # the shop tracking (C: check_special_room's u.ushops half) -- a
    # state update on every hero move; the 4c robbery fires here on a
    # leave with an unsettled bill (core.shk.track_shop returns its events)
    events: List[Event] = track_shop(world, newpos)
    old_room = world.map.room_at(oldpos)
    new_room = world.map.room_at(newpos)
    if (
        new_room is not None
        and new_room.rtype == RoomType.TEMPLE
        and old_room is not new_room
    ):
        events += intemple(world, new_room, rng)
    return events


def _melee_combat(world: World, attacker_id: str, defender_id: str, rng) -> List[Event]:
    attacker = world.actors[attacker_id]
    defender = world.actors[defender_id]
    # The rich C-port combat paths, both opt-in via a PerMonst type
    # (mdata): mattacku (mhitu.c) for monster->hero, uhitm (uhitm.c) for
    # hero->monster.  uhitm emits DamageEvent/StatusEvent/MessageEvent
    # intents that process_events (the pure core) applies through the
    # state-mutation choke points; mattacku is an effect-yielding
    # generator (PLAN-MHITM-PURE.md phase 4) driven by run_effects.
    # Flat-stat demo monsters (mdata is None) fall through to the
    # simple path below.
    if not attacker.is_hero and defender.is_hero and attacker.mdata is not None:
        # monster hits hero (port of src/mhitu.c): the mattacku
        # effect-yielding generator (PLAN-MHITM-PURE.md phase 4) is
        # driven here
        _value, attack_events = run_effects(
            world, mattacku(world, attacker_id, rng), rng
        )
        return attack_events
    if attacker.is_hero and defender.mdata is not None:
        # hero hits monster (port of src/uhitm.c): the effect-yielding
        # producer (hitum -> hmon -> hmon_hitmon), driven inside uhitm
        # (core.rules.run_effects) -- the result is already applied
        return uhitm(world, defender_id, rng)
    dmg = melee_attack(rng, attacker, defender)
    if dmg <= 0:
        if defender.is_hero:
            return [MessageEvent(f"🛡️ {attacker.name} misses you.")]
        if attacker.is_hero:
            return [MessageEvent("🛡️ You miss.")]
        return [MessageEvent(f"🛡️ {attacker.name} misses {defender.name}.")]
    if defender.is_hero:
        flavor = f"⚔️ {attacker.name} hits you for {dmg} damage!"
    elif attacker.is_hero:
        flavor = f"⚔️ You hit {defender.name} for {dmg} damage."
    else:
        flavor = f"⚔️ {attacker.name} hits {defender.name} for {dmg} damage."
    events: List[Event] = [MessageEvent(flavor)]
    events += apply_damage(
        world, defender_id, dmg, DamageType.MELEE, attacker_id, message=False
    )
    return events


def _monster_turn(world: World, mon_id: str, rng) -> List[Event]:
    mon = world.actors[mon_id]
    hero = world.hero
    if is_asleep(mon) or is_fainted(mon):
        return []
    if hero.alive and distmin(mon.pos, hero.pos) == 1:
        # a monster next to the hero (diagonals included -- C: monsters
        # act on the 8-adjacent ring) attacks instead of moving
        events = _melee_combat(world, mon_id, "player", rng)
        if mon.wormno and mon.alive and hero.alive:
            # C: monmove.c 974-977 -- PHASE FOUR's wormhitu: after the
            # head's own mattacku a long worm's TAIL segments within
            # distu < 3 each attack the hero (core.worm.wormhitu, a
            # generator).  C's gate is `status != MMOVE_DONE`; the
            # port's adjacent-attack head is that phase.
            from .worm import wormhitu  # local import: worm imports step nothing

            _, worm_events = run_effects(world, wormhitu(world, mon, rng), rng)
            events = events + worm_events
        return events
    if is_stuck(mon):
        return []
    if mon.isshk and hero.alive:
        # C: m_move's shk / gd / pri special treatment (monmove.c
        # 1808-1829, Wave 75) -- the keeper's turn runs shk_move
        # (core.shk) through mmove's arm, NOT the generic walk and NOT
        # the pre-Wave-75 greedy step (shk_target): the keeper does not
        # wander -- it chases while following (a robbery) or angry (and
        # it sees the hero) and otherwise walks back to its own square
        # and stands there (the GDIST < 3 rest rule).  C's dochug
        # adjacent-attack head above already took the melee case; the
        # udist < 3 attack head of shk_move covers the rest.
        mmoved, events = mmove(world, mon, rng)
        del mmoved  # every code ENDS the keeper's turn (C's dochug)
        return events
    if mon.ispriest and hero.alive:
        # C: the same special treatment (pri_move, priest.c 176-216)
        # -- a priest that is not at its temple defers (-1) and C's
        # m_move falls through to the generic AI INSIDE m_move (the
        # port's arm does the same), so every return code ends the
        # priest's turn here exactly like the keeper's.
        _mmoved, events = mmove(world, mon, rng)
        return events
    if hero.alive and m_can_see_u(world, mon):
        # C: monmove.c's PHASE FOUR (962-973): a monster that can see
        # the hero and has a ranged attack may attack AFTER moving --
        # the AT_WEAP half of mattacku's range2 gate (PLAN-THROW.md
        # phase G item 1).  Only the AT_WEAP species take the shot
        # (the port's mattacku skips the other distance types --
        # magic / gaze are named STUBs), and a monster with no
        # thrower's kit draws NOTHING (thrwmu's select_rwep returns
        # None with an empty pack: §6.2's tripwire keeps the pinned
        # demo byte-identical).  PLAN-BREATH phase E adds the breath
        # half: a dragon that is LINED UP with the hero (the port's
        # ranged_attk_available stand-in -- C's own reads m_seenres,
        # which breamm re-checks anyway) attacks INSTEAD of walking
        # into melee every turn; mattacku's own range2 gate keeps a
        # monster that closed to melee on its claws.
        if mon.mdata is not None and any(a.aatyp == AT_WEAP for a in mon.mdata.mattk):
            from .mthrowu import thrwmu  # local import: the step ->

            # mthrowu edge (mhitu reaches it the same way)

            _, shot = run_effects(world, thrwmu(world, mon, rng), rng)
            if shot:
                return shot
        if (
            mon.mdata is not None
            and ranged_attk(mon.mdata)
            and dist2(mon.pos, hero.pos) <= BOLT_LIM * BOLT_LIM
        ):
            from .mhitu import mattacku  # local import: the step ->

            # mhitu edge (the melee combat above already reaches it
            # through _melee_combat)

            # C: PHASE FOUR is the monster turn's LAST phase -- a
            # monster that attacks does NOT move that turn (the
            # function returns after mattacku).  mattacku is an
            # effect-yielding generator now (PLAN-MHITM-PURE.md phase
            # 4): its driver applies every batch (the breath's beam,
            # the spit, the throw and the melee alike); the turn still
            # ends here even when the stream is empty (the monster
            # chose to attack, not walk).
            _, attack = run_effects(world, mattacku(world, mon_id, rng), rng)
            return attack
        if mon.mdata is None:
            # A flat-stat demo monster (no mons[] row) keeps the
            # pre-mmove greedy single step: C's every monster carries
            # mons[] data, and the pinned demo draw streams were built
            # against the wave-60 behaviour (the search hook + one
            # greedy step).  monster_search_hook refuses flat monsters
            # too, so this is the hero-target walk.
            target = hero.pos
            d = _step_toward(world, mon, target, rng)
            if d is not None:
                mon.pos = (mon.pos[0] + d[0], mon.pos[1] + d[1])
                _, events = run_effects(world, check_traps(world, mon_id, rng), rng)
                tail_events, _tail_status = monster_pickup_hook(world, mon, rng)
                events += tail_events
                return events
        else:
            # The monster can see the hero: the FULL C-port walk
            # (core.monmove.mmove -- monmove.c 1716-2077): the approach
            # computation (flee / confuse / blind / peaceful / bat-draw
            # arms), the item search hook (C's own caller gate,
            # 1893-1910), the mfndpos candidate scan with
            # mon_allowflags, the selection loop (the first candidate
            # unconditional, the confused branch drawing
            # !rn2(++chcnt)), the u_at no-move gate and the postmov
            # door arm (a monster opens / smashes the door it walked
            # onto).  C's dochug owns the adjacent-melee and ranged
            # arms above (m_move's ALLOW_U attack lands on the hero
            # square only for a confused / blind monster -- C 2012:
            # MMOVE_NOTHING).
            mmoved, events = mmove(world, mon, rng)
            if mmoved == MMOVE_MOVED:
                # C: postmov's mintrap (1509) IS the port's
                # check_traps -- Wave 72 moved it INSIDE mmove (the
                # postmov arm, C's order: trap then door); the pickup
                # tail already ran there too (C 1662-1690)
                return events
            # C's dochug switch (monmove.c 917-933): MMOVE_DONE (1430
            # the search's own-square hit, 1989 itsstuck), MMOVE_NOTHING
            # (the u_at gate, no nearer square) and MMOVE_NOMOVES all
            # END the turn -- the monster does NOT fall through to the
            # random-walk tail below (that is the cannot-see-the-hero
            # branch; C's m_move ran its own search already).
            return events
    # It cannot see the hero (or no closer tile is free): random walk,
    # the old behaviour (C: monsters that cannot see the hero wander or
    # stand still).  C runs the same item search here too (the gate is
    # vision-independent); the search's goal replaces the walk
    # direction when one was found.
    search = monster_search_hook(world, mon, rng)
    dirs = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    rng.shuffle(dirs)
    if search is not None and not search[0]:
        d = _step_toward(world, mon, search[1], rng)
        if d is not None:
            dirs = [d]
    for dx, dy in dirs:
        dest = (mon.pos[0] + dx, mon.pos[1] + dy)
        if world.map.is_walkable(dest) and world.monster_at(dest) is None:
            mon.pos = dest
            _, events = run_effects(world, check_traps(world, mon_id, rng), rng)
            tail_events, _tail_status = monster_pickup_hook(world, mon, rng)
            events += tail_events
            return events
    return []


def restrap(world: World, mon: Monster, rng) -> bool:
    """C: mon.c#restrap (4670-4702) -- "unwatched hiders may hide
    again; if so, returns True".

    The PORT MODEL (the module docstring's STUB list names the rest):
    of C's seven no-hide gates only three have port state -- `mcan`
    (cancelled), the trapped gate (`Monster.stuck` as the trapped
    stand-in, the pit exemption read off the trap type), and the
    adjacent-to-hero gate (`m_can_see_u` as the `sensemon` stand-in --
    the port has no telepathy, so C's sensemon gate is dead and this
    is the live half of "won't hide when adjacent").  C's
    `cansee(mx, my)` is `vision.can_see` (the hero's view), the
    `rn2(3)` is C's own draw.
    SKIP: mon.c 4675 — needs mimic — the M_AP_TYPE hide gate (no mimic)
    SKIP: mon.c 4676 — needs grab — the `mtmp == u.ustuck` gate (the port's `stuck` counter is C's `mtrapped`, not the hero's grab)
    SKIP: mon.c 4681 — needs ceiling — the `ceiling_hider && !has_ceiling` gate (no ceiling state)
    SKIP: mon.c 4686-4695 — needs mimic — the S_MIMIC arm's set_mimic_sym (no mimics)
    The ROOM arm is the live one -- the only writer of
    `Monster.mundetected` in the tree.
    """
    from .vision import can_see, m_can_see_u

    if mon.mcan:
        return False
    if mon.stuck > 0:
        # C: mtmp->mtrapped && !is_pit(t_at(...)) -- the port's stuck
        # counter is the trapped stand-in; a pit (PIT / SPIKED_PIT)
        # does not stop a hider (trap.h 113's is_pit).
        from .traps import t_at

        trap = t_at(world, mon.pos)
        if trap is not None and trap.trap_type not in (
            TrapType.PIT,
            TrapType.SPIKED_PIT,
        ):
            return False
    if can_see(world, mon.pos):
        # C: cansee(mtmp->mx, mtmp->my)
        return False
    if rng.rn2(3):
        return False
    if m_can_see_u(world, mon):
        # C: sensemon(mtmp) && m_next2u(mtmp) -- see above
        return False
    tile = world.map.tile_at(mon.pos)
    if tile.typ == TerrainType.ROOM:
        mon.mundetected = True
        return True
    return False


def _step_toward(
    world: World, mon: Monster, target: Pos, rng
) -> Optional[Tuple[int, int]]:
    """Pick a direction (8-way -- C: monsters may move diagonally) that
    brings the monster one tile closer to `target`, onto a walkable and
    unoccupied tile.  Returns the (dx, dy) delta, or None if no such
    tile exists (the caller falls back to random walking)."""
    x, y = mon.pos
    now = distmin((x, y), target)
    options: List[Pos] = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            dest = (x + dx, y + dy)
            if (
                distmin(dest, target) < now
                and world.map.is_walkable(dest)
                and world.monster_at(dest) is None
            ):
                options.append((dx, dy))
    if not options:
        return None
    return rng.choice(options)


def _finish(world: World, events: List[Event]) -> List[Event]:
    """The ending check at the end of a turn (C: done() runs only from
    the death / ascension sites, never from "the level is empty":
    end.c's three endings are ASCENDED / ESCAPED / DIED).

    PORT RULE: the ONLY victory is reaching the bottom level, which
    core.stairs.goto_level already ended the game with
    ("You have reached the bottom of the dungeon!").  Killing every
    monster on a level is NOT an ending -- C has no such ending, and
    the old "all monsters cleared" demo rule (which ended the game as
    soon as level 1's monsters were dead) is retired: the demo ends by
    reaching level ``World.max_lev``.  A death here is still a death
    everywhere.
    """
    if not world.over and not world.hero.alive:
        world.over = True
        # C: paybill -- a shopkeeper may take the dead hero's pack
        # (shk.paybill, the death-time inventory inheritance)
        events += paybill(world, 1)
        events.append(GameOverEvent(victory=False, reason="You have died!"))
    return events
