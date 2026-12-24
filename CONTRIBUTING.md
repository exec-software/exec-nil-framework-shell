# Contributing

Read `docs/design/SHELL-0001-the-surface.md` first. The API looks arbitrary without the four
properties it records, and most proposed changes turn out to be an argument with one of them — which
is a fine thing to argue with, as long as the argument is explicit.

## Checks

Everything must type-check and the fixtures must pass on a real pseudo-terminal:

```sh
python3 tests/run_tests.py --compiler <path-to-nilcompiler> --nilstd <path-to-nilstd/src>
```

That compiles every page, runs the pure fixtures headless and drives the surface fixture on a pty
with a known window size and known keys. A change that cannot be checked that way is a change whose
effect nobody can see.

## Adding to the drawing vocabulary

`draw.matrix` is a commitment, not a convenience. A new paragraph needs an argument about the
visual language of a terminal, not about what would be easier to call. "The caller can already do
this with two `place` calls" is usually the answer, and "it would look nice" never is — a terminal
has one unit, a cell with a character in it, and a vocabulary that pretends otherwise produces
surfaces that look like a worse version of a desktop.

A paragraph that holds state is not a drawing paragraph. See the design record on why there are no
widgets.

## Adding a role

A role is a reason to distinguish something on screen, not a colour somebody wants. If two roles
would resolve to the same thing in the default theme, there is one role. If a role cannot be
described without naming a colour, it is not a role.

## Adding an escape sequence

It goes in `sequences.matrix` with a comment saying what it does to the terminal, and nowhere else.
Anything that writes a query and reads a reply needs an argument against the design record, which
rejects the whole class: the reply arrives in the stream the person is typing into.

## Writing a program against this

Compose from state and the clock. If a program needs to remember what it drew last frame, the frame
model is being worked around and something is about to go subtly wrong.
