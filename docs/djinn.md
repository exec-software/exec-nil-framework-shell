# Package NIL Shell with Djinn

The package contains the Matrix terminal library, examples and rendering
fixtures.

Use Git, Python 3.9 or later and an x86-64 Linux host. From the project root,
fetch the [pinned Execute kit](https://github.com/exec-software/exec/tree/9b098a2906b07c1103a6d83a22af14e8c53c7604)
once into the user cache. For offline use, set `DJINN_KIT` to the absolute path
of a clean checkout at that revision and skip setup.

```sh
sh scripts/djinn.sh setup
sh scripts/djinn.sh inspect
sh scripts/djinn.sh check
sh scripts/djinn.sh package
```

The launcher verifies the kit before each action. Inspection and validation
scan the checkout. Packaging compares selected files with the Git index,
so stage intentional changes to those files first. Review the selection in
[`djinn.nilf-shell.nildata`](../djinn.nilf-shell.nildata). No application code runs during these steps.

Find the local archive at
`.execute/djinn-void/packages/nilf-shell-v0.0.1.tar.gz`.
Its top directory is `nilf-shell-v0.0.1/`. The command does not publish a release.

## Run project checks

Set `NIL_SDK` to a flat SDK containing `nilcompiler` and `nilstd/`.
The test harness still accepts explicit `--compiler` and `--nilstd` paths.

- `sh scripts/djinn.sh test` runs `python3 -B tests/run_tests.py`.

## Before distribution

Exercise the character-width and frame fixtures with a compatible NIL SDK on a
supported terminal.

See the [packaging decision](design/SHELL-0003-djinn-source-package.md).
