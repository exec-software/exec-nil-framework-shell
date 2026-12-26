# SHELL-0001: The surface

- **Status:** Implemented. The surface, the diff, key decoding, drawing and motion all run and are
  exercised on a pseudo-terminal by `tests/`.
- **Scope:** What this framework is, the four properties every signature follows from, and what is
  deliberately absent.

## Context

A terminal is a grid of character cells and a stream of bytes. Everything a program wants to do
with one — draw a panel, animate a spinner, respond to an arrow key — is expressible in terms of
those two things, and almost every program that tries ends up with the same four bugs:

1. **It writes escape sequences inline**, so the question "what can this do to my terminal" has no
   answer short of reading all of it.
2. **It counts characters where the terminal counts cells**, so the first emoji in a status line
   pushes a border past the right edge, the terminal wraps it, and every row below is one place
   out.
3. **It clears before it redraws**, so the screen flickers, and the flicker gets worse the more
   there is to draw.
4. **It animates on a frame counter**, so the motion slows down under load — the spinner stops
   turning precisely when the machine is busy and the person most needs to know something is
   happening.

None of those are hard problems. All four are inevitable when every program solves them again.
`nil.std.io.terminal` ([NIL-0038](https://github.com/exec-software/exec-nil-framework/blob/68c2b8e64e30364f0b854eb218a0953d0ed1592b/docs/design/NIL-0038-the-terminal-below-the-console.md))
removed the part that needs a kernel; this removes the part that does not.

## The model

**A frame is a complete description of the screen. Publishing it is a diff.**

A program composes a frame from its own state and the clock, places everything it wants shown, and
publishes. The surface renders each row to the bytes a terminal would need, compares against what it
last published, and writes only the rows that differ — in a single write.

The alternative is incremental drawing: remember what is on screen and emit the difference by hand.
It is rejected because the memory is the bug. Two parts of a program that both draw to row 4 cannot
each know what the other left there, and the failure is not a crash but a screen that is subtly
wrong in a way that depends on the order things happened in. Describing the whole screen is the
only formulation where a frame cannot be wrong for a reason outside itself.

The diff is what makes that affordable. A still frame writes zero bytes. A frame whose spinner
advanced writes one row. The cost of "describe everything, every tick" is paid in memory and
arithmetic, which are cheap, rather than in terminal bandwidth, which is not.

## Four properties, and the signatures that follow

### The window is measured every frame

`begin-frame` asks the operating system for the size. Not once at open, not on a signal — every
frame.

A cached size is wrong between the moment the person drags the window and the moment the program
notices, and a layout computed from a stale measurement draws outside the window or leaves a band
of the previous frame behind. The measurement is a system call, not a round trip to the terminal,
so the cost is a few microseconds against a frame budget of tens of milliseconds.

When the size has changed, the surface's record of what is on screen is **cleared**, so the next
publish writes every row. After a terminal reflows its buffer, the previous frame's contents are
wherever the terminal decided to put them, which is not something a diff can be computed against.
This is also the only place the framework clears the screen.

### Placing outside the frame is dropped, never wrapped

`place` ignores a row outside the frame and cuts text at the right edge, on a character boundary.

Wrapping is the dangerous failure. A terminal that wraps pushes every row below the overflow down
by one, so a single over-long line misplaces the whole frame and every subsequent diff is computed
against a screen that no longer matches. Dropping loses the tail of one string. A two-cell
character with one cell left is dropped rather than half-drawn, because a terminal shown half of one
draws a replacement box and loses the column anyway.

### Measurement is in cells

`display-width`, not `length`, is what every layout decision asks. A letter outside ASCII is two to
four bytes and one cell; a CJK character or an emoji is one scalar and two cells; a combining mark
is a scalar and no cells at all.

This is the single most common defect in terminal interfaces and it is cumulative: the error does
not stay in the string that caused it, it moves the border, and the moved border reads as a font
problem rather than a measurement problem. `measure.matrix` carries a UTF-8 decoder and the
published wide and combining ranges to get it right.

What it still does not do is **graphemes**. A family emoji built from four people and three joiners
is one grapheme, several scalars, and a width no two terminals agree on. The table here answers for
the scalars; a sequence is measured as the sum of its parts, which is right for the common cases and
wrong for the composed ones. Stated in `docs/platform-support.md` rather than implied away.

### Motion is a function of elapsed time

Every paragraph in `motion.matrix` takes milliseconds since the surface opened.

The frame-counter version of a spinner is one line shorter and wrong in the case that matters. When
the machine is loaded and frames arrive late, counter-driven motion slows down, so the animation
that exists to say "this program is still alive" slows to a crawl exactly when that claim is in
doubt. Time-driven motion drops frames instead, which is what the eye expects of anything moving
behind a shutter.

Everything is in **thousandths**. A proportion is an integer in 0..1000, so a bar and the number
printed beside it cannot disagree because one rounded and the other truncated.

## Roles, never values

No program above this framework names a colour, and no part of this framework other than
`theme.matrix` knows what a role looks like. Two reasons, and the second is the stronger one:

- A program that picks `#ff8800` has picked it for every terminal, including the light-background
  one where it is unreadable and the sixteen-colour one where it is approximated to something else.
- **The palette is the person's.** They chose it, their other programs honour it, and a program that
  paints absolute colour over the top looks foreign in their own window.

The default theme therefore contains no absolute colour: every role resolves to a palette index or
an attribute (dim, bold, reverse). A program that wants a particular look builds its own theme and
owns that decision somewhere a reader can find it.

`NO_COLOR` is honoured, and honoured first, because it is a request from the person rather than a
property of the terminal.

## What is deliberately absent

**Widgets with state.** No focus model, no scroll view, no list with a selection, no text field.
Each of those is a small program: it owns state, it interprets keys, and the way it should behave
depends on what it is for. A framework that ships one has decided how every program's list behaves,
and the decision is invisible until somebody wants a different one. `place-wrapped` and `bar` are
here because they are arithmetic over a frame; a list is not.

This is a position to revisit, not a principle. The thing that would change it is two programs in
this house writing the same selection logic — at which point the rule at the top of every
`AGENTS.md` applies, and it moves here.

**Querying the terminal.** Several useful things can be asked of a terminal by writing a query and
reading the reply: the size, the palette, whether it supports a feature. None are used. The reply
arrives in the same stream the person is typing into, so a terminal that does not answer leaves the
program blocked forever and a person who types during the wait has their keystrokes eaten by the
parser looking for a reply. The size comes from a system call instead, which cannot hang. Colour
depth comes from the environment, which can be wrong but cannot hang.

**A screen the program did not describe.** There is no "print a line and keep going" mode beside
the frame model. A program wanting that should use `nil.std.io.console`, which does it properly;
mixing the two in one surface means the diff is computed against a screen something else has
scrolled.

**Mouse input.** It is a CSI sequence away and the decoder would handle it. It is absent because
nothing here has needed it, and a reporting mode that is enabled and not consumed leaves a terminal
emitting sequences into whatever runs next.

## The Escape problem

Escape is one byte. Up-arrow is three bytes, the first of which is Escape. There is no way to tell
them apart except by waiting, and waiting is a judgement about how long.

`decode-key` refuses to make it: a buffer that ends inside an unfinished sequence answers
`KEY-PENDING`, and the decision belongs to the caller, which knows its own frame budget. `next-key`
makes it one way — a 30-millisecond second wait, shorter than a person can notice and longer than
the gap between the bytes of one sequence on any connection worth drawing over. A program needing a
different answer calls the decoder directly.

Splitting it this way is the point. The ambiguity is real and permanent; what a framework can do is
keep it in one place and name it, rather than hard-code a timeout in a decoder where nobody will
find it.

## Who owns Ctrl-C

`open-surface` takes an interrupt mode and does not default it. A program that takes the interrupt
as a key owes the person another way out, and nothing here can check that it has one — so the
choice is made at the call site, in a word, where a reviewer will see it.

The demo takes it as a key and offers `q` and Escape. A program that takes it as a key and offers
nothing cannot be stopped, which is the one failure mode a terminal framework must not make easy to
reach by accident.
