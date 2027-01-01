# Evadney release history

This history records changes between qualified releases. Run `ev --version`
to identify the installed release ID, target, and build fingerprint.
Evadney was called Axiom until M76; entries before M76 use the names of
their time.
See [Install and use](README.md#install-and-use) for the current setup.

## M96 S01 to S03 and bug 103 · The decided language rules, first part

- **Breaking:** `ev check` and `ev build` refuse more code. Each error says what to write instead:
  - arithmetic on a `char` (`'a' + 1`, `c++`, `-c`), unless the other operand is a `byte`, so `line[i] - '0'` still
    builds: `cannot calculate with a char; convert it to i32 first`. Write `char(i32(c) + 1)`. `char(300)` with a constant
    is refused too;
  - two statements on one line without `;`, also after a block: `if a { return 4 } return 1`;
  - a line break inside `"..."`: write `\n`, or use backquotes;
  - a constant divisor of 0, also a calculated one such as `1 - 1`;
  - a scope name in `@permitted_scopes` or `@rejected_scopes` that is no scope, with a suggestion for a misspelling (EV106).
    A scope that the program declares in an enum that extends `authority.Scope` is known;
  - a field that starts with a small letter, read, set or named in a literal by another module, and a literal without
    field names for such a record;
  - a public alias of a private type;
  - an entry of a local map that no path gives a map, read or written: `ages has no map yet; create it with make or a
    literal`;
  - `let count` with nothing after it on the line now says `count needs a type or a value`.
- **Breaking:** reading an entry of a map that has none, where the checker can't tell, stops the program with
  `runtime: value is not indexable`, as writing already did. `cli.Exit` outside 0 to 255 stops with
  `runtime: exit status out of range`.
- **Fixed:** in `a, m[i] = ...` every index and key is worked out before any target changes. `new(T)` works in generic
  code, a generic slot of a fixed array starts at zero, and `"v" + a` keeps the digits of a `u64`.
- **Fixed:** `new` and `make` take an alias. Generic code can join a `T` to text when every allowed type is text or an
  integer. Texts joined with `+` and new types made from a constant count as constant map keys.
- **New:** `ev test` prints `SKIP sum_test.ev: no use std.test` for a test file that has tests but doesn't import `std.test`.
- **Fixed:** the test drivers, `qualify preflight` and the language-spec jobs give each test its own `HOME` and `TMPDIR`
  and pass `TMPDIR` on, so they run inside an agent's sandbox (bug 103).
- Not yet in this release: keywords as names, unused names and imports, unreachable code, dropped values, the memory
  limit in `ev.json` and the removal of `ev verify syntax`. Their rules stay `Undecided:` in the chapters until M96 builds
  them.

## Bug 029 · Help for qualify change

- **Fixed:** `ev qualify change --help` prints its options and exit statuses and exits 0, as `ev qualify --help` says.
  An extra word after `change` is still an unknown help route.
- No language change.

## Bugs 095 and 060 · Two test and tooling fixes

- **Fixed:** `ev verify milestones --code-root DIR` accepts a milestone link into the code root, as its help says. A link
  that only reaches it through a symlink, or a missing file elsewhere, is still refused (bug 060).
- **Fixed:** the M94 memory test no longer fails when other programs allocate gigabytes while it runs (bug 095).
- No language change. `ev verify syntax` stays deprecated; M96 removes it.

## M95 and M93 · The language spec, and the compiler follows it

- **New:** the language spec in `spec/` has 14 chapters. Every rule has programs that are accepted
  and refused, and `ev verify spec` runs them. Qualification fails while a rule fails.
- **New:** a program has one memory budget, half of the computer's memory up to 32 GiB. Set
  `EV_MEMORY_LIMIT` (bytes, or `KiB`, `MiB`, `GiB`) to change it. Going over it stops the
  program with exit status 2 and `runtime: out of memory`.
- **Breaking:** `ev check` and `ev build` refuse more mistakes that used to build or fail when
  run: a constant index past the end of a fixed array, a write through a read-only array or a
  call result, repeated record fields and constant map keys, `append` to a fixed array, wrong
  arguments to built-in functions, generic code that uses an operation not every allowed type
  has, unknown text escapes, type parameters on `main`, and `break` outside a loop.
- **Breaking:** a lowercase record type of another module can't be used there.
- **Changed:** a module's own name wins over an imported one, and a program checked from its own
  folder sees the same modules as one checked from above.
- **Changed:** generic code can compare values with `<` when every allowed type can. Joining
  text with `+` in generic code is still refused (bug 061).
- **Fixed:** `append` to a `nil` slice works, a thrown record keeps its value, an alias of a
  record can make one with `R{...}` (`new` and `make` through an alias still can't, bug 025), and a very deep call stops with `runtime: call depth exceeded`.
- **Deprecated:** `ev verify syntax`. Use `ev verify spec`. It will be removed in the next release.

## M89 · A name means one thing

- **Breaking:** an imported function or macro needs its package name: write `geo.Twice(4)`, not
  `Twice(4)`.
- **Breaking:** a new type, type parameter or function can't reuse a built-in name, and a type
  parameter can't reuse the name of a type in its package. A generic type can't be named
  `Result`.
- **Breaking:** `I32`, `int32`, `Bool`, `Byte`, `Text`, `string` and `Char` are no longer types.
  They are free names. API files and their digests are unchanged.
- **Changed:** a `u64` constant expression that overflows is a build error.
- **Changed:** the errors for a duplicate declaration, an import cycle and a folder whose case
  differs name the other file, the whole cycle and the spelling on disk.
- **Fixed:** a function named `string` can be called (bug 021).

### Compatibility notes

- A new type, type parameter or function can't reuse a taken name. A generic `type Result<T> enum`
  and a type's own `fn copy` are refused.
- An imported function or macro needs its package name.
- `I32`, `int32`, `Bool`, `Byte`, `Text`, `string` and `Char` aren't types. A package may use the
  names for its own declarations. API files are unchanged.
- A `u64` constant expression that overflows is refused at build time.
- The messages for a duplicate declaration, an import cycle and a folder whose case differs say more.
- `testdata/conformance`, `m2`, `m3`, `m4` and the copies no test ran are deleted. `188bb90` has them.
- `TestM84Case8406Declarations` now writes `alias type X = text`; `Text` is in `removed_forms_test.ev`.

## M94 · Stop a server and read available memory

- **New:** Set `http.Config.Stop` to a function that returns true to drain the
  server and return `http.Status.OK`. It runs on the server loop under the
  handler deadline and recovery budget.
- **New:** `process.ParentID()` reads the current parent process number.
  `process.AvailableMemory()` returns available bytes and whether macOS
  supplied the count. Both work without a capability.
- **Fixed:** A server could answer 500 and stop when a handler called the host
  and then used a lot of memory (bug 078).

## M91 · Safer HTTP requests, and bug 035

- **New:** `http.SameSiteOnly` wraps a handler and refuses requests that another
  website made, or that used a host name you didn't list.
- **New:** `ClientRequest.SecretHeaders` sends a secret in a header such as
  `X-API-Key` without showing it in the process list.
- **New:** `hash.HMAC256` signs bytes with a shared secret, `hash.Equal` compares
  signatures safely, and `hash.ParseHex` reads one from text.
- **Fixed:** `ev qualify` accepts up to 999 test files. It refused the 100th.
  Job names have three digits, such as `regression-suite-007`.

## M90 · Defaults, early return and server recovery

- **Breaking:** an enum that isn't set has no variant. It used to equal the
  first one. If a program compares an unset enum with its first variant, set
  the variant explicitly: write `json.Value{ Kind: json.Kind.Invalid}`, not
  `json.Value{}`. A `match` on an enum or `Result` that may be unset is `EV102`
  without a `nil` or `default` arm, and a `switch` without a `default`. You can
  also check `isNil` first.
- **New:** `isNil(x)` tells a value that was never set from an explicit zero.
  A generic function can declare `var value T` and get the default of its type.
- **New:** a function without a result can `return` early, as in
  `if skip { return }`.
- **New:** `cli.Out` also writes an `i32`.
- **Changed:** `http.Serve` stops a handler that runs 500 ms past
  `HandlerTimeoutMS`, even inside a loop, a C call, a SQLite call, a file
  operation or `time.SleepMS`. The client gets a 504, or the stream closes, and
  the server takes the next request. Shutdown is bounded in the same way.
- **Changed:** in a program that uses `http.Serve`, each C library and SQLite
  database runs in a process of its own. If a handler is stopped inside one,
  its handles become stale and must be opened again.
- **Changed:** `ev check` refuses every program that `ev build` refuses.
- **Changed:** writes to arrays and through pointers are slower, because each
  records whether its value is set. In a loop of only such writes, arrays took
  83 ms where they took 21 ms, and pointers 63 ms where they took 19 ms.
- **Fixed:** `let n i32 = nil` suggests `0`.
- **Fixed:** `ev verify milestones` accepts tests in a separate code repository
  (`--code-root`), and `ev verify modules` checks every file of a module that is
  split over several.

## M92 · Time, environment and file locks

- **New:** `std.time` has `NowMS` for the current time, `MonotonicMS` for
  measuring how long something takes, and `SleepMS` to wait.
- **New:** `cli.Env` reads an environment variable and tells an empty one from
  one that isn't set.
- **New:** `fs.TryLock` and `fs.Unlock` hold a lock on a file, so that only one
  copy of a program runs. macOS releases the lock when the program ends.
- **New:** `fs.ReadRange` reads part of a file, such as the end of a large log.
- **New:** `fs.ListDirectory` lists one folder without following links.
  `fs.ListTree` refuses a folder that contains a link.

## Bug 028 · Server timeouts

- **Fixed:** `http.Wait` returns `false` when the handler reaches
  `HandlerTimeoutMS`. Each call to `Response.Next` gets a fresh limit.
  The server sends the answer the handler returns, even when it is late.
- **Fixed:** on SIGINT or SIGTERM, the server closes the listener and drains
  complete requests and writes for up to `ShutdownTimeoutMS`. A waiting
  handler observes the earlier deadline. A handler that never calls
  `http.Wait` can delay other clients and shutdown until it returns.
  `process.Run` and `http.Fetch` have their own time limits.

## Bugs 031 and 032 · Array lengths and character literals

- **Fixed:** a `[2]T` is refused where a `[3]T` is needed, with `EV102`. Lengths
  with the same number of digits counted as equal, so the program built and
  could stop when it read a missing element.
- **Fixed:** `ev check` refuses a conversion to a fixed array type, such as
  `[3]i32(x)`. Only `ev build` refused it, with exit 2.
- **Fixed:** `ev check` refuses a character literal that isn't one ASCII
  character or one supported escape, with `EV101`. Only `ev build` refused `'ab'`.
- **Breaking:** `'\0'` and `'\q'` built as the characters `0` and `q`, and are
  now errors. Write `'\x00'` for a zero byte.

## M87 · Long-running jobs and signed-in requests

- **New:** `process.Launch` starts a job that keeps running after the program
  that started it exits. Any later program can use `process.CheckJob` to read
  its state and `process.StopJob` to stop it. Every job has a time limit of up
  to 24 hours, and its output goes to files with a size limit.
- **New:** `http.ClientRequest.Authorization` signs a request in. The value is
  sent only over HTTPS or to this Mac, never appears in the process list and is
  never written to disk. Redirects are not followed.
- **New:** `http.ClientResult.Headers` holds the response headers, and
  `http.ResultHeader` reads one by name. `http.Fetch` also accepts general
  request headers, `HEAD` and `OPTIONS`.
- **Changed:** `process.RunControlled` passes child input through a pipe. It
  used a temporary file.
- **Pilot:** `ev verify spec` checks the executable language chapter in
  `spec/`. The chapter isn't adopted yet and no release check depends on it.
- **Fixed:** test failures that compare with `nil` produce valid JSON.

## Bug 022 · Records from read-only slices

- **Fixed:** a record, data enum or fixed-size array from a plain `[]T`
  parameter can be passed to a function, returned, stored or appended when it
  holds no slice, map, function, `interface` or `*mut` pointer. It was refused
  with `cannot pass an alias`, although it is always copied. Values that share
  storage are still refused, and so are writes to the slice's own elements.

## M86 · Serve web applications

- **New:** `http.Serve` accepts bounded HTTP/1.0 and HTTP/1.1 methods, paths,
  queries, headers and byte bodies. It polls up to 1,024 non-blocking connections
  together, with read and write deadlines, while handlers run one at a time.
- **New:** `http.Routes` matches methods, literal paths and decoded `{name}`
  segments. `http.PathValue` reads a match. The router supplies 400, 404 and 405
  responses, including a stable `Allow` header and `HEAD` for `GET`.
- **New:** `http.CookieValue`, `http.SetCookie` and `http.ExpireCookie` read and
  write validated cookies. `http.Response.Next` streams bounded parts without
  blocking other clients.
- **New:** set `Config.TLS` to a PEM certificate chain and key to serve TLS 1.2
  or 1.3. TLS uses the macOS system LibreSSL library and network authority.
- **Breaking:** `Serve` no longer applies JSON rules to every handler. Wrap an
  existing JSON handler with `http.JSONOnly(handle)` to keep JSON-only `POST`,
  request validation, response validation, and `application/json`.
- **Breaking:** rebuild every program that uses `http.Serve`. An older artifact
  stops with a message asking you to rebuild it with this `ev`, instead of being
  run with the changed host-call arguments.
- **Breaking:** a malformed `Config.Address` returns `http.Status.InvalidConfig`.
  It returned `ServeFailed`.
- **Fixed:** an idle, slow, flooding, or non-reading client no longer blocks all
  other clients or prevents a prompt `SIGTERM` shutdown.
- **Fixed:** HTTP header names, including `content-length`, match without regard
  to letter case. Request bodies no longer depend on packet timing.
- **Fixed:** an early 400, 413, 431 or 501 response is drained for a bounded time,
  so an upload in progress receives the answer before the connection closes.
- **Fixed:** a safe handler returned by a function or passed through a parameter
  builds. Large and recursive safe handlers are no longer refused by the
  exception-boundary check. Throwing handlers and stream callbacks remain build
  errors.
- **Fixed:** the VM frees its exception-handler table after a host callback.
  Every host callback leaked about 512 KB, so a server could grow by a gigabyte
  after about 2,000 requests. This also affected process and tracing callbacks.

## M85 · `==` compares values

- **Fixed:** `==` and `!=` compare two records field by field, and two fixed arrays
  element by element. They compared where the values were stored, so a record was not
  equal to its own copy. A record that was never set equals one with zero fields.
- **Fixed:** in a generic function, `==` on `T: text | i64` compares texts by value.
- **Breaking:** a comparison without a useful answer is EV102. That is a slice, map,
  function or interface value; a record or array with such a part, or with a `Result`
  or an enum with data (the message names the field); two different types, such as
  `"a" == 1`; and a type parameter without a constraint whose types all compare.
  Comparing with `nil` is unchanged.
- **Fixed:** `ev check` refuses `<` on types without an order, and a fixed array as a
  map key. Only `ev build` did.

## M84 · New types, and `alias type`

- **New:** `type UserId i64` declares a new type. Its base is an integer type,
  `text`, `bool` or `char`. Nothing becomes a `UserId`, or stops being one, unless
  the source says so: `UserId(7)`, `i64(user)`. Not even a literal converts silently.
  Two values of one new type compare, order and print as their base does, and can be
  map keys. Arithmetic needs a conversion. The compiled code is the base's.
- **Breaking:** another name for a type is `alias type Name = Type`. The old
  `type Name = Type` is EV102, and the message is the line to write.
- **Breaking:** an alias can't name an integer type, `text`, `bool` or `char`,
  because it would look checked and accept any value of that type:
  `an alias can't name i64; write type Address i64 to make a new type`.
- **New:** API views export new types. Changing the base is an incompatible change.
  `ev inspect --show symbols` lists new types and aliases.
- **Fixed:** `char(97)`, `char('a')` and `char(someByte)` passed `ev check` and then
  failed in `ev build`. They build now.
- **Fixed:** `ev check` refuses `len` of a value that has no length.

## M82 · The type `any` is removed

- **Breaking:** `any` is no longer a type. Writing it as one is EV102: `any was
  removed; use an enum with data, a type parameter or interface`. A variable,
  function or field may now be called `any`.

  | You had | Write |
  | --- | --- |
  | A value that is one of a few types | An enum with data |
  | A function that works for every type | A type parameter |
  | `fn log(parts ...any)` | `fn log(parts ...text)`, called with `$"..."` |
  | An opaque text, record, collection, pointer or function | `interface` |

- **Breaking:** artifacts are generation 9. Rebuild `.evb` files.
- **Breaking:** `nil` is EV102 for `text`, numbers, `bool`, `char`, enums, fixed
  arrays and `interface`: `i32 cannot be nil`. So is `nil` where nothing gives it
  a type, as in `if nil`, `len(nil)` and `[]i32(nil)`.
- **Fixed:** a `[]Box` is no longer accepted as a `[]interface`, nor the same for
  arrays, maps, pointers and function results. Reading an element used to crash
  the process (exit 139). Copy the elements one by one.
- **Fixed:** a value becomes an `interface` with its type by every route,
  including `Ok(...)` and generic calls. Some used to crash when read. A generic
  body can't convert its `T`; convert it in the caller.
- **Fixed:** `ev check` refuses `interface` as a map key, as `ev build` did.
- **Faster:** the collector runs when the heap has grown by three quarters, not at
  a fixed size. The toolchain compiles itself in 3.7 s instead of 6.9 s, and uses
  up to 420 MB instead of 281 MB.

## M82 S01 · Every value has a known type

- **Changed:** a value whose type the compiler can't work out is EV102. `nil + 1`
  and `nil[0]` are `the type of this value is not known; give it a declared type`.
  `let x = nil` is `nil has no type of its own; declare the type of x`, and
  `id(nil)` is `cannot infer type argument T from nil; write it`.
- **Changed:** storing a call that returns nothing, as in `let x = f()`, is EV102:
  `this call has no result to store in x`.
- **Changed:** `raw.` host functions have declared result types, so using one as
  another type, or ignoring one of several results, is a build error.
- **Fixed:** a generic function whose constraint allows only types that are never
  copied, such as `text | i64`, no longer takes a hidden argument. The native
  backend can now compile one.
- The toolchain's own sources no longer use `any`.

## M81 · Check `any` in generic code

- **Changed:** a generic function can't convert between an `any` and a type that
  mentions its type parameter, such as `T`, `*T` or `[]T`. It is EV102: `an any
  value cannot become T in a generic function, which does not know T; convert it
  in the caller`. `T` used to receive a meaningless value, and `*T` could crash
  the process. Code that read an `any` as `[]T` or `*T` correctly must also
  move the conversion: `let xs []i32 = v`, then `first(xs)`.
- **Fixed:** a call converts an `any` argument to the type `T` stands for.
  `id<i64>(v)` checks `v` and passes the number. When `T` is `any`, the result is
  an `any` that prints and converts. Both used to give a meaningless value.
- **Fixed:** a closure in a generic function can declare a value of type `T`. It
  was reported as `unknown type T`.

## Bug 001 · An `any` remembers its full type

- **Fixed:** reading a pointer, slice, map, fixed array, function or record from
  an `any` as another type of the same kind stops the program with a message,
  such as `any value of type *A is not *B`. It used to crash the process (exit
  139) or continue with a value of the wrong type. Records with the same name in
  two modules were confused in the same way.
- **Changed:** runtime messages about an `any` name the full type: `*A`,
  `[]i32` or `shapes.P`, not `pointer`, `slice` or `P`. `typeName` is unchanged.
- A slice of `*A` read from an `any` no longer becomes a slice of `*mut A`.

## M74 · Pointers that write, and pointers that may be missing

- **New: `*mut T` is a pointer you can write through.** `&mut x` makes one from
  a `var`, and `*p = value`, `*p += 1` and `p.Field = value` change what it
  refers to. `*T` stays read-only. A `*mut T` fits where a `*T` is expected.
  A `*mut T` in a record is writable through a `var`, a `mut` parameter or a
  `*mut` pointer to the record, and read-only through a plain parameter.
- **New: `p.Field` reads and writes through a pointer** without `(*p)`.
- **New: `&Node{...}` and `&mut Node{...}`** create a value and point to it.
- **New: `?*T` is a pointer that may be `nil`.** Check it before you use it:
  `if p != nil`, an early `return`, `for p != nil`, `&&` and `||` all count.
  `p ?? other` uses `other` when `p` is `nil`.
- **New: `std.ffi` out-parameters.** Write `*i32` in the signature and pass
  `ffi.Value.I32Out(&mut count)` for a C `int *`. There is one for each type.
- **Changed: a plain `*T` is never `nil`.** Declare a pointer that may be
  missing as `?*T`. The error names it: `*Node cannot be nil; use ?*Node for a
  pointer that may be missing`. A record that holds a `*T` has no zero value,
  so `var`, `make` and `new` refuse it, and a literal must set the field. For
  a map of `*T`, use `let value, found = m[key]`; `value` is a `?*T`.
- **Changed: `new(T)` returns `*mut T`.**
- **Changed: a line that starts with `*p` or `(*p)` is a new statement.** It
  used to continue the line above as a product or a call. Write `* p` for a
  product that starts a line, as `ev fmt` does.
- `&xs[i]` and `&record.Field` are refused with an explanation. They used to
  fail the build with an internal message.
- `ev fmt` writes `*T`, `?*T`, `&mut x` and `*p` without a space inside.
- The VS Code extension is 0.11.0. It colors `?*` and `??`.

## M71 · Four fixes found on the way

- **Fixed:** `_` can appear more than once in a scope: `let a, _ = f()` and
  then `let b, _ = g()`. It was reported as a duplicate declaration. `_ = f()`
  works too, and reading `_` is an error.
- **Fixed:** a type name that nothing declares is an error wherever it is
  written: `EV102: unknown type itn`. A misspelled type in an alias, a
  parameter, a record field or a map used to be accepted. If a program of
  yours stops building with this message, correct the name.
- **Fixed:** reading a field through a pointer without `*` says how to write it:
  `q is a pointer; read the field with (*q).A`.
- **Fixed:** `a &^ b`, which was never an operator, is refused by `ev check` with
  the replacement `a & ~b`. It used to pass the check and fail the build.
- The VS Code extension is 0.10.0. It colors the new integer types and `~`.

## M71 · Every integer width

- **New types: `i8`, `i16`, `u8`, `u16`, `u32` and `u64`.** `u8` is another
  name for `byte`. Each stops with `runtime: <type> overflow` when a result
  leaves its range. Slices and arrays of 8-, 16- and 32-bit types are packed.
- **A value widens by itself** to a type that holds all its values: `u8` to
  `i16`, `u32` to `i64`. Every other conversion is written, `i8(x)`, and stops
  if the value does not fit. `i8 + u8` and `u64 + i64` need a conversion.
- **`~x`** gives the complement in `x`'s type.
- **Changed: `<<` on a `byte` drops the bits shifted out,** as it does for
  every unsigned type. It used to stop. A signed `<<` still stops.
- **`Integer` now names all eight types,** so a generic function over it can't
  negate its values. Constrain it to signed types to use unary `-`.
- **`enum<T>` and `switch` take any integer type.**
- **`std.bits`** gains `WrappingAdd`, `WrappingSub`, `WrappingMul`,
  `CheckedAdd`, `CheckedSub`, `CheckedMul`, `SaturatingAdd` and `SaturatingSub`.
- **`std.json`** gains `I8` to `I64` and `U8` to `U64`, and the status `Range`.
- **`std.text`** parses and formats each type: `ParseU8`, `ParseU64`,
  `FormatU64`, `FormatNumberU64` and others.
- **Changed: `std.ffi` arguments and results are `ffi.Value`,** an enum with a
  variant for each type. A signature names up to five integer arguments of any
  width. A value of another type is `InvalidArguments`. Write
  `[]ffi.Value{ffi.Value.I32(1)}` for `[]i64{1}`, and read a result with `match`.
- **Fixed:** copying an `ffi.Handle` stopped the program with
  `invalid record copy`.
- **Fixed:** a literal past `i32` works as an `i64` map key.
- **Fixed:** a type mismatch on a value typed `any` says `i64`, not `int`.
- A function of your own named like a new type, such as `u16`, must be renamed.
- Artifacts are generation 8. Rebuild older ones.

## M71 · `int` and `:=` are removed

`int` and `:=` are gone. Both changes break source; the migration release
below accepts the old and the new forms, so move your code there first.

- **`int` was removed.** Use `i64` for sizes and indexes, or a narrower type.
  The build error says so where the old name is used.
- **`:=` was removed.** Write `var i = 0` and `for var i = 0; i < n; i ++`.
- **An `i64` no longer becomes an `i32` by itself.** Write `i32(x)`, which
  stops if the value does not fit. `byte` to `i32` to `i64` is still implicit.
- **A literal local that nothing fixes is an `i32`,** not an `i64`.
  `var n = 3_000_000_000` with no use as an `i64` is a build error. A later
  use that needs another type names the use that fixed the first one.
- **Slices, maps, pointers and function types of different integer types
  don't mix:** `[]i32` is not a `[]i64`.
- `i64(1 << 40)` is now accepted: a conversion gives its literals their type.

## M71 · Explicit integer widths: the migration release

Every program that built with M80 still builds. Later M71 releases remove
`int` and `:=`, so this one gives you the forms to move to.

- **`int` is another name for `i64`.** They are one type, conversions between
  them add no code, and messages say `i64`. `len` and `cap` return `i64`.
- **`int` arithmetic stops on overflow** with `runtime: i64 overflow`, as `i64`
  already did. It used to wrap. A left shift that loses bits stops too, and a
  shift by 64 or more stops with `fixed-width shift count out of range`.
- **`for var i = 0; i < n; i ++`** declares a loop counter, with the same
  grammar as a `var` statement. `for let` is an error.
- **A local declared from a bare literal takes its type from its first typed
  use.** `var i = 0` compared with an `i32` is an `i32`. Without such a use, or
  when its uses need different types, it is an `i64`.
- **`byte`, `i32` and `i64` mix.** The narrower operand widens. An `i64` still
  converts to `i32` where one is needed, checked at run time; that ends in a
  later M71 release.
- **Fixed:** `-9223372036854775808` is read correctly everywhere, and an array
  length that does not fit `i64` is an error instead of a wrong length.
- **Fixed:** `std.wire` refuses a length or ID that does not fit, instead of
  stopping the program or returning another number.
- Artifacts keep generation 7. The compiler builds itself in the same time.

## M80 · An update evaluates its target once

- **Fixed: `+=`, `-=`, `*=`, `/=`, `%=`, `++` and `--` ran each call in their
  target twice.** When the second call gave another index or key, the statement
  read one element and overwrote a different one. `items[next()] += 1` now calls
  `next` once and stores to the element it read.
- The target's calls, indexes and keys run before the right-hand value.
- Targets made only of names, fields and constants behave as before. Artifacts
  keep generation 7.

## M79 · Record storage in generic code and unset records

- **Fixed: a store in a generic function copies.** `xs[0] = xs[1]` in
  `fn Dup<T>(xs mut []T)` made both elements share one record. Storing a `T`
  now copies a record, data enum or fixed array, by every route to the function.
- **Fixed: the first write to an unset record creates it.** After `var p P` or
  `make([]P, 2)`, setting a field used to stop with `unknown field`. Reads still
  give zero values, and the record is `nil` until it is written.
- Passing an unset record as `mut` creates it, so it is no longer `nil` after
  the call.
- Setting a field through a missing map key still stops, now with
  `cannot set a field of a missing map entry`.
- An unset fixed array now has its declared length when read: a field of an
  unset record, an element of `make([][2]i32, n)`, or a missing map key.
- **Fixed:** arithmetic on a constrained `T` in a function literal inside a
  generic function now builds.
- Artifacts keep generation 7. The compiler builds itself about 10% faster.

## M75 and M78 · Enums with data, generic records and enums

- **Enums with data.** A variant can carry named, typed fields:
  `type GameResult enum { Pending  Winner(team Team)  TiedGame(home i32, away i32) }`.
  Build one with `GameResult.Winner(team)`.
- **`match` works on every enum** and must cover every variant or have a
  `default` arm. `switch` still handles plain enums and scalars.
- An enum with data has a default value only when its first variant carries no
  data. Without one, `var` without a value, `make` with a length, `new`, an
  omitted field and a one-result map lookup are EV102.
- **Generic types.** Records and enums with data take type parameters:
  `type Page<T> struct { ... }`, `type Loadable<T> enum { ... }`. Arguments can be
  inferred from the expected type or the values.
- API views, compatibility checks and semantic snapshots describe both.
  Changing the variants, their fields or the type parameters of an exported
  type is incompatible.
- **Fixed: `Ok(record)` and `Err(record)` now copy the record.** Before, a later
  change to the original also changed the stored result.
- **Fixed:** a record returned by a generic function is a copy, also when the
  function read it from a map or slice.
- `Result` is unchanged otherwise. Existing programs that build with M77
  compile to the same bytes, apart from those that relied on the two fixes.

## M77 · Invalid indexing is a compile error

- **Breaking change: indexing with the wrong type no longer builds.**
  `ev check` and `ev build` report EV102 when `x[i]` or `x[lo:hi]` is applied
  to a value without elements, when a position or bound is not an integer, or
  when a map key does not fit the map's key type. `delete` and two-result map
  lookups follow the same key rule.
- This fixes a crash: `m[1]`, `m[1] = 2` and `delete(m, 1)` on a
  `map[text]i32` built and then ended the process with a segmentation fault.
- Programs that index correctly compile to the same bytes as before.

| Rejected | Write instead |
| --- | --- |
| `p[0]`, `p` is `*i32` | Use a slice for indexed data |
| `p[0]`, `p` is `*[]i32` | `(*p)[0]` |
| `values[Color.Green]` | An integer position |
| `units["m"]`, keys are `Unit` | `units[Unit.Metre]` |
| `ids[key]`, `key` is an `i32` and keys are `byte` | `ids[byte(key)]` |
| `names[key]`, `key` is `any` | `let name text = key`, then `names[name]` |

## M76 · Axiom is now Evadney

- **Breaking change: rename and rebuild everything.** The command is `ev`,
  sources are `.ev` files, artifacts are `.evb` files, and packages use
  `ev.json` and `ev.lock`. Every `AXIOM_NAME` variable is now `EV_NAME`,
  diagnostics are `EV101`–`EV107`, and an installation is `bin/ev`,
  `lib/ev/` and `share/ev/`. The old names are no longer recognized.
- Generation 7 artifacts start with `EVADNEYB`. The runner refuses
  generation 6 and older artifacts with a rebuild hint.
- The VS Code extension is `evadney-language` 0.9.0, for the `evadney`
  language; its settings are `ev.executable` and `ev.checkOnSave`.

| Previous name | Now |
| --- | --- |
| `axiom build`, `axiom run` | `ev build`, `ev run` |
| `main.ax`, `module.ax`, `*_test.ax` | `main.ev`, `module.ev`, `*_test.ev` |
| `out.axb` | `out.evb` |
| `axiom.json`, `axiom.lock` | `ev.json`, `ev.lock` |
| `AXIOM_CAPABILITIES` and every `AXIOM_*` | `EV_CAPABILITIES` and `EV_*` |
| `AX101`–`AX107` | `EV101`–`EV107` |
| `// axiom:driver` | `// ev:driver` |

## M76 S01 · Evadney names accepted

Axiom is becoming Evadney. This release reads the new names beside the old
ones so the next release can rename the tree; that release removes the old
names.

- Sources can be `.ev` files and directory modules `module.ev`; tests can
  be `*_test.ev`. A folder holding both `name.ax` and `name.ev` is an error
  naming both.
- `inspect`, `run` and package builds accept `.evb` artifacts. The format is
  unchanged: both names hold generation 6.
- A package can use `ev.json` and `ev.lock`. A folder holding both
  `ev.json` and `axiom.json` is an error naming both.
- Every `AXIOM_NAME` variable can also be set as `EV_NAME`; when both are
  set, `EV_NAME` wins.
- Release qualification reads the seed's runner, sidecars and entry sources
  from the seed's own `toolchain/active-sources.txt`, so a seed with older
  file names still checks itself.

## M70 · Records are values

- **Breaking change: rebuild everything.** Assignment, returns, captures
  and collection stores copy inline records and arrays. `var b = a` gives
  `b` its own record; updating `b` leaves `a` alone. Slice and map storage
  stays shared. Generation 6 adds the checked record copy instruction to
  ABF v3, and the runner refuses generation 5 artifacts.
- Plain record parameters are read-only. A writer declares `c mut Counter`
  and is called with `bump(mut c)`; it changes its caller directly. Forward
  the grant explicitly.
- The checker rejects writes to immutable records and recursive inline
  record layouts. Break a cycle with a slice or map, for example
  `Children[] Node`.

| Previous code | Migration |
| --- | --- |
| `fn bump(c Counter)` changes a field | Declare `c mut Counter` and call `bump(mut c)`. |
| `let c = Counter{}` then `c.N ++` | Use `var c` for a writable local. |
| `var b = a` to update `a` | Write to `a` directly or grant `mut a` to a writer. |
| `var item = rows[i]` to change the element | Update `rows[i].N` or pass `mut rows[i]`. |
| `type Node struct { Child Node }` | Use `Children[] Node` or a map. |

- Fixed before release: four compiler and toolchain sites still updated a
  local copy of a record where they meant the original. The visible one
  was a `return` from a `catch` arm, which popped the caller's handler, so
  the caller's next `throw` went uncaught.
- The compiler's own self-build is slower: 1.64 s against 0.85 s for the
  same build on M73, with 159 MB peak memory. Recovering compiler time is
  deferred.

## M73 S03–S04 · Trace roots in source

- **Breaking configuration change.** Remove `roots` from
  `AXIOM_SCOPE_TRACE_CONFIG` JSON. Mark each function or annotation group
  with `@trace_root` and rebuild. A legacy key fails before entry. With no
  marked functions, the report has `"traceRootCount":0` and empty events.
- `axiom inspect` displays marked functions. `axiom check --scope-report`
  includes them by default. Use `--scope-root` to select report entries.
- **Migrating from before M73 S02.** Replace text in authority calls and
  `@requires` with `trace.SystemScope` members or members of an enum
  extending `authority.Scope`. Launch grants and scope policies still use
  text. Check `schemaVersion` before decoding schema 3. A selected check
  emits `authorization.check` with its public outcome and path.

## M73 S02 · Typed application scopes

- Authority calls and `@requires` now take scope members instead of text.
  Use a `trace.SystemScope` member or a member of your own enum extending
  `authority.Scope`. Launch grants stay text.
- `trace.Observe` selections accept 1–16 distinct scopes. A selected
  request, check or entry requirement emits one authorization result with
  the scope, operation, outcome and call path.
- Trace schema 3 adds `authorization.check`. Readers must check the
  version before decoding a report. JSON trace roots move to source in
  M73 S03.

## M70 S02a · Record writer migration

- Record writers in the compiler and standard library now declare `mut`.
- The opt-in `check --records-audit` skips writes that already have an
  explicit grant.
- Assigning a record to a second name still shares changes between the
  two bindings. Value copies follow in a later M70 slice.

## M73 S01 · Extensible text enums

- An empty text enum declares an open base: `type Scope enum<text> {}`.
  Extensions use `enum<Base>`, as in
  `type Reports enum<Scope> { Read: "reports.read" }`.
- Each member needs a distinct nonempty text value across the build for
  its base; the compiler names both owners of a duplicate, across modules
  and packages.
- Members widen to the base, and a switch on the base needs `default`.
  Use `std.enums.Value` to get the text. Parse a specific extension with
  `std.enums.TryParse`.
- `axiom fmt` and the VS Code extension (0.8.0) support `enum<Base>`.
  Scope-typed authority APIs follow in M73 S02.

## M70 · Explicit updates to record arguments

- A record parameter may be written `counter mut Counter`. Call with
  `mut counter` on a writable binding, field or element. A call rejects
  overlapping record grants. Function types, exported signatures and
  semantic snapshots preserve the permission.
- `axiom check --records-audit FILE` reports writes through ordinary
  parameters, field updates through immutable bindings, possible sharing
  dependencies and recursive fields as JSON advice on stderr. Findings
  keep a successful check successful.
- This release adds the syntax and the audit only. Ordinary record
  writes, assignments and calls behave as before. Use the new spelling
  when migrating a record writer and forward the permission explicitly
  through its callers; M70's later slices make records values and
  migrate the standard library.

## M66 · Scope event handlers

- New `std.trace`: `Observe`, `Selection`, `Event`, `Report` and
  `SystemScope`. `trace.Observe(selection, handler, body)` runs `body` and
  hands `handler` an event each time a selected adapter is attempted and
  when it finishes. Inside a protected call, events wait until it returns;
  a handler that throws stops only itself. The compiler checks a handler's
  effects where `Observe` is called.
- The runner gains `raw.TraceBegin` and `raw.TraceEnd`, delivers events
  from its existing slot-32 hooks, and adds a `heap: trace-hook-calls` line
  to `AXIOM_VM_HEAP` reports.
- The scope gate lists only the calls on an AX106 path, and under an
  executable policy it rejects unresolved function values passed to
  standard-library functions (`unresolvedCallback`).
- No syntax change and no ABF generation change. Not yet: vetoing, region
  events, roots chosen in source, native hooks (M57), other platforms.

## M69 · Visible `append` growth

- `append` is accepted only where its result replaces the slice it grows:
  `xs = append(xs, …)` (the same name, field or map entry), or
  `return append(xs, …)` where `xs` is a local or a `mut` parameter.
  Other placements, such as `let next = append(base, 7)`, are AX102 and
  suggest a literal instead: `[]i32{base..., 7}`.
- Source-breaking, with no runtime change: the same programs build the
  same artifacts.
- Fixes the scope gate receiving the scope-policy file's path as an
  allowed scope in builds that use a cache directory.
- `std.wire`'s encoder changed form; the `wire-interchange` compatibility
  digest is updated.

## M67 · Read-only slice parameters

- Plain slice parameters such as `values []i32` provide read access.
  To update the caller's slice, declare `values mut []i32` and call
  the function with `mut values`. A writable callback retains that
  permission in its type, such as `fn(mut []i32)`.
- Read-only permissions follow aliases and nested collection access.
  To return an independently writable slice, copy its elements first.
  Slicing a collection of references copies its outer slots and keeps
  the referenced elements shared.
- Migrate source packages and their callers together. The destination
  of `collections.CopyBytes`, the slice in `collections.FillBytes`, and
  the slice in `collections.Set` now take an explicit write grant.
- Regenerate old API baselines with `axiom api emit --view VIEW ROOT`
  and pass the new baseline and its digest to `axiom api check`. Either
  direction of a public slice-parameter mode change is API-incompatible.
- Permissions are checked before lowering. Slice parameter passage uses
  the same VM calling convention and storage as before.
- The bootstrap sources now use `mut`, so this release is built from the
  `m67-syntax-d7af2ec` seed, and the checked-in seed is refreshed.

## M68 · Scope gate checks passed callbacks

- A function passed by name, as in `collections.ForEach(values, save)`,
  now counts as called by the function that passes it. Earlier releases
  didn't check callbacks given to standard-library functions or to
  functions in another file, so a group that rejects a scope could still
  reach it through one.
- A build that relied on that gap now fails with AX106. The call chain
  names the passing function, for example
  `main.Audited -> stdlib.collections.ForEach -> main.record -> stdlib.fs.Append`.
  No program in the repository relied on it, and every existing scope
  diagnostic is unchanged.

## M67 · Slice write grant syntax

- A function can mark a slice parameter it writes to with `mut`:
  `fn write(values mut []i32)`. A caller passes the argument with `mut`
  too: `write(mut values)`. A function type carries the mark, as in
  `fn(mut []i32)`, and the checker compares it exactly, so a function
  that writes can't stand in for one that only reads, or the reverse.
- Leaving out `mut` where the parameter has it, or adding it where the
  parameter doesn't, is a check error that says which to do. `mut` is
  allowed only on a nonvariadic slice parameter of a function; anywhere
  else (a return type, a variable, a record field, a macro argument or a
  spread) it is rejected.
- This release adds the syntax only. A plain slice parameter can still be
  written to; M67's later slices make plain slice parameters read-only and
  migrate the standard library.
- `axiom fmt` formats `mut` as a word, and the VS Code extension (0.7.0)
  highlights it.

## Idea 59 · Stage-0 qualification

- `axiom qualify release` builds generation 1 with a stage-0 compiler and
  linker: the seed's runner runs the seed compiler to build the new
  compiler, which then builds generation 1. A change to the artifact format
  is now qualified straight from the existing seed, with no bridge release
  and no seed refresh.
- `axiom qualify plan` shows the two new stages, `compiler-g0` and
  `linker-g0`. Each release does one more compile, a few seconds.
- No change to the language, the runner or the artifact format.

## M64 · Adapter tracing

- The opt-in runtime scope trace (`AXIOM_SCOPE_TRACE_CONFIG`) now covers
  every standard-library adapter the compiler classifies, not only
  `store.Read`. `scopes` accepts any of `store`, `network`, `filesystem`,
  `database`, `process`, `process.exec`, `host` and `crypto.random`.
- Each classified call records an `operation.attempt` and an
  `operation.result` (`completed`, `denied` or `error`, with a public
  status where the adapter has one). Nested adapters are recorded
  separately, and `std.http.Fetch` records both `network` and
  `process.exec`. No argument, path, URL, payload or returned value enters
  the trace. The trace schema is now version 2.
- The compiler owns the adapter inventory and writes it to a new section
  of the artifact, so ABF v3 moves to generation 5. `axiom inspect` lists
  it. A generation 5 runner rejects generation 4 artifacts with the usual
  rebuild message, so rebuild existing artifacts.
- No new syntax, authority or effect. With tracing off, calls do no extra
  work. Native trace hooks and other platforms come later.

## M65 · Variadics and spread

- A final parameter written `values ...T` accepts zero or more `T` values.
  Inside the function it is a `[]T`. Function types spell it
  `fn(...T) -> R`, a different type from `fn([]T) -> R`.
- `xs...` passes every element of an array or slice `xs` as variadic
  arguments, and adds them to a slice or array literal or to `append`'s
  elements. Any number of spreads can appear in any position, with exact
  element types. A fixed-array literal spreads only fixed arrays.
- A call or literal with spreads always builds new, non-`nil` storage, in
  order, reading each spread once. Fixed-array elements are copied; slices,
  maps and records inside stay shared. No new instruction and no ABF change.
- `axiom fmt`, `axiom api emit` and `check` (`...I32`), `inspect
  --workspace`, `axiom cost` (slice and array literals and spreads are
  priced) and `@complexity` (a slice spread counts as a loop) understand the
  new forms. The VS Code grammar highlights `...`.

## M38 S03 · Unresolved value names

- `axiom check` and `axiom build` report `AX102: unresolved name NAME` at
  an unknown value name, including in interpolation and on the left of an
  assignment. Both exit 1 and the rejected build publishes no artifact.
- For a qualified value name, the diagnostic identifies the first unresolved
  component. Existing missing-call, standard-library member, and macro
  template diagnostics keep their wording.

## M63 · Integer bit patterns

- New pure-Axiom `std.bits` converts `i32` and `i64` values to and from fixed
  big- or little-endian byte arrays while preserving the exact
  two's-complement pattern.
- `UnsignedI32` returns the pattern as `0..4294967295` in an `i64`;
  `FromUnsignedI32` returns `(0, false)` outside that range.
- `OnesI32`/`OnesI64`, `LeadingZerosI32`/`LeadingZerosI64`, and
  `TrailingZerosI32`/`TrailingZerosI64` count within the fixed width. Both
  zero counts return the full width for zero.
- The module needs no capability and adds no source syntax. Number formatting
  stays in `std.text` (`${value:08x}` since M62); M63 adds no `Hex*`,
  `Format*`, wrapping, checked, or saturating function.

## M62 · Formatted interpolation

- A placeholder in `$"..."` may end with `:spec`:
  `[[fill]align][+][#][0][width][.precision][type]`, with `x X o b c`
  types and `{name}` for a width or precision from an `int` or `i32`
  binding. The spec starts at the first `:` outside brackets and literals.
  Mistakes are `AX102` at the spec: an empty spec, misordered parts, an
  unknown type, a width or precision above 255, a `-` or space sign, a bare
  `#`, `0` with fill or align, precision on a number, a spec on `any` or an
  enum, and a `{name}` that isn't an `int` or `i32` binding.
- A formatted placeholder lowers to a call into `std.text`, which the
  compiler loads even if the file doesn't import it. Programs without a
  spec build to the same bytes as before.
- Placeholders accept `i64`, `byte` (printed as a number) and `text.Cell`.
- `std.text` adds `Base`, `ParseIntStatus`, `Align`, `Style`, `Spec`,
  `Cell`, `FormatIntBase`, `FormatI64Base`, `ParseIntBase`,
  `ParseIntLiteral`, `ScalarCount`, `PadLeft`, `PadRight`, `PadCenter`,
  `FormatNumber`, `FormatText`, `FormatCell` and `FormatBool`. None stops
  the program; widths are clamped to 0 through 255.
- The `$`-prefix build advice also fires for `"${x:08x}"`.
- VS Code extension 0.5.0 highlights placeholders, format specs and
  `0x`/`0o`/`0b`/`_` literals.

## M34 S06 · A try needs catch or finally

- `try { ... }` with no `catch` or `finally` is now
  `AX101: try requires catch or finally` at the `try`, from both
  `axiom check` and `axiom build`. It used to pass `check` and then fail
  `build` with `abf3: unsupported name try`.
- `try` stays an ordinary name. When a record named `try` is in scope,
  `try{...}` and `try {...}` are record literals as before.

## M61 · Library packages and grouped imports

- A library's root module is named after the package: `example.com/auth`
  declares `module auth` in the files next to `axiom.json`. `axiom build` on a
  library checks it, prints `checked PACKAGE: library, no artifact written`,
  and writes nothing. `axiom init --lib` makes one.
- `source` in `axiom.json` is optional and is `.` or `src`. Without it the
  source is next to `axiom.json`. New `test` and `build` keys name folders that
  are not part of the package. Folders whose names start with `.` and folders
  with their own `axiom.json` are skipped. `axiom pkg manifest set` takes
  `--source`, `--test` and `--build`, and `axiom pkg manifest unset` removes one.
- Imports from a dependency are `from KEY use MODULE` or
  `from KEY use { A, B as C }`. A second `from KEY` in a file is advice,
  `advice.repeated-from`, and `axiom fmt` merges them. `axiom fmt --width N`
  sets the line width, 100 by default. `axiom check` prints advice and takes
  `--hints on|off`. A watch prints an advice once per change to its file.
- `axiom check FILE` checks a file in a package with the package's
  dependencies.
- VS Code extension 0.4.0 completes and highlights the new imports.
- Upgrade note: `use MODULE from KEY` is an error. Write
  `from KEY use MODULE`; the error gives the line. A manifest without
  `source` whose files are in `src/` needs `"source": "src"`.

## M60 · Record type identity

- Two records with the same name in different modules are different types.
  Passing one where the other is wanted is now
  `AX102: cannot use a.Item as b.Item argument`. It used to compile, and could
  crash the program.
- The compiler checks each value in a record, slice, array or map literal and
  in `append`. `P{Name: 5}` for a text field used to compile and crash. An
  unknown field name and too many values are errors too.
- Two packages can both declare the same record in modules of the same name.
- Upgrade note: a program with one of these mistakes stops compiling. The error
  points at the value and names the type it needs.

## M59 S07 · Export a module

- An API view can export every public declaration of a module with one entry,
  `"template.*"`. `axiom api emit` still prints each declaration, and
  `axiom api check` reports one that was added. Quote it in a shell:
  `axiom pkg manifest view create 1 --export 'template.*'`.
- A program can have 1,048,576 tokens in all files together. The limit for one
  file is still 262,144.
- Releases before this one can't read a package that uses `MODULE.*`.

## M59 S06 · Correct package names

- `axiom pkg fix` writes `_` for `-` in the package names in `axiom.json`, for
  the package itself and for the released packages it requests. It prints each
  change and leaves every other byte alone. Other commands that reject such a
  name now say to run it.

## M59 · Source dependencies and explicit imports

- `use MODULE from KEY` imports a module of the dependency KEY in
  `axiom.json`. `use MODULE as NAME` gives a module a local name. The package
  name no longer has to match a module name.
- A dependency can be a folder: `"html_views": { "path": "../html-views" }`.
  Each build reads its current source, with no repository or lockfile.
  `--locked` refuses such a build.
- An import from an undeclared package is an error that names the nearby
  match. `axiom pkg fix` adds it, `axiom pkg add KEY PATH` adds a chosen one
  and `axiom pkg find` lists what is nearby. A build never edits `axiom.json`.
- `axiom check ROOT` checks every module of a package with its dependencies.
  `axiom fmt` formats files that import a dependency.
- `_` is valid in a package name, and a folder `src/html-views/` holds
  `module html_views`.
- A module that an API view exports must exist. `axiom pkg manifest validate`
  now rejects a package whose source tree a build would reject.
- Packages in one build can have modules with the same name. Two of them can't
  both declare the same record in such a module.
- Private VS Code extension 0.3.0 completes imports, adds dependencies and
  checks whole packages. It also restores standard-library completion, which
  stopped working when library modules became `stdlib.NAME`.
- Upgrade note: change `use KEY` for a dependency to `use MODULE from KEY`. The
  error prints the exact line.
- Upgrade note: change `-` to `_` in the name part of a package identity, in
  `axiom.json` and in the manifests that request it, then run
  `axiom pkg resolve`. A publisher such as `my-team.dev` keeps its hyphen.

## M55 · Portable bytecode and register VM

- Programs compile to ABF v3, a compact register bytecode, and run on a
  virtual machine in the runner. The tree walker and its JSON artifact
  format are gone. A 1,000,000-iteration loop takes 0.02 s (was 7.8 s),
  building the toolchain 1.1 s (83 s), and a forced-clean release 26 s
  (4 min 23 s).
- The runner uses no Foundation or Objective-C. `native.sys` is the only
  module that calls the operating system, and `docs/porting.md` says what a
  port to another platform supplies.
- `int` is a full 64-bit integer. Memory is managed by a tracing collector,
  which also frees cycles. Calls nest 200,000 deep.
- Integer literals are written in decimal, `0x`, `0o` or `0b`, with `_`
  between digits. They take their type from their context, and constant
  expressions are folded in it.
- Arrays are values: every store copies one, with the arrays nested in it.
  An array literal has exactly N elements, and a `let` array or an array
  parameter cannot be written through.
- `byte` arithmetic and `byte(n)` stop with `byte overflow` outside 0-255,
  as `i32` and `i64` do for their ranges.
- `any` values keep their type: conversions out of `any` are checked.
- `axiom inspect FILE.axb` prints an artifact's instructions.
- Canonical JSON orders names by byte and writes numbers exactly. JSON input
  must follow RFC 8259, with at most 128 levels.
- Upgrade note: rebuild every `.axb`. This runner loads only format 3.
- Upgrade note: a leading zero (`0755`) is refused; write `0o755` or `755`.
  `byte(n)` no longer wraps; write `byte(n & 255)` for the low 8 bits. A
  function that changes its copy of an array parameter declares
  `var local = values`.
- Upgrade note: `~` at the start of a path is no longer expanded, and
  `raw.JSONInt` and `raw.JSONBool` accept only an integer and a boolean.

## M54 · Fast release qualification

- `toolchain/qualification.yml` is recipe version 3 (70 lines, was 749). It
  declares the bootstrap products and a fixed-point depth; `axiom qualify`
  derives the stages. Version 2 recipes are rejected.
- A release proves the fixed point once: the seed builds generation 1, which
  builds generation 2, and the two must be byte-identical. The verifier no
  longer rebuilds runner, compiler or toolchain generations. The receipt
  records `fixedPoint` digests and stage keys and a cached `seedCheck`.
- The verifier runs the regression suite one test file per lane, in
  `min(cores - 2, 8)` lanes, with timing-sensitive files in one chain.
  `axiom test --file PATH` selects test files.
- `axiom qualify change` runs the change tier, and `qualify release --resume`
  reuses the passing work of an earlier release with the same inputs.
  `qualify release` refuses a git root with untracked or ignored files.
- Owned child processes start with SIGINT and SIGQUIT at their defaults and
  inherit only standard input, output and error.
- M47 conformance fixtures moved to `testdata/m47/qualification-cases.yml`;
  cases 4703 and 4704 and `scripts/bootstrap-m46-bridge.sh` were removed.
- Upgrade note: release from a `git archive` export, and convert a private
  version 2 recipe by declaring `bootstrap.products` and `bootstrap.fixedPoint`.

## M53 · Self-hosting seed and release paths

- `release/darwin-arm64` is refreshed and builds the current source; a
  forced-clean `axiom qualify release --seed release/darwin-arm64` passes.
  `sh scripts/local-release.sh seed DIST` refreshes it from a qualified
  distribution after checksum, runner-digest and smoke checks.
- `local-release.sh retain` also activates the release, so `release/current`
  always names the newest retained release.
- `axiom qualify` grants itself `process.exec` from the checkout's
  `axiom.json` (`{"qualify": {"capabilities": ["process.exec"]}}`) when
  `AXIOM_CAPABILITIES` is unset.
- `axiom build PACKAGE_DIR` compiles packages in place from a canonical
  absolute root. Diagnostics name the package's own files.
- Upgrade note: package diagnostics print absolute paths, and
  `AXIOM_CAPABILITIES=process.exec` is no longer needed for `qualify` in this
  checkout.

## M50 · Incremental compiler artifacts

- Opt-in `AXIOM_COMPILER_CACHE` reuse stores integrity-checked checked
  summaries and deterministic lowered fragments for direct, package, test,
  compiler, and toolchain compilation routes.
- Interface and context keys cover transitive visible declarations, package
  views, scope and build options, standard-library sources, target and
  compiler identity. Unsupported graphs take an explicit full-work fallback.
- `AXIOM_COMPILER_TRACE` reports unit dispositions and avoided work. Unsetting
  `AXIOM_COMPILER_CACHE` and `AXIOM_COMPILER_BUNDLE` is the complete compiler
  reuse bypass used by forced-clean qualification.
- The precomputed standard-library bundle and all M51 throughput experiments
  were measured and deferred; neither changes the shipped distribution.

## M52 · Local YAML build runner

- Use `axiom pipeline plan` and `axiom pipeline run` to validate and run
  version-1 recipes with explicitly bound local tools.
- Checkout qualification loads `toolchain/qualification.yml` at invocation
  time. Edit the build graph, focused tests, or conformance scenarios without
  rebuilding an installed toolchain. A fresh checkout can build with a
  compatible `axiom` on PATH.
- Qualification still records stage dispositions, exact artifact and archive
  equivalence, installed regressions, and elapsed time.
- The version-2 recipe exposes named `products` and `reference` targets.
  `qualify build --target` freezes their declared inputs from explicit
  `--fixture-root NAME=/absolute/path` bindings while preserving unrelated
  build-stage reuse.

## M48 · Milestone evidence audit

- `axiom verify milestones` inventories milestone evidence and can check a
  completion ledger against a separately pinned outcome map and release.

## M46 · Filesystem module enforcement follow-up · 2026-12-13

Qualified with M43 S07 as `m43-m46-cb423a8` on Darwin arm64.

- Bootstrap, standard-library, native, and tooling modules now live in their
  directory-owned `module.ax` paths. Direct imports resolve only the exact
  owning directory; flat siblings, dotted filenames, and recursive header
  searches no longer participate in resolution.
- Every compiler, toolchain, native-backend, and native-runner build receives a
  nonempty source policy derived from `toolchain/active-sources.txt`.
- `axiom verify modules --root ROOT` audits maintained Axiom sources. The M47
  seed crosses the layout change through `scripts/bootstrap-m46-bridge.sh`,
  which always publishes a canonical policy-aware compiler before rebuilding.

## M43 · Concurrency conformance follow-up · 2026-12-13

Qualified with M46 S04 as `m43-m46-cb423a8` on Darwin arm64.

- Task scopes now expose `End` for scope-owned handle invalidation and
  `FailureOrder` for spawn-ordered failure identities. `OutOfScope` makes an
  escaped handle observable.
- `StartResultI32` and `JoinResultI32` preserve `Result<i32,i32>.Err` as a
  successful typed task value instead of converting it to task failure.
- Cases 4311–4314 now directly exercise cleanup, sibling cancellation,
  repeated joins, transfer and effect rejection, deadline cleanup, healthy
  actor independence, job identity, explicit retry decisions, and process
  terminal outcomes. The executor remains deterministic and cooperative.

## M47 · Incremental build orchestration · 2026-12-13

Qualified as `m47-ea7e3a5` on Darwin arm64. The three fresh archive
qualifications each finished in under 282 seconds.

- Added `axiom qualify plan` and content-addressed release qualification with
  exact M18 evidence restoration, forced-clean `--no-cache` replay, inspection,
  bounded eviction, source-generation keys, and persisted stage diagnostics.
- Added deterministic test repetition, fail-fast selection, listing, sharding,
  compiled-suite artifact reuse, and a measured persistent-worker experiment.
- `std.process` now exposes owned asynchronous `Start`, `Poll`, `Wait`, and
  `Cancel` operations with one terminal observation, bounded streams, elapsed
  time, peak RSS, timeout and process-group cleanup. These operations require
  host ABI 11.
- Qualification concurrency is separate operating-system child processes; M43
  cooperative tasks are not described as OS threads or CPU-parallel workers.

## Batch 12 · M41–M46 · 2026-12-11

Qualified as `m41-m46-8a55271` on Darwin arm64.

- Added once-evaluated `switch`/`case` dispatch with exhaustive enum checking,
  scalar defaults, duplicate diagnostics, and formatter support.
- `axiom run --manifest` now reads reviewed runtime capability grants and an
  FFI policy path; explicitly present environment settings retain precedence.
  Configured launch uses host ABI 10.
- Added deterministic cooperative `std.task`, bounded `std.channel`, and
  isolated `std.actor` APIs with cancellation, deadlock, restart-budget, cell,
  and explicit byte-copy outcomes. No CPU-parallel execution is promised.
- Added named and inline generic constraint unions, specialization checks,
  forwarding-set validation, and public API/semantic representation.
- Added bounded `std.yaml` and `std.csv` parsing and emission with typed
  diagnostics and no partial result on failure.
- Manifested packages now reserve source-root files for `module main` and
  derive reusable dotted module names from child directories. Update mixed
  source roots by moving each module to its matching directory. Direct
  single-file builds remain compatible.

## M40 · 2026-12-11

Qualified as `m40-help-d6913bf` on Darwin arm64.

- Public `--help` pages now describe each command's purpose, flags,
  positional arguments, defaults, and exit statuses in separate sections.
  Command families list their subcommands and provide specific help for
  each supported nested route.

## Batch 11 · 2026-12-10

Qualified as `batch-11-6264787` on Darwin arm64.

- Builds with inferred output now write under the invocation directory's `build/` directory. Update scripts that expect `FILE.axb`, `DIR.axb`, or `out.axb` directly in the invocation directory. A subsequent build can atomically replace an eligible Axiom-owned output. Rejected edits preserve the previous artifact.
- Calls to unresolved functions are rejected during `check` and `build`, including qualified calls in skipped branches, pipelines, and interpolation expressions. Imports are file-local. Declare each file's own imports and pass private callbacks explicitly across module boundaries.
- Successful builds can suggest adding `$` to an ordinary quoted string containing resolvable interpolation markers. Use `axiom build --hints off` to turn off advisories.
- `axiom verify syntax` checks mapped syntax evidence from complete installed test streams. It reports declared gaps alongside missing, skipped, or failed tests.
- The managed build publisher uses host ABI 9. Use the runner and toolchain sidecars from the same release.

## Batch 10 · 2026-12-10

Qualified as `batch-10-031af06`. Added typed `throw` and `catch`, lexical `finally`, and function-scoped `defer`. Artifacts using these forms require host ABI 8. Watch mode now retries when a file disappears during the input scan and discards superseded candidates before publication.

## Batch 9 · 2026-12-10

Qualified as `batch-9-64363c5`. Added checked `i64` math, bounded byte patterns, controlled subprocess input and cancellation, a buffered HTTP client, overlap-safe byte copies, and capability-checked OS entropy. Controlled subprocess execution and entropy use host ABI 7.

## Batch 8 · 2026-12-10

Qualified as `batch-8-f4c2146`. Added bounded byte-text operations, filesystem staging and publication, and SHA-256 utilities. `axiom semantic diff` gained terminal views and exact declaration selection. Existing compact JSON output remains compatible. The new filesystem primitives use host ABI 6.

## Batch 7 · P002 renderer · 2026-12-10

Qualified as `p002-10c9eb5` on the Batch 6 toolchain. The standalone renderer provides `check` and `preview`, strict template data, named slots and partials, graph and render limits, and escaping for supported HTML contexts. See the [renderer sources and fixtures](https://github.com/haroldcampbell/evadney-examples/tree/main/html-views).

## Batch 6 · 2026-12-10

Qualified as `batch-6-f839177`. Added `$"..."` interpolation, exact-length byte-buffer resizing, byte-offset delimiter search, bounded text assembly, and whole-file reads with typed outcomes. The bounded file reader uses host ABI 5.

## Version reporting · 2026-12-09

Qualified as `m33-s05-2cc36bf`. Added `axiom --version`. For a retained installation before this release, identify it by its `release/versions/<id>` directory or run `readlink release/current` to inspect the active local selection.

## Batch 5 · 2026-12-08

Added per-command help, inferred output filenames, last-good watch builds for a dependency-free local package, and a diagnostic for type-before-name local declarations. Inferred outputs were placed directly in the invocation directory. Watch publication requires host ABI 4. Private VS Code extension 0.2.1 added formatting and saved-source diagnostics. Extension 0.2.2 later added standard-library completion and signature help. See [VS Code setup](editors/vscode/README.md).

## Batches 1–4 · 2026-12-07

| Release | Changes |
| --- | --- |
| Batch 4 · `batch-4-e9a7e9c` | Composed work bounds and cooperative deadlines. Deadline artifacts require host ABI 3. |
| Batch 3 · `batch-3-f193250` | Approved Darwin C-library calls and opaque handle ownership. C bridge artifacts require host ABI 2. |
| Batch 2 · `batch-2-77d9be6` | Checked signed fixed-width integers and exhaustive typed `Result<T,E>` handling. These operations introduced ABF format 2. |
| Batch 1 | Bounded JSON, semantic report selection, bounded subprocesses, and compile-time scope reports with runtime tracing. |

## Earlier milestones

- M20 introduced executable scope policies and restricted function groups. M21 added aliases and generic functions. M22 introduced the managed-reference `interface` carrier and kept `any` available for values of different types. M23 added structural bounds and side-by-side dependency releases. M24 added propagation of `(T, bool)` pairs. M25 added checked capability requirements at function entry.
- M9 released package inspection after the E01 prototype at `e849c11`. M10–M15 added reviewed declaration identity mappings, semantic diffs, declaration freezes, manifest editing, and locked API-view enforcement for split-source packages.
- M4.1 and M4.2 standardized primitive names and executable entry declarations. For current programs use lowercase primitive names and `module main` for the entry file. M6.8 repaired archived handbook examples that showed unsupported forms such as `value.(i32)`, `interface{}`, `switch`, `fallthrough`, `goto`, and `for ... range`. These examples are historical documentation, so their presence in the archive does not establish support in an earlier compiler.
- M6.2 delivered the zero-Go Axiom-hosted toolchain on Darwin arm64. M16–M18 moved regression checks into fixture-driven Axiom tests and reduced rebuild time. The M18 distribution at `e63f51f` remains the checked-in bootstrap seed, with ABF format 1 and host ABI 1.

The M18-era syntax audit also recorded permissive parsing of some unsupported
spellings. For example, `0x2a` evaluated to `0`, `4_2` evaluated to `4`, and
the runner rejected `&^` even when the parser recognized it. Use decimal
integers and supported bitwise operators in source.

### Replay the M18 stock verification

The stock archive verifier uses the source revision that shipped the archive.
To replay it, run these commands from the Axiom checkout.

```sh
stock=$(mktemp -d)
mkdir "$stock/source"
git archive e63f51f | tar -x -C "$stock/source"
(
    cd "$stock/source"
    release/darwin-arm64/axiom verify release --evidence "$stock/evidence"
    ./scripts/package-m62.sh "$stock/axiom-m62-darwin-arm64.tar.gz"
)
```
