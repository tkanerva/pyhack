"""Tests for the imperative shell (main.py).

The shell was the one path no test ran, and it is where `--mklev` broke:
`main()` built a single ``random.Random`` for every generator, so the
ported generators -- which draw through C's ``rn2`` / ``rnd`` / ``d``
(PLAN-MKLEV.md decision 8) -- raised
``'Random' object has no attribute 'rn2'`` inside makelevel, before the
first turn.  These tests run ``main()`` itself with the keyboard
scripted, so the whole loop (worldgen -> step -> events -> render) is
exercised for each generator; the console is the only thing faked.

The rng choice itself is pinned in tests/test_worldgen_generators.py
(``main.make_rng`` per generator); here the question is that the
program runs from `python main.py <flags>` to the last frame.
"""

import os
import sys

import pytest

import main as shell
from core.commands import (
    EatCommand,
    ListCommand,
    MoveCommand,
    PickupCommand,
    StairsCommand,
    WaitCommand,
)
from core.save import restore_game
from core.worldgen import DEFAULT_DEPTH


@pytest.fixture()
def play(monkeypatch):
    """Run `main()` with a key script instead of the keyboard.

    The screen-clear call is stubbed out so the captured output is the
    game text, not an escape sequence per turn.
    """

    def run(argv, commands):
        keys = list(commands)

        def read_command(world, prompt="Move: ", log=None):
            return keys.pop(0) if keys else None

        monkeypatch.setattr(shell, "read_command", read_command)
        monkeypatch.setattr(os, "system", lambda command: 0)
        monkeypatch.setattr(sys, "argv", ["main.py"] + argv)
        shell.main()

    return run


@pytest.mark.parametrize("argv", [[], ["--mklev"], ["--cavern"]])
def test_main_plays_the_first_turns_on_every_generator(play, capsys, argv):
    """No argument is the pinned demo cave; --mklev and --cavern are the
    ported generators (the rng each one needs is make_rng's)."""
    play(
        argv,
        [MoveCommand(1, 0), MoveCommand(0, 1), WaitCommand(), StairsCommand(up=False)],
    )
    out = capsys.readouterr().out
    assert "🎮 PyHack" in out
    assert f"Level 1 of {DEFAULT_DEPTH}" in out, "the level renders"
    assert "@" in out, "the hero is on the screen"


def test_main_draws_the_last_frame_when_the_input_ends(play, capsys):
    """`Q` (here: the end of the script) leaves the loop and still draws
    the final frame plus the epilogue, as the demo always has."""
    play([], [])
    out = capsys.readouterr().out
    assert (
        out.count(f"Level 1 of {DEFAULT_DEPTH}") >= 2
    ), "the world screen and the exit"
    # the quit epilogue names the ONLY victory (reaching the bottom
    # level); a quit mid-dungeon prints the victory line unearned --
    # the ending rule itself is pinned in test_step / test_stairs
    assert "bottom of the dungeon" in out or "Thanks for playing" in out


def test_main_shows_an_inventory_listing_without_stepping(play, capsys, monkeypatch):
    """`i` is answered by the console from the world (C: ECMD_OK), so
    main prints the list -- the class headings of let_to_name and one
    line per item, with the worn / wielded suffixes -- and redraws
    without calling step()."""
    monkeypatch.setattr("builtins.input", lambda prompt: "")
    play([], [ListCommand("i"), WaitCommand()])
    out = capsys.readouterr().out
    assert "Weapons" in out
    assert "a - short sword (wielded)" in out
    assert "b - chain mail (being worn)" in out
    # the world was not stepped for the listing: the screen renders after
    # it, on the same turn
    assert f"Level 1 of {DEFAULT_DEPTH}" in out


# ============================================================
# --save / --load (PLAN-SAVE-RESTORE phase C)
# ============================================================


def test_path_arg_returns_none_without_the_flag():
    """Pin: ``path_arg`` defaults to None when the flag is absent."""
    assert shell.path_arg([], "--save") is None
    assert shell.path_arg([], "--load") is None
    assert shell.path_arg(["--depth", "3"], "--save") is None


def test_path_arg_returns_the_value_when_present():
    """Pin: ``path_arg`` returns the value following the flag."""
    assert shell.path_arg(["--save", "x.bin"], "--save") == "x.bin"
    assert shell.path_arg(["--load", "x.bin"], "--load") == "x.bin"


@pytest.mark.parametrize("flag", ["--save", "--load"])
def test_path_arg_without_a_value_is_a_system_exit(flag):
    """Pin: a bare ``--save`` / ``--load`` raises SystemExit naming it."""
    with pytest.raises(SystemExit) as excinfo:
        shell.path_arg([flag], flag)
    assert flag in str(excinfo.value)


def test_save_writes_a_restorable_file(play, tmp_path):
    """Pin: ``--save`` on a quit writes a file that restores the
    played turns (Move + Wait: two turns)."""
    path = tmp_path / "s.bin"
    play(["--save", str(path)], [MoveCommand(1, 0), WaitCommand()])
    assert path.is_file()
    world, _rng = restore_game(path.read_bytes())
    assert world.turn == 2


def test_load_resumes_the_saved_game(play, tmp_path, capsys):
    """Pin: ``--load`` restores the saved world instead of generating
    a new one -- the rendered status line shows the saved turn."""
    path = tmp_path / "s.bin"
    play(["--save", str(path)], [MoveCommand(1, 0), WaitCommand()])
    play(["--load", str(path)], [])
    out = capsys.readouterr().out
    assert "T:2" in out, "the restored turn renders, no fresh world"
    assert f"Level 1 of {DEFAULT_DEPTH}" in out


def test_load_of_a_missing_file_is_a_clean_system_exit(play, tmp_path):
    """Pin: a missing ``--load`` file is SystemExit, not a traceback."""
    with pytest.raises(SystemExit) as excinfo:
        play(["--load", str(tmp_path / "nope.bin")], [])
    assert "nope.bin" in str(excinfo.value)


def test_load_of_a_bad_blob_is_a_clean_system_exit(play, tmp_path):
    """Pin: a bad ``--load`` blob is SystemExit, not a traceback."""
    path = tmp_path / "bad.bin"
    path.write_bytes(b"not a pickle")
    with pytest.raises(SystemExit) as excinfo:
        play(["--load", str(path)], [])
    assert "bad.bin" in str(excinfo.value)


def test_save_while_eating_refuses_and_writes_no_file(play, tmp_path, capsys):
    """Pin: a live occupation refuses the quit-time save -- the
    refusal is printed and no file is written.

    The demo hero starts at (20, 10) and the food ration (food_2) is
    at (19, 9): a diagonal move picks it up, and eating it installs a
    real multi-turn meal occupation.  Quitting while it runs is the
    refusal (core/save.py's phase B guard), announced at the shell.
    """
    path = tmp_path / "meal.bin"
    play(
        ["--save", str(path)],
        [MoveCommand(-1, -1), PickupCommand(), EatCommand(item_id="food_2")],
    )
    out = capsys.readouterr().out
    assert "You cannot save the game while you are eating the food ration." in out
    assert not path.exists()


def test_a_finished_game_writes_no_save(play, tmp_path):
    """Pin: ``--save`` writes nothing when the game is over -- here
    the victory: ``--depth 2`` and the down stairs from level 1 end
    the game (world.over True), so the save is skipped."""
    path = tmp_path / "won.bin"
    # walk north 8 squares to the level-1 down stairs at (20, 2),
    # then take them: level 2 of 2 is the bottom (world.over True)
    play(
        ["--depth", "2", "--save", str(path)],
        [MoveCommand(0, -1)] * 8 + [StairsCommand(up=False)],
    )
    assert not path.exists()
