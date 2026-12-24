# Repository guidance for coding agents

nil-shell draws animated surfaces in a terminal, in Matrix, with no native code. Read
`docs/design/SHELL-0001-the-surface.md` before any change to the model or the API.

## Non-negotiable

- **The public API is Matrix, and there is no native code.** Everything that needs a system call is
  in `nil.std.io.terminal`. If something here appears to need one, that is a standard-library gap:
  fix it upstream in `exec-nil-framework` and call it normally.
- **A frame is a complete description.** There is no incremental drawing path and no "write a line"
  mode beside the frame model. Publishing is a diff; that is an optimisation of the model, never an
  alternative to it.
- **The window is measured every frame.** Do not cache it, do not trust a signal, and do not
  compute a diff across a size change.
- **Cells, never bytes.** Every layout decision asks `display-width`. A paragraph that uses
  `nil.std.text::length` to decide where something goes is a bug.
- **Thousandths, not fractions.** A proportion is an integer in 0..1000 everywhere.
- **Time, never frame counts.** Motion is a function of elapsed milliseconds. A counter that
  advances per frame is rejected: it slows the animation down exactly when the machine is loaded.
- **Roles are named, never valued.** Nothing but `theme.matrix` knows what a role looks like, and
  the default theme holds no absolute colour.
- **Every escape sequence lives in `sequences.matrix`.** One file answers "what can this do to my
  terminal". A sequence written anywhere else is a bug even when it works.
- **A refusal is an answer.** `open-surface` refuses when output is not a terminal. Do not add a
  fallback that draws anyway; a program whose output is redirected should print lines.
- **Placing outside a frame is dropped, never wrapped.** One wrapped line misplaces every row below
  it and every diff after it.

## Two standing initiatives

House-wide, and they apply here.

1. **Build out the standard library.** Anything generic written here belongs in `nilstd`, not in
   this repository. No permission needed.
2. **A larger generic concept becomes its own framework.** This repository exists because of that
   rule; apply it again rather than letting this one grow a second concept inside it.

Language features and keywords may be added when something is genuinely missing. Matrix prose aims
for keyword reuse and less-is-more. Record any such change as a NIL-00xx design record upstream —
`escape` as a named character was added for this framework and is recorded in NIL-0038.

## Matrix constraints that shaped this code

Found by compiling, not by reading. They look like style choices and are not:

- **A parameter cannot share a name with a type declared on the same page.** Hence `types.matrix`,
  and hence `receives screen as Surface` rather than `surface as Surface` — the latter resolves in
  the checker and then fails in code generation, which is a compiler defect and not a rule.
- **A `when` whose branch contains another `when` plus an `otherwise` does not parse.** Flatten to
  two conditions. `begin block` is for `consider` arms only.
- **`not` over a member access needs the access parenthesised**, and even then may answer `any`;
  `x.flag equals false` is reliable.
- **A call used as an operand needs parentheses.** `nil.std.text::length with s being x is greater
  than 0` parses the comparison into the argument.
- **An array element of a record type needs its binding annotated** — `value line as Row is
  (frame.lines) at index` — and the field access needs the parentheses.
- Reserved words that bite here: `value`, `at`, `in`, `to`, `of`, `the`, `my`, `row`, `again`,
  `more`, `times`. Hyphenate to escape.

## Honesty about status

`docs/platform-support.md` says POSIX only, says what the width table does not cover, and says that
grapheme clusters are measured as the sum of their scalars. Keep it that blunt. "Supported in code"
is not "present in the running system", and a width table that is right for Latin and wrong for a
composed emoji should say so rather than be described as Unicode-aware.
