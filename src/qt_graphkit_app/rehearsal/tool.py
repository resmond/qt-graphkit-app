"""The rehearsal as a command (unit 9): its options, the invisible desktop, the run of a script
with the stand-in, the pictures and the report. ``qt_graphkit_app.script_check`` is its entry, and
says how it is used.
"""

# ruff: noqa: E402  (the environment is set before Qt and the app are loaded)
from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from graphkit_core.sequence.telling import FIRST, LEVELS, PASSES, Telling

from qt_graphkit_app.rehearsal.checks import at_a_step
from qt_graphkit_app.rehearsal.checks.voice import said_by_the_voice
from qt_graphkit_app.rehearsal.play_pen import SCRIPT, Silence, isolate, make_example, play_pen
from qt_graphkit_app.rehearsal.stage import set_stage
from qt_graphkit_app.rehearsal.stand_in import StandIn, uncaught

LIMIT = 120.0  # seconds for a whole test
KWIN = "kwin_wayland"
TITLE_BAR = 60  # px, at most, that the desktop takes of the height
DONE = "done"  # the file a rehearsal leaves in its folder: how it ended, and its report
USAGE = ""  # what the command says about itself: its entry module gives it (``script_check``)


def run_test(
    window,
    script,
    each: Callable[[str], None] = lambda step: None,
    advance: str = "",
    saw: Callable[[str], None] | None = None,
    strict: bool = False,
    folder: Path = SCRIPT.parent,
    one_window: bool = False,
):
    """Run ``script`` in ``window``, with its presenter's window open; ``each(step)`` after each
    step was entered (for pictures). ``advance``: how it goes on (D59), without the time for
    reading. ``saw``, ``strict``: the stand-in's. ``folder``: where the script is, with the
    perspectives that come with it. ``one_window``: as it is presented without the presenter's
    window: the speaking box has the questions and takes the answers, and the scriptpath is in
    the main window."""
    from graphkit_core.sequence.run import ScriptRun
    from qt_graphkit._qt import QtCore, QtWidgets

    presenters = window.presenters
    window.guide_display.glide_ms = 60
    person = StandIn(window, saw, strict)
    window.scripts.add_perspectives(folder)
    # the graph fades in, so slowly that two looks close together are the same: a second apart
    display, seen, end = window.guide_display, None, time.monotonic() + 10
    while time.monotonic() < end:
        now = display.look("graph")
        if seen is not None and not display.differ(seen, now):
            break
        seen, later = now, time.monotonic() + 1
        while time.monotonic() < later:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.01)
    run = window.scripts.run = ScriptRun(script, window.guide_display.guide, person)
    run.hurry = 0.02
    if advance:
        run.set_advance(advance)
    if one_window:
        from qt_graphkit_app.presenting import show_path

        if not window.path_panel.on:
            show_path(window, "hand")
        run.watch(lambda _what: window.scripts.note_follows())  # as an open script is followed
    else:
        presenters.open()
    run.watch(lambda what: each(run.cursor.at) if what == "step" else None)
    run.next()
    end = time.monotonic() + LIMIT
    while not run.ended and time.monotonic() < end:
        QtWidgets.QApplication.processEvents()
        # what was put away goes, as in the app's own loop
        QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
        time.sleep(0.005)
    if not run.ended:
        run.finish("The time was over")
    return run


def read_voices(path: Path, order: str = "") -> dict[str, Any]:
    """From the settings file ``path`` (only read): its voices, the order to try them in and the
    pace, keeping only the voices named in ``order`` ("a,b"; "": its own order)."""
    from graphkit_core.settings.store import load_settings

    found = load_settings(Path(path).expanduser())
    names = [n.strip() for n in order.split(",") if n.strip()] or list(found.voices_in_order())
    voices = {n: found.voices[n] for n in names if n in found.voices}
    return {
        "voices": voices,
        "voice_order": tuple(voices),
        "speech_rate": found.speech_rate,
        "speech_delay": found.speech_delay,
    }


def use_recordings(window, folder: Path) -> None:
    """The window's voices keep their recordings in ``folder``, and find there what is made."""
    from graphkit_core.talk import Recordings

    window.recordings = Recordings(folder.expanduser(), window.recordings.max_bytes)
    speaker = window.guide_display.guide.talk.speaker
    speaker.connect(speaker.after, window.recordings, speaker.player)


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        prog="script_check",
        description=USAGE,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("script", nargs="?", type=Path, default=SCRIPT, help="a guide script")
    ap.add_argument("--open", action="store_true", help="present it in windows you can see")
    ap.add_argument("--graph", type=Path, help="a small graph to show (as in examples/modules)")
    ap.add_argument("--changes", type=Path, help="a folder of proposed changes (a copy is used)")
    ap.add_argument(
        "--checkout", action="append", default=[], metavar="NAME=PATH", help="read only"
    )
    ap.add_argument(
        "--continuous", action="store_true", help="steps go on by themselves where they may"
    )
    ap.add_argument("--picture", type=Path, help="save the presenter's window at the end (PNG)")
    ap.add_argument(
        "--answers", type=Path, help="a folder for the answers (default: answers beside the script)"
    )
    ap.add_argument("--voices", type=Path, help="a settings file to read the voices from")
    ap.add_argument(
        "--voice-order", default="", help="the voices to use, first to last, by name (a,b)"
    )
    ap.add_argument("--recordings", type=Path, help="a folder that keeps what the voices record")
    ap.add_argument(
        "--hearing", metavar="HOST[:PORT]", help="a speech server to hear the voice back (--screen)"
    )
    ap.add_argument(
        "--screen", type=size, metavar="WxH", help="rehearse it in an invisible desktop this large"
    )
    ap.add_argument(
        "--pictures", type=Path, help="a folder for the window's pictures at each step (--screen)"
    )
    ap.add_argument(
        "--pass",
        dest="pass_",
        choices=PASSES,
        default=FIRST,
        help="which trip through it this is: a repeat leaves out what only a first pass says",
    )
    ap.add_argument(
        "--level", choices=LEVELS, default="", help="who is there (nothing follows from it yet)"
    )
    ap.add_argument(
        "--one-window",
        action="store_true",
        help="without the presenter's window: the speaking box takes the answers (with --open "
        "it is presented so, with --screen rehearsed so)",
    )
    ap.add_argument("--inside", type=Path, help=argparse.SUPPRESS)  # the desktop is there already
    args = ap.parse_args(argv)
    if args.screen and args.open:
        ap.error("--screen rehearses it where nobody sees it, --open presents it: give one")
    if args.pictures and not args.screen:
        ap.error("--pictures goes with --screen")
    if args.hearing and not (args.screen and args.voices):
        ap.error("--hearing goes with --screen and --voices")
    if args.recordings and not args.voices:
        ap.error("--recordings goes with --voices")
    if args.one_window and not (args.open or args.screen):
        ap.error("--one-window goes with --open or --screen")
    return args


def size(text: str) -> tuple[int, int]:
    """``2560x1440``."""
    if not (found := re.fullmatch(r"(\d{3,5})x(\d{3,5})", text)):
        raise argparse.ArgumentTypeError(f"a screen is given as 2560x1440, not {text!r}")
    return int(found[1]), int(found[2])


def rehearse(argv: list[str], screen: tuple[int, int]) -> int:
    """This same command in an invisible desktop of its own, which reads and writes none of the
    person's desktop settings; the app in it still has their fonts, as when it is presented."""
    if (kwin := shutil.which(KWIN)) is None:
        print(f"--screen needs {KWIN}, which is not on this computer: nothing was tested.")
        return 3
    folder = Path(tempfile.mkdtemp(prefix="rehearsal-"))
    try:
        (folder / "run").mkdir(mode=0o700)
        inside = [sys.executable, "-m", "qt_graphkit_app.script_check", *argv]
        inside += ["--inside", str(folder)]
        own = os.environ.get("XDG_CONFIG_HOME")
        back = f"export XDG_CONFIG_HOME={shlex.quote(own)}" if own else "unset XDG_CONFIG_HOME"
        start = folder / "start.sh"
        start.write_text(f"#!/bin/sh\n{back}\nexec {shlex.join(inside)}\n", encoding="utf-8")
        start.chmod(0o700)
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        env |= {
            "XDG_RUNTIME_DIR": str(folder / "run"),
            "XDG_CONFIG_HOME": str(folder / "config"),
            "DBUS_SESSION_BUS_ADDRESS": f"unix:path={folder / 'run' / 'none'}",
            "QT_QPA_PLATFORM": "wayland",
        }
        wide, high = map(str, screen)
        cmd = [kwin, "--virtual", "--no-lockscreen", "--width", wide, "--height", high]
        cmd += ["--socket", "rehearsal", "--exit-with-session", str(start)]
        with open(folder / "kwin.log", "w+", encoding="utf-8") as log:
            try:
                subprocess.run(cmd, env=env, stdout=log, stderr=log, timeout=2 * LIMIT, check=False)
            except subprocess.TimeoutExpired:
                pass  # said below: it left no result
            if (folder / DONE).is_file():
                code, _, said = (folder / DONE).read_text(encoding="utf-8").partition("\n")
                print(said)
                return int(code)
            log.seek(0)
            print("\n".join(log.read().splitlines()[-30:]))
        print("The rehearsal did not get to its end: nothing is known about the script.")
        return 3
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    if args.screen and args.inside is None:
        return rehearse(list(sys.argv[1:] if argv is None else argv), args.screen)
    folder = Path(tempfile.mkdtemp(prefix="play-pen-"))
    try:
        isolate(folder, hidden=not args.open and not args.screen)
        return _run(args, folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _run(args: argparse.Namespace, folder: Path) -> int:
    from graphkit_core.sequence.advance import CONTINUOUS
    from graphkit_core.sequence.script import ScriptError, load_script

    telling = Telling(args.level, args.pass_)
    try:
        script = load_script(args.script, telling)
    except ScriptError as exc:
        print(exc, file=sys.stderr)
        return 2
    changes, checkouts = make_example(folder / "example")
    if args.changes is not None:
        changes = folder / "changes"
        ignore = shutil.ignore_patterns("reviews")
        shutil.copytree(args.changes.expanduser(), changes, ignore=ignore)
    for one in args.checkout:
        name, _, path = one.partition("=")
        checkouts[name] = Path(path).expanduser()

    import qt_graphkit._qt  # noqa: F401  (before anything else that loads Qt)
    from qt_graphkit._qt import QtWidgets

    import qt_graphkit_app.main as app_main
    from qt_graphkit_app.presenting import show_path

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv[:1])
    if not args.open:
        app_main.system_voice = app_main.system_player = Silence
    voices = read_voices(args.voices, args.voice_order) if args.voices else None
    window = play_pen(changes, checkouts, args.graph, voices)
    if args.open or args.screen:
        window.showMaximized()
    else:
        window.show()
    window.open_source("demo")
    set_stage(window)  # somebody else who asks, for walkthroughs that need one
    if args.open:
        window.scripts.answers_to = (args.answers or args.script.parent / "answers").expanduser()
        window.scripts.telling = telling
        if not args.one_window:
            window.presenters.open()
        window.scripts.open(args.script)
        if args.recordings is not None:
            use_recordings(window, args.recordings)
        if voices:
            window.scripts.prepare(script)  # every line recorded ahead, in the background
        if args.continuous:
            window.scripts.set_advance(CONTINUOUS)
        if args.one_window:  # the scriptpath is in this window, and the start is asked here
            if not window.path_panel.on:
                show_path(window, "hand")
            window.scripts.run.next()
        code = app.exec()  # the choices go with the folder of this run: said here
        for name, key in window.guide_display.options.all().items():
            print(f"Picked at the end: {name} = {key}")
        return code
    if args.screen:
        return _rehearsed(args, window, script, folder)
    advance = CONTINUOUS if args.continuous else ""
    run = run_test(window, script, advance=advance, folder=args.script.parent)
    print("\n".join(run.report()))
    print(run.strip().says)
    if args.picture is not None:
        window.presenters.shown.grab().save(str(args.picture))
    failed = any(r.state == "failed" for r in run.results.values())
    window.close()
    return 1 if failed or run.ended != "Finished" else 0


def _rehearsed(args: argparse.Namespace, window, script, folder: Path) -> int:
    """In the invisible desktop: the test, with pictures, and what only shows there."""
    from graphkit_core.sequence.answers import AnswerLog
    from qt_graphkit._qt import QtWidgets

    end = time.monotonic() + 10  # the desktop gives it its size in its own time
    wide, high = args.screen

    def fills() -> bool:  # but for the desktop's own title bar
        return window.width() == wide and high - TITLE_BAR <= window.height() <= high

    while not fills() and time.monotonic() < end:
        QtWidgets.QApplication.processEvents()
        time.sleep(0.01)
    said = []

    def broke(kind, exc, trace) -> None:  # in the window: the person would see it stand still
        said.append("".join(traceback.format_exception(kind, exc, trace)).rstrip())
        if window.scripts.run is not None:
            window.scripts.run.finish("Broken")

    sys.excepthook = broke
    if not fills():
        said.append(f"the window is {window.width()}x{window.height()}, not the whole screen")
    if quiet := script.silent():
        said.append(f"nothing is said to change where one presses: {', '.join(quiet)}")
    said += uncaught(script)
    count, last = 0, ""

    def picture(what: str) -> None:
        nonlocal count
        if args.pictures is not None:
            count += 1
            window.grab().save(str(args.pictures / f"{count:02}-{what}.png"))
            if (beside := window.presenters.shown) is not None:
                beside.grab().save(str(args.pictures / f"{count:02}-{what}-presenter.png"))

    def seen(what: str) -> None:
        picture(f"{last}-{what}")
        if what == "asked":  # the checks of each unit, where the person is asked
            at = script.step(last)
            said.extend(
                at_a_step(window, at, bool(args.voices), lambda how: picture(f"{last}-{how}"))
            )
            if at.also:
                picture(f"{last}-got-one")

    def entered(step: str) -> None:
        nonlocal last
        if last and step != last:
            picture(f"{last}-after")
        last = step

    if args.pictures is not None:
        args.pictures.mkdir(parents=True, exist_ok=True)
        for old in args.pictures.glob("[0-9][0-9]-*.png"):  # of the last rehearsal
            old.unlink()
    # the answer box is there, as when it is presented (the stand-in types nothing)
    log = AnswerLog(folder / "answers.jsonl", script, args.script.name)
    if args.one_window:  # the speaking box takes the answers, and offers those a step names
        window.scripts.keep_answers(log)
    else:
        window.scripts.answers = log
    run = run_test(
        window,
        script,
        each=entered,
        saw=seen,
        strict=True,
        folder=args.script.parent,
        one_window=args.one_window,
    )
    picture(f"{last}-after")
    for step, says in run.person.answered.items():  # what the stand-in clicked is in the file
        if log.last_chosen(step) != says:
            said.append(f"{step}: the offered answer {says!r} was clicked, and is not kept")
    wrong = bool(said) or any(r.state == "failed" for r in run.results.values())
    wrong = wrong or run.ended != "Finished"
    if args.voices:
        kept = args.recordings or folder / "recordings"
        good, told = said_by_the_voice(window, script, kept, args.hearing or "")
        wrong = wrong or not good
        said += told
    said += [*run.report(), run.strip().says]
    window.close()
    result = args.inside / "result"  # whole, before it is there under its name
    result.write_text(f"{int(wrong)}\n" + "\n".join(said), encoding="utf-8")
    result.replace(args.inside / DONE)
    return int(wrong)


__all__ = ["main", "parse", "read_voices", "rehearse", "run_test", "size", "use_recordings"]
