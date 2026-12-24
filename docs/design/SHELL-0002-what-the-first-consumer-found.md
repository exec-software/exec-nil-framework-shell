# SHELL-0002: what the first consumer found

[SHELL-0001](SHELL-0001-the-surface.md) was written before anything had been
built on this framework. Antimatter: Particle was the first thing, and it found
three faults and one gap. They are recorded here rather than folded silently
into the first record, because what a design gets wrong before it has a consumer
is worth knowing.

## A key burst was thrown away

`next-key` read whatever the terminal had, decoded one key, and dropped the
rest. `Key.used` — the number of bytes the key consumed — was computed and never
looked at.

A read brings back everything waiting, which is routinely more than one key: a
paste is hundreds of bytes, and anyone typing faster than the frame budget sends
several. Everything after the first was lost. In Particle this showed up as
typing `/help` and seeing `/`.

The fix is a `typed-ahead` field on the surface. A call decodes one key, keeps
the remainder, and only reads from the terminal when there is nothing left. A
burst is therefore delivered one key per call, with no further reads and nothing
dropped.

One guard went in with it: a key reporting that it used no bytes would spin
forever on the same byte, so the surface steps over one. A byte it cannot
understand costs a byte, not a hang.

This is the kind of fault a framework cannot find in its own tests, because the
test types one key and waits. The pseudo-terminal check now writes a whole
command in one `write`, which is how a paste arrives.

## A panel with an empty title drew a gap

`panel` always cut a hole in the top edge for its title, so a title that was
empty — a value that happens to be empty today rather than a decision to have no
title — produced `╭─  ────────`. It read as a fault in the program.

An empty title is now a plain border.

## Wrapping ignored the newlines in its input

`place-wrapped` wrapped on width and treated the whole content as one paragraph.
Text from a model arrives full of line breaks — lists, code, paragraphs — and
flowing all of it together is the surest way to make an answer unreadable.

Breaking is now `wrap-to`'s, which honours a newline as a break, wraps within
each line, and keeps an empty line as an empty row because a blank line between
paragraphs is what makes prose readable.

## The gap: measuring without drawing

Particle needed to know how many rows text would take before drawing any of it,
to lay out a scrolling region. The only way to find out was to draw it, which
answers the question by doing the thing the answer was needed for.

`wrap-to` is that measurement, and `place-wrapped` is now expressed in terms of
it — so the rows a caller counts are the rows that will be drawn, by
construction rather than by both implementations agreeing.

The surface check caught this one being right: the picture of the drawn frame
did not change when the drawing was rewritten to use it.

## What this says about the model

Nothing in SHELL-0001 needs revising. The frame model, the diff, measurement in
cells and time-driven motion all survived their first consumer unchanged, and
the thing Particle most relied on — that publishing an unchanged frame writes
nothing — was already asserted by the suite.

What the first consumer found was, in every case, a paragraph that had been
written and never used in anger: a field computed and not read, a branch not
taken, an input shape not met. The lesson is narrow and worth stating: a
framework's own tests exercise the paragraphs their author was thinking about.
A consumer exercises the ones they were not.
