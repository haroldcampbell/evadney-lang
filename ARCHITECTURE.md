# Architecture

This document describes the high-level architecture of Evadney. Read it when
you want to change something and don't yet know where. For setup see
`README.md`, and for how to submit a change see `CONTRIBUTING.md`.

Files, types and functions are named here without links. Find them with a
symbol search.

## Bird's-eye view

Evadney is a statically checked language with its own compiler, tools and
runtime. All of them are written in Evadney.

```text
app.ev ──compiler──▶ app.evb ──runner──▶ output
        (Evadney)   (bytecode)  (native)
```

The compiler turns `.ev` source into one `.evb` artifact: portable bytecode in
the Evadney Binary Format (ABF). The runner is the native `ev` executable. It
loads an artifact, runs it on a register VM and carries out its calls to the
operating system.

The compiler and the tools are themselves `.evb` artifacts. An installation is
the runner, `compiler.evb`, `toolchain.evb` and the standard library's source.
Most of what `ev` does is run one of those two artifacts. `toolchain.evb` includes
its own copy of the compiler, so a compiler change means rebuilding both.

Because Evadney builds itself, a release starts from a **seed**: an earlier
release checked in under `release/darwin-arm64`. The seed builds the current
source, the result builds it again, and the two must match byte for byte.

## Following a command

`ev build app.ev`:

1. `runCommandLine` in the runner loads `toolchain.evb` and passes it the
   arguments. The runner itself handles only `ev run ARTIFACT`, `ev --version`
   and self-tests.
2. `command` in `bootstrap/toolchain.ev` picks the module for the command. For
   `build` that is `tooling.package`, which reads `ev.json` and resolves
   dependencies.
3. `compileConfigured` in `bootstrap/compiler/module.ev` runs the compiler's
   passes in order. Start here to see the whole compiler on one page:
   - `frontend.Prepare` reads, lexes and parses the file and all it imports.
   - `frontend.CheckSemantics` resolves names and checks types.
   - `contracts.Verify` and `frontend.CheckScopes` check work bounds, exceptions
     and the capabilities each function may use.
   - `bytecode.Emit` lowers the checked program to bytecode.
   - `backend.Publish` frames and writes the artifact.

`ev run app.evb`: the runner's `loadProgram` verifies the artifact, and
`vmExecuteLoop` runs it.

## Code map

### `bootstrap/compiler`

- **`frontend`** is the lexer, parser and checker, and the largest module.
  `FrontProgram` holds everything known about a program. `BodyNode` is a node of
  the syntax tree. The checker writes what it learns into the tree, mostly as an
  `ExpressionInfo` in `BodyNode.Checked`. `module.ev` holds the core. Rules with
  a clear subject have their own files, such as `pointers.ev`, `index-types.ev`
  and `data-types.ev`. `checkAssignment` decides whether a value fits where it is
  stored.
- **`bytecode`** is the emitter. The comment at the top of its `module.ev`
  defines the artifact format and every instruction. `ev inspect FILE.evb` prints
  an artifact as text.
- **`contracts`** checks declared work bounds and exceptions.
- **`cache`** decides when an earlier result can be reused.
- **`intrinsics`** lists the host functions the compiler knows.
- **`driver`** reads source files. **`backend`** writes artifacts.
  **`diagnostics`** formats errors.

### `bootstrap/tooling`

One module for each command or shared part. `format` is `ev fmt`, `testing` is
`ev test`, `semantic` is `ev inspect` and `ev semantic`, `package` and
`dependencies` handle `ev.json`, and `qualification` with `qualificationrecipe`
builds and proves releases from `toolchain/qualification.yml`.

### `bootstrap/stdlib`

The standard library, imported as `std.NAME`. It ships as source and is compiled
into each program that uses it. Modules that need the operating system call host
functions, written `raw.Name`.

### The runner: `bootstrap/native.runner.ev`

One file with the artifact loader, VM, garbage collector and host functions.
Functions that start with `vm` belong to the VM and collector. Those that start
with `host` carry out `raw.` calls.

### The native backend: `bootstrap/native.backend.ev`

Turns the runner's own bytecode into a native executable. `native/arm64` encodes
instructions and `native/macho` writes the file format. It compiles the
**native subset** of Evadney, not ordinary programs.

### `bootstrap/native/sys`

The only code that calls the operating system. `docs/porting.md` describes this
interface and what a new platform needs.

### Everything else

- `test/toolchain` holds the tests, which run the installed `ev` as a user would.
  `testdata` holds their input programs.
- `toolchain` holds release metadata: the source list, the host function list and
  the qualification recipe.
- `scripts` holds the few shell scripts needed before an `ev` exists.
- `editors/vscode` is the VS Code extension. It calls `ev` for formatting and
  diagnostics, and has its own grammar for highlighting.
- `lang-examples` holds small programs that show one feature each.

## Boundaries

- **Compiler to runner: the artifact.** They share no code, only the format and
  the list of host functions. A change to the instructions means changing both
  `bytecode` and the runner, and raising the format's generation
  (`bytecode.Generation`).
- **Program to system: host functions.** Each `raw.` function is a fixed name
  with a fixed signature, listed in `toolchain/host-abi.json`. Adding one touches
  that file, `toolchain/runner-dispatch.txt`, `intrinsics`, the emitter's result
  table (`HostResults`) and the runner.
- **Runner to platform: `native.sys`.** Artifacts are the same on every platform.
  Only the runner is native.

## Invariants

- **The compiler imports nothing outside `compiler`.** It doesn't use the tools or
  the standard library. The tools use both.
- **The standard library never imports the compiler or the tools.**
- **The checker decides what is valid; the emitter doesn't.** A mistake in a
  program should be an `EV` diagnostic from `ev check`. An `abf3: unsupported`
  message from `ev build` means the checker let something through, and is a bug.
- **The VM trusts the types.** Values carry no type at run time, so a wrong type
  that passes the checker can crash the process. The exception is `any`: a value
  stored in one is boxed with its type's name, which is checked when it is read.
- **A generic function has one compiled body**, shared by every type it is used
  with. The body doesn't know its type parameters. What it needs to know, such as
  how to copy a `T`, arrives as hidden arguments (`hiddenParameters`).
- **The runner holds no language rules, command logic or library policy.** Those
  live in the artifacts it runs.
- **Every value has a type the compiler knows.** The checker rejects one it can't
  work out (`requireKnown`), in the toolchain's own sources as in any program.
  `intrinsics.ResultTypes` gives each `raw.` and `native.` function its result
  types, and every new one needs an entry.
- **The toolchain's own sources use no `any`.** A release test checks this.
- **The runner is written in the native subset.** `native.` functions reach memory
  directly. An address is an `i64`, and a parameter that also takes a text literal
  uses the constraint `sys.Address`. Its host functions may allocate freely,
  because the collector runs only at VM safepoints.
- **No other language or toolchain is needed** to build a release: no C, Go,
  Python, assembler or linker, and no network.
- **`bootstrap/` can use only what the seed understands.** New syntax can't be used
  there until a release that supports it becomes the seed.
- **Every release source is listed** in `toolchain/active-sources.txt`. A new file
  under `bootstrap/` needs a line there.

## Cross-cutting concerns

**Errors.** The frontend keeps the first failure (`reject`) and stops, so one
mistake gives one message. Diagnostics have an `EV` code and a position.
`EV_DIAGNOSTIC_FORMAT` selects JSON for editors.

**Capabilities.** Code that reaches the network, files, processes or C libraries
needs a named scope. The checker follows scopes through calls, and the runner
checks the grant again when the call happens.

**Testing.** Most tests build and run small programs with the installed `ev` and
compare the output. A test must run against the toolchain built from its own
source, so build a candidate first; `CONTRIBUTING.md` shows how.

**Determinism.** The same source gives the same bytes. The release proof depends
on it, so nothing that varies between runs may reach an artifact.

**Names like M55 or M81** in comments and tests are milestones. `release.md`
says what each one changed.
