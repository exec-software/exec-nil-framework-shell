# API

Every paragraph, by page. The reasoning behind the shape is in
[SHELL-0001](design/SHELL-0001-the-surface.md); this is the reference.

Two conventions hold throughout:

- **Cells, not bytes.** Every width, column and measurement is in terminal cells.
- **Thousandths.** Every proportion is an integer in 0..1000.

One naming quirk is worth explaining before the tables: a parameter is called `screen` where it
holds a `Surface` and `drawn` where it holds a `Frame`. That is not a preference. A Matrix parameter
whose name folds onto a type's name resolves in the type checker and then fails in code generation,
so `receives surface as Surface` is not spellable. It is recorded in `AGENTS.md` with the other
constraints the compiler imposed on this code.

## `nilshell.types` — the records

| Record | Fields |
| --- | --- |
| `Scalar` | `code-point`, `bytes-used`, `cells` |
| `Theme` | `name`, `colour-depth`, `enters`, `leaves` |
| `Key` | `name`, `glyph`, `used` |
| `Row` | `cells`, `roles`, `touched` |
| `Frame` | `columns`, `rows`, `lines`, `cursor-row`, `cursor-column`, `cursor-shown` |
| `Surface` | `columns`, `rows`, `styling`, `published`, `opened-at`, `frames`, `interrupt-mode` |

They are on one page because a parameter cannot share a name with a type declared beside it.

## `nilshell.surface` — the terminal, and frames

| Paragraph | Answers |
| --- | --- |
| `open-surface with interrupt-mode` | `Result of Surface, text` |
| `close-surface with screen` | `Result of number, text` |
| `begin-frame with screen` | `Frame`, sized to the window now |
| `place with drawn, row-index, column, content, role` | the column just past what was written |
| `place-cursor with drawn, row-index, column` | — |
| `publish with screen, drawn` | `Result of number, text` — how many rows were written |
| `next-key with screen, budget-ms` | `Result of Option of Key, text` |
| `elapsed-ms with screen` | milliseconds since the surface opened |

`interrupt-mode` is `nil.std.io::TERMINAL-INTERRUPT-SIGNALS-THE-PROCESS` or
`TERMINAL-INTERRUPT-ARRIVES-AS-A-KEY`. There is no default: a program that takes the interrupt as a
key owes the person another way out, and the choice belongs at the call site where a reviewer sees
it.

`open-surface` refuses when output is not a terminal. That refusal is the useful behaviour.

`begin-frame` measures the window. If it changed, the surface forgets what is on screen and the
next publish writes everything.

`place` drops anything outside the frame and cuts at the right edge on a character boundary. A
two-cell character with one cell left is dropped rather than half-drawn.

`publish` writes only the rows that differ, in one write. An unchanged frame writes nothing, which
`tests/run_tests.py` asserts.

`next-key` both paces the frame loop and reads the keyboard, so a key never waits for a frame nor a
frame for a key. `Option.None` means nothing was typed within the budget, which is the normal answer.

## `nilshell.measure` — cells

| Paragraph | Answers |
| --- | --- |
| `display-width with content` | the cells the text occupies |
| `scalar-at with content, index` | `Scalar` — one decoded character and its width |
| `is-wide with code-point` | whether it takes two cells |
| `is-combining with code-point` | whether it takes none |
| `truncate-to with content, cells` | the text that fits, cut on a character boundary |
| `elide-to with content, cells` | the same, marked with `…` taken out of the budget |
| `pad-to with content, cells` | exactly `cells` wide, whatever went in |
| `pad-start-to with content, cells` | the same, padded on the left |
| `repeated with glyph, count` | a run of one glyph |

`display-width`, not `nil.std.text::length`, is what a layout decision asks. See
[platform support](platform-support.md) for what the width table covers.

## `nilshell.keys` — bytes into key presses

| Paragraph | Answers |
| --- | --- |
| `decode-key with buffer, index` | `Key` |
| `is-character with pressed` | whether it is a typed character rather than a named key |
| `is-interrupt with pressed` | whether it is Ctrl-C |

`Key.name` is `"character"` for typed text, with the characters in `glyph`. Named keys:
`up`, `down`, `left`, `right`, `home`, `end`, `insert`, `delete`, `page-up`, `page-down`, `enter`,
`tab`, `shift-tab`, `backspace`, `escape`, `ctrl-space`, `ctrl-a`..`ctrl-z`, `alt-<character>`, and
a `shift-`, `alt-` or `ctrl-` prefix on an arrow or navigation key. `unknown` for a sequence that
parsed and was not recognised.

`KEY-PENDING` with `used` of 0 means the buffer ends inside an unfinished sequence. Read again,
append, decode again. `next-key` handles this; a program decoding for itself must.

## `nilshell.draw` — the drawing vocabulary

| Paragraph | Draws |
| --- | --- |
| `fill with drawn, row-index, column, width, glyph, role` | a run of one glyph |
| `rule with drawn, row-index, column, width, role` | a horizontal line |
| `place-right with drawn, row-index, column, width, content, role` | text ending at the right edge |
| `place-centre with drawn, row-index, column, width, content, role` | text centred in a span |
| `frame-region with drawn, row-index, column, width, height, role` | a border |
| `panel with drawn, row-index, column, width, height, title, edge-role, title-role` | a border with a title in its top edge |
| `bar with drawn, row-index, column, width, filled-thousandths, track-role, fill-role` | a reading |
| `label-row with drawn, row-index, column, width, label, stated, label-role, value-role` | a label left, a value right |
| `place-wrapped with drawn, row-index, column, width, height, content, role` | wrapped text; answers rows used |

`bar` draws the leading partial cell with a part-width glyph, which is the difference between a bar
that moves smoothly and one that jumps a whole cell at a time.

There are no widgets. See the design record for why.

## `nilshell.motion` — what happens between frames

Every paragraph takes elapsed milliseconds.

| Paragraph | Answers |
| --- | --- |
| `cycle with elapsed-ms, period-ms` | where a repeating cycle has got to, in thousandths |
| `breathe with elapsed-ms, period-ms` | a cycle that goes out and comes back |
| `eased with progress` | smoothstep over a proportion |
| `between with start-at, finish-at, progress` | an eased interpolation between two whole numbers |
| `spinner with elapsed-ms` | a braille spinner frame — something is working |
| `waiting-mark with elapsed-ms` | a slower mark — something is waiting on someone else |
| `wave with elapsed-ms, width` | a travelling wave of blocks |
| `revealed with content, progress` | text revealed a character at a time |
| `caret with elapsed-ms` | a blinking caret for a drawn text field |

The distinction between `spinner` and `waiting-mark` is worth drawing on screen: a person reading
the difference knows whether to wait or to intervene.

## `nilshell.theme` — roles

| Paragraph | Answers |
| --- | --- |
| `default-theme` | the person's palette, used structurally |
| `plain-theme` | no sequences at all |
| `detect-colour-depth` | `COLOUR-NONE`, `COLOUR-SIXTEEN` or `COLOUR-FULL` |
| `role-enter with styling, role` | the sequence that enters a role |
| `reset-sequence` | the sequence that returns the terminal to normal |

Roles: `ROLE-PLAIN`, `ROLE-QUIET`, `ROLE-STRONG`, `ROLE-ACCENT`, `ROLE-SUCCESS`, `ROLE-WARNING`,
`ROLE-DANGER`, `ROLE-SELECTED`, `ROLE-EDGE`, `ROLE-INPUT`.

`NO_COLOR` is honoured first, because it is a request from the person rather than a property of the
terminal.

## `nilshell.sequences` — the escape vocabulary

`enter-alternate-screen`, `leave-alternate-screen`, `hide-cursor`, `show-cursor`, `clear-screen`,
`clear-to-line-end`, `move-to with row-index, column-index`, `restore-terminal`.

Every escape sequence this framework writes is in that file and nowhere else, so the question "what
can this do to my terminal" has a short answer. Nothing here queries the terminal; see
[SECURITY.md](../SECURITY.md).
