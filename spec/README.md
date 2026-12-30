# Executable language rules

Start with [Types and assignment](03-types-and-assignment.md). Each rule has
a stable ID, a short explanation, a program expected to fail, and a correction.
Use the working program to understand the intended change. Confirm it also
preserves the intent of your own program. A proposed rule can disagree with
the compiler while a chapter is under review.

## Chapters

Fourteen of 15 chapters are written. Chapter numbers are fixed.

| # | Chapter | Covers | Status |
| ---: | --- | --- | --- |
| 1 | [Source text](01-source-text.md) | Tokens, comments, names, statement separators | Written; three rules fail until compiler bugs are fixed |
| 2 | [Modules](02-modules.md) | Imports, visibility, packages | Written; three rules fail until compiler bugs are fixed |
| 3 | [Types and assignment](03-types-and-assignment.md) | Built-in types, literals, which value fits where, `nil` | Written; one rule fails until a compiler bug is fixed |
| 4 | [Names and bindings](04-names-and-bindings.md) | `let`, `var`, scope, shadowing, unused names | Written; four rules fail until compiler bugs are fixed |
| 5 | [Expressions](05-expressions.md) | Operators, evaluation order, overflow, interpolation | Written; three rules fail until compiler bugs are fixed |
| 6 | [Statements](06-statements.md) | `if`, `switch`, loops, unreachable code | Written; five rules fail until compiler bugs are fixed |
| 7 | [Functions](07-functions.md) | Calls, results, `mut` parameters, variadics, closures | Written; one rule fails until a compiler bug is fixed |
| 8 | [Records and enums](08-records-and-enums.md) | Copying, equality, enums with data, `match` | Written; five rules fail until compiler bugs are fixed |
| 9 | [Collections and pointers](09-collections-and-pointers.md) | Arrays, slices, maps, indexing, `append`, `?*T` | Written; fourteen rules fail until compiler bugs are fixed |
| 10 | [Generics](10-generics.md) | Aliases, type parameters, constraints, generic records | Written; twelve rules fail until compiler bugs are fixed |
| 11 | [Errors and cleanup](11-errors-and-cleanup.md) | `Result`, `?`, exceptions, `defer` | Written; two rules fail until compiler bugs are fixed |
| 12 | [Capabilities and limits](12-capabilities-and-limits.md) | Scopes, work bounds, deadlines, tracing | Written; one rule fails until a compiler bug is fixed |
| 13 | [Macros](13-macros.md) | Quotation and expansion | Written |
| 14 | [Running a program](14-running-a-program.md) | Startup, exit status, runtime errors, memory | Written; four rules fail until compiler bugs are fixed |
| 15 | Interfaces with methods | Methods and receivers, named interfaces, interface values, method constraints, reading a value back | Design in progress |

The spec doesn't cover the standard library (including tasks, channels and actors), the
`ev` commands or the artifact format.

## Look up a diagnostic

From this checkout with the pilot toolchain, use one of these commands.

```sh
ev verify spec --index --rule types.widen
ev verify spec --index --code EV102
EV_DIAGNOSTIC_FORMAT=json-v1 ev check main.ev
```

The index reads Markdown without running code. The code lookup returns all
candidate rules. Compare the compiler's primary span, kind, types and context
to the rejecting cases. A common code or the generic kind `source.error`
leaves the choice open. Check your edit and run the relevant tests. Never
assume a conversion is safe just because the new program compiles.

## Verify trusted examples

Put the matching installation's bin directory first on PATH. Execution
requires permission to start compiler, test and runtime processes.

```sh
EV_CAPABILITIES=process.exec ev verify spec --chapter 3
EV_CAPABILITIES=process.exec ev verify spec --json
```

Use `--root DIR` to select a checkout. Supply repeated `--results FILE` for
complete `ev test` output from the same candidate when available, plain or
`--json`. A plain log counts only if every test in it passed.
Without them, the verifier runs linked tests locally. Return codes are 0
for success, 1 for failed or missing evidence and 2 for invalid input or
runner errors. An undecided question remains visible without counting as
a pass. Even on failure, inspect the report for the other rules.

`ev qualify change` and `ev qualify release` run every chapter after the
regression suite and read linked tests from its log. A rule that fails stops
them. `qualify change` tests the toolchain given as `--runner`, so check a
compiler change with a scratch installation that contains it. Chapters are
release inputs: editing one after preflight means running preflight again.

## JSON for tools

Schema 1 has `toolchain` (artifact fingerprint), `exitStatus`, counts
`passed`, `failed`, `pending`, `testFailures` and an ordered `rules` array.
On invalid input, check stderr and exit status before parsing stdout.

- A rule has `id`, `path`, heading `line`, `statement`, `why`, `fix`,
  `undecided`, `nothingToReject`, `status` and `cases`. Use the ID across edits.
- Each case has `mode`, fence or directive `line`, `source`, `expected`,
  `code`, `sourceLine`, `status`, `actual` and `diagnostic`. A rejection's
  `code` is the expected error. The observed JSON diagnostic includes the
  compiler's kind, code, hints and primary half-open byte range in that
  example. It is null when unavailable. Lines start at 1. Add `sourceLine`
  to the fence line to find the highlighted line in the chapter.
- `stop` has the expected runtime error in `expected` and no `code`.
- `run` carries corrected source and exact expected stdout including LF.
  For `test-accept` and `test-reject`, `expected` is the exact suite test ID.
  An index-only case is `unchecked`. Use a verification report to establish
  that a correction passed.

## Add a rule

Use a numbered file such as `03-types-and-assignment.md` and a level-three
heading such as `### types.widen`. Write a precise sentence. Keep directives
on their own lines at column one. Follow the chapter's paired examples.

1. Write a complete program in a triple-backtick fence headed
   `ev reject EV102 line=5`. Count from the first source line, including blank
   lines. Vary only the relevant expression. Use the actual diagnostic code.
2. Write `Why:` and `Fix:` with the cause, preconditions and any risk of the
   fix. Follow with a complete program in an `ev run 7` fence. The verifier
   checks, builds and runs it in fresh storage, with five seconds per command.
3. When the program builds and then stops with a runtime error, use a fence
   headed `ev stop index out of range`: the first line of the error, without
   `runtime:`. The program must exit with status 2. It needs `Why:`, `Fix:`
   and a correction, as a rejected program does.
4. For a multi-file test, add `Tests: accept NAME` or `Tests: reject NAME`.
   Each linked ID belongs to one rule. State `Nothing to reject:` and a
   reason only when no negative assertion applies.
5. For an open decision use only `Undecided:` with a question and an
   observation. Preserve failing assertions for agreed behavior.
