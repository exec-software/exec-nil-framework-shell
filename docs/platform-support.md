# Platform support

What has actually been run, and what has not. Written as a record rather than as a claim: "supported
in code" is not "present in the running system".

## Hosts

| Host | State |
| --- | --- |
| Linux | **Working.** Every page compiles, the fixtures pass, and `examples/demo.matrix` has been run on a pseudo-terminal and in a real one. |
| macOS | **Untested.** Nothing here is platform-specific — the framework is Matrix over `nil.std.io.terminal`, whose POSIX implementation covers macOS — but it has not been run on a Mac. |
| Windows | **Refused, and the refusal says so.** `open-surface` answers with an error naming the limit. |

Windows is not a gap in this repository. `nil.std.io.terminal` has no Windows implementation
([NIL-0038](https://github.com/exec-software/exec-nil-framework/blob/68c2b8e64e30364f0b854eb218a0953d0ed1592b/docs/design/NIL-0038-the-terminal-below-the-console.md)),
so there is no raw mode and no window measurement to build on. The console API can do all of it;
when it is implemented upstream this framework should work unchanged, because nothing here touches
a system call.

## Execution routes

Interpreter-backed only, because `nil.std.io.terminal` is. A natively compiled program built with
`--native` will not find the terminal intrinsics.

## What the width table covers

`measure.matrix` carries a UTF-8 decoder and a range table, and the table is the published East
Asian Wide and Fullwidth ranges plus the common combining ranges. It is right for:

- ASCII and Latin, including accented letters that are two bytes and one cell.
- Combining marks, which take no cell of their own.
- CJK, Hangul, Yi, the fullwidth forms, and the supplementary ideographic planes.
- The emoji blocks every terminal in common use draws double-width, including the
  single-code-point exceptions below U+2E80 (`⌚`, `⏳`, `⚡`, `✅` and the rest of that set).

What it does **not** do:

**Grapheme clusters.** A family emoji assembled from four people and three zero-width joiners is one
grapheme, seven-plus scalars, and a width no two terminals agree on. This measures the scalars: the
joiners contribute nothing and each person contributes two, so the sum is larger than what most
terminals draw. A flag built from two regional indicators has the same problem. Anything that
composes emoji from parts will be measured wider than it appears.

**Variation selectors beyond U+FE0F.** `U+FE0E` (text presentation) and `U+FE0F` (emoji
presentation) are treated as combining and contribute nothing, which is right for the width of the
selector and wrong for its effect: `U+FE0F` can turn a one-cell character into a two-cell one on
some terminals.

**Terminal disagreement.** Even where Unicode is unambiguous, emulators differ — the same glyph is
one cell in one terminal and two in another, and there is no way to ask without a query this
framework rejects on other grounds. The table matches what xterm, the VTE family, Kitty and
Alacritty do for everything in the ranges above.

The practical consequence: a surface built from text, box characters and the common emoji aligns
exactly. A surface that places composed emoji sequences will have a border a cell or two out on the
rows that carry them. That is a real limitation and not a rounding error.

## What is verified, and by what

`tests/run_tests.py`:

- **Measurement, key decoding and motion** — checked headless against `tests/pure.expected`, byte
  for byte. Every width case above, every key spelling including both Return bytes, both
  arrow encodings, a modified arrow, an Alt key and both forms of an unfinished sequence.
- **A frame on a real terminal** — `tests/surface.matrix` is run on a pseudo-terminal of 78 by 20,
  and the harness replays the escape sequences it wrote to reconstruct the screen, which is
  compared against `tests/surface.expected`. The expected file is a picture of the frame, so a
  reviewer can see whether the panel is closed and the border is in the right column. The harness
  measures character width with Python's own Unicode tables rather than the framework's, so a
  harness that agreed with the code under test when both were wrong would still fail.
- **The diff** — the fixture publishes the same frame twice and reports the rows written each time.
  The second must be zero. This is the claim the whole design rests on.
- **Giving the terminal back** — the stream must leave the alternate screen and show the cursor.

Additionally run by hand, not automated: resizing a window mid-run (the frame redraws completely),
and leaving via `q`, Escape and Ctrl-C.

## What is not verified

- Anything on macOS or Windows.
- Behaviour over a slow link. The diff makes a frame small, and no measurement of what it looks like
  over a high-latency connection has been taken.
- Any terminal other than the VTE family and a Linux pseudo-terminal. The sequences used are the
  common subset and the theme resolves to the palette, so there is reason to expect the rest to
  work — but reason to expect is not evidence.
