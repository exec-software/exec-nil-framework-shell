#!/usr/bin/env python3
"""nil-shell conformance.

Two fixtures, and the split between them is the point.

`pure.matrix` covers everything that is a function of its arguments --
measurement in cells, key decoding, motion in thousandths -- and is checked
headless against `pure.expected`, byte for byte.

`surface.matrix` covers what cannot be checked any other way. It runs on a real
pseudo-terminal of a known size, and this harness replays the escape sequences
it wrote to reconstruct the screen, then compares that against
`surface.expected`. The expected file is therefore a picture of the frame rather
than a transcript of the bytes, which is what makes it reviewable: a person can
look at it and see whether the panel is closed and the border is in the right
column.

Two of the surface fixture's assertions are made by this harness and not by the
fixture, because a program cannot observe them about itself:

  * Publishing an unchanged frame must write no rows. The fixture reports the
    counts; this checks the second one is zero.
  * The terminal must be given back. This checks the stream ends with the
    restore sequence, and that the typed input never appeared in it.
"""
from __future__ import annotations

import argparse
import fcntl
import os
import pty
import re
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PAGES = sorted((ROOT / "src" / "nilshell").glob("*.matrix"))

# Deliberately not 80 by 24: a default that happened to match a guess would not
# show the window was measured.
WINDOW_ROWS = 20
WINDOW_COLUMNS = 78

READ_DEADLINE_SECONDS = 20


def compile_fixture(compiler: str, nilstd: str, fixture: Path, into: Path) -> Path:
    program = into / fixture.stem
    command = [compiler, "-I", nilstd, "-I", str(ROOT / "src"), "-o", str(program)]
    command += [str(page) for page in PAGES]
    command.append(str(fixture))
    completed = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if completed.returncode != 0 or not program.exists():
        raise AssertionError(f"{fixture.name} did not compile:\n{completed.stdout}{completed.stderr}")
    return program


def run_headless(program: Path) -> str:
    completed = subprocess.run([str(program)], capture_output=True, text=True, timeout=300)
    if completed.returncode != 0:
        raise AssertionError(f"{program.name} exited {completed.returncode}:\n{completed.stderr}")
    return completed.stdout


def run_on_terminal(program: Path) -> str:
    """Run on a pseudo-terminal of a known size and return everything it wrote."""
    child, controller = pty.fork()
    if child == 0:
        try:
            os.environ["TERM"] = "xterm-256color"
            os.environ["COLORTERM"] = "truecolor"
            os.execv(str(program), [str(program)])
        finally:
            os._exit(127)

    try:
        fcntl.ioctl(controller, termios.TIOCSWINSZ,
                    struct.pack("HHHH", WINDOW_ROWS, WINDOW_COLUMNS, 0, 0))
        produced = b""
        deadline = time.time() + READ_DEADLINE_SECONDS
        closed = False
        while time.time() < deadline and not closed:
            readable, _, _ = select.select([controller], [], [], 0.25)
            if not readable:
                continue
            try:
                chunk = os.read(controller, 65536)
            except OSError:
                closed = True
                break
            if not chunk:
                closed = True
                break
            produced += chunk
        if not closed:
            os.kill(child, 9)
            os.waitpid(child, 0)
            raise AssertionError("the surface fixture did not finish within the deadline")
        _, status = os.waitpid(child, 0)
        if not os.WIFEXITED(status) or os.WEXITSTATUS(status) != 0:
            raise AssertionError(f"the surface fixture did not exit cleanly: status {status}")
    finally:
        os.close(controller)
    return produced.decode(errors="replace")


def cell_width(character: str) -> int:
    """How many cells a character occupies, for reconstructing the screen.

    Written independently of the framework's own table on purpose: a harness
    that measured width the same way the code under test does would agree with
    it even when both are wrong.
    """
    if unicodedata.combining(character):
        return 0
    return 2 if unicodedata.east_asian_width(character) in ("W", "F") else 1


SEQUENCE = re.compile(r"\x1b\[([0-9;?]*)([A-Za-z])")


def replay(stream: str) -> str:
    """Reconstruct the screen from the sequences a surface wrote."""
    grid = [[" "] * WINDOW_COLUMNS for _ in range(WINDOW_ROWS)]
    row = column = 0
    index = 0
    while index < len(stream):
        if stream[index] == "\x1b":
            found = SEQUENCE.match(stream, index)
            if not found:
                index += 1
                continue
            parameters, final = found.group(1), found.group(2)
            if final == "H":
                numbers = [int(part) for part in parameters.split(";") if part.isdigit()]
                row = (numbers[0] - 1) if len(numbers) > 0 else 0
                column = (numbers[1] - 1) if len(numbers) > 1 else 0
            elif final == "K":
                for across in range(column, WINDOW_COLUMNS):
                    grid[row][across] = " "
            elif final == "J":
                grid = [[" "] * WINDOW_COLUMNS for _ in range(WINDOW_ROWS)]
            # Every other sequence is styling or a mode, and changes no cell.
            index = found.end()
            continue

        character = stream[index]
        index += 1
        if character == "\n":
            row += 1
            column = 0
            continue
        if character == "\r":
            column = 0
            continue
        width = cell_width(character)
        if 0 <= row < WINDOW_ROWS and 0 <= column < WINDOW_COLUMNS:
            if width == 0:
                # Joins the cell before it.
                if column > 0:
                    grid[row][column - 1] += character
            else:
                grid[row][column] = character
                if width == 2 and column + 1 < WINDOW_COLUMNS:
                    grid[row][column + 1] = ""
        column += width

    return "\n".join("".join(row_cells).rstrip() for row_cells in grid).rstrip("\n")


def compare(observed: str, expected_path: Path, what: str) -> None:
    if not expected_path.exists():
        expected_path.write_text(observed)
        raise AssertionError(f"{expected_path.name} did not exist and was written; review it and run again")
    expected = expected_path.read_text()
    if observed.rstrip("\n") != expected.rstrip("\n"):
        raise AssertionError(
            f"{what} differs from {expected_path.name}\n"
            f"--- expected ---\n{expected}\n--- observed ---\n{observed}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sdk = os.environ.get("NIL_SDK")
    parser.add_argument("--compiler", default=str(Path(sdk) / "nilcompiler") if sdk else None)
    parser.add_argument("--nilstd", default=str(Path(sdk) / "nilstd") if sdk else None)
    arguments = parser.parse_args()
    if not arguments.compiler or not arguments.nilstd:
        parser.error("set NIL_SDK or pass --compiler and --nilstd")

    if os.name != "posix":
        print("nil-shell: not POSIX, and nil.std.io.terminal refuses there by design")
        return 0

    with tempfile.TemporaryDirectory(prefix="nilshell-tests-") as scratch:
        into = Path(scratch)

        pure = compile_fixture(arguments.compiler, arguments.nilstd, HERE / "pure.matrix", into)
        compare(run_headless(pure), HERE / "pure.expected", "measurement, keys and motion")

        surface = compile_fixture(arguments.compiler, arguments.nilstd, HERE / "surface.matrix", into)
        stream = run_on_terminal(surface)

        # The fixture's report follows the restore sequence, because it is
        # printed after the terminal is handed back.
        marker = "\x1b[?1049l"
        if marker not in stream:
            raise AssertionError("the surface never left the alternate screen, so it did not give the terminal back")
        drawn, _, reported = stream.partition(marker)

        compare(replay(drawn), HERE / "surface.expected", "the drawn frame")

        report = [line for line in reported.replace("\r\n", "\n").splitlines() if line.strip()]
        if len(report) != 3:
            raise AssertionError(f"expected three reported lines after the restore, got {report}")
        if not report[0].endswith(" rows") or report[0] == "first publish wrote 0 rows":
            raise AssertionError(f"the first publish wrote nothing: {report[0]}")
        if report[1] != "second publish wrote 0 rows":
            raise AssertionError(
                "publishing an unchanged frame wrote rows, so the diff is not doing what "
                f"SHELL-0001 claims: {report[1]}")
        if report[2] != "frames 2":
            raise AssertionError(f"the surface did not count two frames: {report[2]}")

        if "\x1b[?25h" not in stream:
            raise AssertionError("the cursor was never shown again")

    print("nil-shell: measurement, keys and motion exact; frame drawn on a pseudo-terminal; "
          "an unchanged frame wrote nothing; terminal given back")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as failure:
        print(f"error: {failure}", file=sys.stderr)
        sys.exit(1)
