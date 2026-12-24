<!--
Copyright (C) 2026 Execute Software.  All rights reserved.
SPDX-License-Identifier: MIT
-->

# nil-shell

Animated surfaces in a terminal, for [Matrix and the NIL
Framework](https://github.com/exec-software/exec-nil-framework). Written in Matrix. No native code.

[Design](docs/design/SHELL-0001-the-surface.md) · [What the first consumer found](docs/design/SHELL-0002-what-the-first-consumer-found.md) · [API](docs/api.md) ·
[Platform support](docs/platform-support.md) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md)

## Status

**Working, and narrow.** The surface, the frame diff, key decoding, the drawing vocabulary and the
motion vocabulary all run, and `examples/demo.matrix` exercises every one of them on a real
terminal. What is not here: anything stateful enough to be called a widget. There is no focus
model, no scroll view, no list with a selection, no text field. Those are programs, and the
[design record](docs/design/SHELL-0001-the-surface.md) argues they should stay programs for now.

POSIX only, because [`nil.std.io.terminal`](https://github.com/exec-software/exec-nil-framework/blob/master/docs/standard-library/terminal.md)
is. On Windows `open-surface` refuses and says why.

## Why it is a framework

Drawing in a terminal is a generic concept, and this house writes more than one program that does
it. The rule in every `nil-*` repository's `AGENTS.md` is that a larger generic concept becomes its
own framework rather than growing inside its first consumer, and this is the second application of
it in a week: `nil.std.io.terminal` took the five operations only the kernel can perform, and this
takes everything above them.

The split is worth stating precisely, because it is the whole architecture:

| Layer | Owns | Where |
| --- | --- | --- |
| `nil.std.io.terminal` | is a terminal there, how big, raw mode, read, give back | the standard library |
| **nil-shell** | frames, the diff, key decoding, drawing, motion, roles | here |
| a program | what to show and what to do about a key | its own repository |

Nothing in the middle layer needs a system call, which is why there is no native code in this
repository and no provider to install.

## How it works

A frame is a **complete description of the screen**, composed from scratch every tick, and
publishing it is a **diff**.

```matrix
read nilshell.surface
read nilshell.draw

value screen is nilshell::open-surface with
    interrupt-mode being nil.std.io::TERMINAL-INTERRUPT-SIGNALS-THE-PROCESS

repeat forever
    value drawn is nilshell::begin-frame with screen being screen
    evaluate nilshell::place with drawn being drawn, row-index being 1, column being 2,
        content being "hello", role being nilshell::ROLE-ACCENT
    evaluate nilshell::publish with screen being screen, drawn being drawn
    !!! paces the animation and reads the keyboard in one call
    evaluate nilshell::next-key with screen being screen, budget-ms being 40
end repeat
```

Composing from scratch is the only way to write drawing code that stays correct: the alternative is
remembering what is already on screen and emitting the difference by hand, which goes wrong the
moment two parts of a program draw to the same row. The diff makes it cheap — a still frame writes
nothing, a frame that changed one row writes one row — and it makes it flicker-free, because
nothing is ever cleared before being redrawn.

Four properties follow, and every signature in the API follows from them:

- **The window is measured every frame.** A resize is noticed on the next frame and the surface
  redraws completely, because after a terminal reflows its buffer there is nothing left to diff
  against.
- **Placing outside the frame is dropped, never wrapped.** A terminal that wraps shifts every row
  below the overflow, so one long line would misplace the entire frame.
- **Measurement is in cells, not bytes.** An emoji is two cells, a combining mark is none, and a
  framework that counts bytes draws borders in the wrong column the first time somebody types `é`.
- **Motion is a function of elapsed time, never of a frame count.** Counter-driven animation slows
  down when frames arrive late, so the spinner that means "still working" visibly stops working
  exactly when the machine is busiest.

## Roles, not colours

Nothing above this framework names a colour. A caller asks for `ROLE-WARNING` and the theme decides,
which keeps a surface inside the palette the person chose for their terminal — and keeps it legible
on the light background and the sixteen-colour terminal nobody described to us. The default theme
contains no absolute colour at all: every role is a palette index or an attribute.

## Reading order

`docs/design/SHELL-0001-the-surface.md` first. The API looks arbitrary without the four properties
above, and most proposed changes turn out to be an argument with one of them — which is a fine
thing to argue with, as long as the argument is explicit.

## Licence

MIT. See [LICENSE](LICENSE).
