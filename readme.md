<!--
Copyright (C) 2026 Execute Software.  All rights reserved.
SPDX-License-Identifier: MIT
-->

# nil-shell

Build animated terminal interfaces in [Matrix](https://github.com/exec-software/exec-nilf).
Describe the whole screen from your application's state and the current time.
nil-shell measures the terminal on each frame and writes only the rows that
changed. A resize triggers a full redraw.

[Support Execute Software on Ko-fi](https://ko-fi.com/execsoftware)

The [interactive demo](examples/demo.matrix) combines a spinner, an animated
progress bar, a wrapping panel, and keyboard input. Here is a frame from a
64-column terminal.

```text
  Antimatter · Particle                               64 by 20
  ────────────────────────────────────────────────────────────

  ⠙ working
  ◟ waiting on a model
  ▃▄▅▆▆▅▅▄▃▂▁

  context used                                     584 of 1000
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━─────────────────────────

  ╭─ what this is ───────────────────────────────────────────╮
  │ A frame is composed from scratch every tick and          │
  │ published as a diff, so a still frame costs nothing and  │
  │ a changed row costs one row. Resize the window: it is    │
  │ measured every frame.                                    │
  │                                                          │
  ╰──────────────────────────────────────────────────────────╯
           q or Escape to leave  ·  any key to count
```

## Run the demo

Use an interactive Linux terminal and an interpreter-backed NIL build with
[`nil.std.io.terminal`](https://github.com/exec-software/exec-nilf/blob/68c2b8e64e30364f0b854eb218a0953d0ed1592b/docs/standard-library/terminal.md).
The revision in [framework-revision.txt](framework-revision.txt) predates
this API. For a compatible source tree, follow the
[SDK build guide at revision `68c2b8e`](https://github.com/exec-software/exec-nilf/blob/68c2b8e64e30364f0b854eb218a0953d0ed1592b/docs/getting-started/index.md).

Set `NIL_SDK` to the directory containing `nilcompiler` and `nilstd/`.
From the root of this repository, compile the library pages with the demo.

```sh
"$NIL_SDK/nilcompiler" -I "$NIL_SDK/nilstd" -o demo \
  src/nilshell/*.matrix examples/demo.matrix
./demo
```

Resize the window or press a key to see the frame update. Press **q** or
**Escape** to exit and restore the terminal. Leave the compiler in its
default bundled mode. The native backend lacks the terminal intrinsics.

## Draw a screen

1. Call `open-surface` and handle the returned result. Select whether an
   interrupt arrives as a key or signals the process. Redirected output
   returns an error so the application can switch to plain text.
2. Start each frame with `begin-frame`. Use its current dimensions to place
   text, rules, panels, and bars. Content clips at the window edge.
3. Call `publish` to write the changed rows, then `next-key` to wait for
   input up to a time budget. Drive motion from `elapsed-ms`. Progress and
   other proportions use integers between 0 and 1000.
4. Call `close-surface` on exit to leave the alternate screen and restore
   input mode and cursor visibility.

The [API reference](docs/api.md) covers layout, input decoding, roles, and
motion. Roles such as `ROLE-WARNING` use the terminal palette by default.
The application manages stateful behavior such as focus, selection, and
scrolling. The library is entirely Matrix and uses the NIL standard library
for terminal access.

## Platform support and tests

The terminal API requires POSIX. Linux has been exercised, macOS remains
untested, and Windows returns an error when opening a surface. Widths use
display cells. The width table sums Unicode scalar widths, which can
overestimate the width of joined emoji and flags. See the
[platform notes](docs/platform-support.md) for details.

Run the Python 3 fixtures to check cell widths, key decoding, motion, and a
complete frame on a pseudo-terminal. The test also checks that an unchanged
frame writes no rows and that the program restores the terminal.

```sh
python3 tests/run_tests.py --compiler "$NIL_SDK/nilcompiler" \
  --nilstd "$NIL_SDK/nilstd"
```

[Surface design](docs/design/SHELL-0001-the-surface.md) · [Integration notes](docs/design/SHELL-0002-what-the-first-consumer-found.md) · [Contributing](CONTRIBUTING.md) · [Contributors](contributors.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

## Source package

[Package NIL Shell with Djinn](docs/djinn.md).
