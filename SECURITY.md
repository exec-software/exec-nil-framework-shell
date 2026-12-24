# Security

nil-shell is early software. Report suspected vulnerabilities privately to the maintainers rather
than in a public issue.

## What this framework does to a terminal

A terminal interface is a program writing control codes into somebody's shell, and two of its
powers deserve naming rather than burying.

**It takes the terminal out of line mode.** While a surface is open there is no echo and no line
editing, and depending on the interrupt mode the program chose, Ctrl-C may not stop it. A program
that takes the interrupt as a key and offers no other way out cannot be interrupted — the person's
remaining options are closing the terminal or finding the process. `open-surface` has no default
interrupt mode for exactly this reason: the choice is made in a word at the call site.

`nil.std.io.terminal` restores the terminal at process exit even if the program never calls
`close-surface`, so a fault does not leave a dead shell. That safety net restores the line
discipline; it cannot restore the person's screen.

**Every escape sequence it writes is in `sequences.matrix`.** That file is the whole answer to what
this can do to a terminal, and it is short on purpose. Terminal escape sequences reach further than
drawing — there are sequences that report the window title, that change it, that set the clipboard,
and on some emulators that have been made to respond with text the terminal then treats as typed
input. None of those are here, and adding one needs an argument that survives this paragraph.

## Text from somewhere else

Anything placed on a frame is treated as characters to measure and draw. Control bytes in it are
not stripped, because `place` writes into cells rather than concatenating a line — a byte that is
not a printable scalar occupies its cell and nothing more.

That is a property of the frame model, not a sanitiser. A program that bypasses `place` and writes
to `nil.std.io.console` directly has no such protection, and text from a network, a file or a model
is exactly the text most likely to carry a sequence. Draw it through a frame.

## What a surface can see

While raw mode is active, every keystroke in that terminal goes to the program and not to the
shell — including anything the person pastes, which is how a password reaches a program that only
meant to read a menu choice. A surface that logs its input logs that too.
