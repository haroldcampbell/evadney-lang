# 14 · Running a program

Each rule pairs a program that is refused, or that stops with a runtime error,
with a working alternative. Run the examples with
`ev verify spec --chapter 14`. A failing rule records a difference between the
contract and the runtime.

A runtime error is a mistake that is found only while the program runs. The
`errors` rules list each one with its message. Evadney code compiled to native
code must behave the same.

### start.main

A program starts at `fn main() -> i32` in `module main`. `main` takes no parameters and returns an `i32`.

```ev reject EV102 line=3
module main

fn main() {
    return
}
```

```ev reject EV102 line=3
module main

fn main() -> text { return "done" }
```

```ev reject EV102 line=3
module main

fn main(args []text) -> i32 { return 0 }
```

```ev reject EV101 line=1
module app

fn main() -> i32 { return 0 }
```

```ev reject EV102 line=1
module main

fn start() -> i32 { return 0 }
```

Why: The toolchain has to know where to start and what the program gives back.

Fix: Declare `fn main() -> i32`. Read the arguments with `cli.Args()` from `std.cli`.

```ev run 4
module main

fn main() -> i32 {
    return 4
}
```

### start.type-parameters

`main` takes no type parameters.

```ev reject EV102 line=3
module main

fn main<T>() -> i32 { return 0 }
```

Why: Nothing calls `main` with a type, so `T` would never have one.

Fix: Remove the type parameters.

```ev run 4
module main

fn same<T>(value T) -> T { return value }

fn main() -> i32 {
    return same(4)
}
```

### start.first

No code runs before the first statement of `main`. A module holds declarations only.

```ev reject EV101 line=3
module main

var total = 4

fn main() -> i32 { return total }
```

Why: Code that runs before `main` would depend on the order of the modules.

Fix: Create the value in `main` and pass it on.

```ev run 4
module main

fn total() -> i32 { return 4 }

fn main() -> i32 {
    return total()
}
```

### exit.result

When `main` returns, the program prints the value on a line of its own after any other output, and ends with exit status 0. The value isn't the exit status.

```ev run total 4
module main

use std.cli

fn main() -> i32 {
    cli.Out("total ")
    return 4
}
```

```ev run -7
module main

fn main() -> i32 {
    return -7
}
```

Nothing to reject: `main` may return any `i32`.

### exit.cleanup

Deferred calls of `main` run after its result is known and before the result is printed.

```ev run ab4
module main

use std.cli

fn total() -> i32 {
    cli.Out("a")
    return 4
}

fn main() -> i32 {
    defer cli.Out("b")
    return total()
}
```

Nothing to reject: This is an order of events, not a restriction.

### exit.explicit

`cli.Exit(status)` ends the program at once with that exit status. It prints no result, and runs no deferred calls and no `finally` blocks.

Tests: accept languageSpec/m88_language_spec_test.ev:TestM93Case9330ExplicitExit

Nothing to reject: Any function may end the program.

### exit.status-range

`cli.Exit` takes a status from 0 to 255. Any other is a runtime error.

```ev stop exit status out of range
module main

use std.cli

fn main() -> i32 {
    cli.Exit(256)
    return 0
}
```

```ev stop exit status out of range
module main

use std.cli

fn main() -> i32 {
    cli.Exit(-1)
    return 0
}
```

Why: The system keeps only eight bits, so 256 would report success.

Fix: Use a status in the range, such as 1 for any failure.

```ev run 4
module main

use std.cli

fn main() -> i32 {
    let failed = false
    if failed { cli.Exit(1) }
    return 4
}
```

### exit.output

Output appears in the order it was written. A program that ends early keeps everything it wrote before.

Tests: accept languageSpec/m88_language_spec_test.ev:TestM93Case9330OutputOrder

Nothing to reject: This is an order of events, not a restriction.

### errors.stop

A runtime error ends the program with exit status 2. It writes `runtime:` and the message to standard error, and no result to standard output.

```ev stop index out of range
module main

fn main() -> i32 {
    let items = []i32{4}
    var at = 1
    return items[at]
}
```

Why: The program can't go on with a value that doesn't exist.

Fix: Check the value before using it.

```ev run 0
module main

fn main() -> i32 {
    let items = []i32{4}
    var at = 1
    if at < len(items) { return items[at] }
    return 0
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9330RuntimeError

### errors.final

A runtime error can't be caught. No `catch`, `finally` or deferred call runs after it.

```ev stop division by zero
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    var parts = 0
    try { return 8 / parts } catch failure Failed { return failure.Code }
}
```

Why: A runtime error is a mistake in the program, not a failure that a caller can handle.

Fix: Check first, and return a `Result` or throw an exception for a failure that the caller should handle.

```ev run 4
module main

type Failed struct { Code i32 }

fn share(parts i32) -> i32 {
    if parts == 0 { throw Failed{Code: 4} }
    return 8 / parts
}

fn main() -> i32 {
    try { return share(0) } catch failure Failed { return failure.Code }
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9330RuntimeErrorIsFinal

### errors.overflow

An integer result that doesn't fit its type is a runtime error that names the type. This holds for operators and for conversions. `byte` is named for `u8`.

```ev stop i32 overflow
module main

fn main() -> i32 {
    var n i32 = 2147483647
    return n + 1
}
```

```ev stop i8 overflow
module main

fn main() -> i32 {
    var n i8 = 127
    n += 1
    return 0
}
```

```ev stop i16 overflow
module main

fn main() -> i32 {
    var n i16 = 32767
    n += 1
    return 0
}
```

```ev stop i64 overflow
module main

fn main() -> i32 {
    var n i64 = 9223372036854775807
    n += 1
    return 0
}
```

```ev stop byte overflow
module main

fn main() -> i32 {
    var n u8 = 255
    n += 1
    return 0
}
```

```ev stop u16 overflow
module main

fn main() -> i32 {
    var n u16 = 65535
    n += 1
    return 0
}
```

```ev stop u32 overflow
module main

fn main() -> i32 {
    var n u32 = 0
    n -= 1
    return 0
}
```

```ev stop u64 overflow
module main

fn main() -> i32 {
    var n u64 = 0
    n -= 1
    return 0
}
```

```ev stop i32 overflow
module main

fn main() -> i32 {
    var n i64 = 5000000000
    return i32(n)
}
```

Why: Continuing with a different number would hide the mistake.

Fix: Use a wider type, or check the range first.

```ev run 4
module main

fn main() -> i32 {
    var n i64 = 2147483647
    n += 1
    if n == 2147483648 { return 4 }
    return 0
}
```

### errors.division

Dividing an integer by zero is a runtime error, and so is its remainder.

```ev stop division by zero
module main

fn main() -> i32 {
    var parts = 0
    return 8 / parts
}
```

```ev stop division by zero
module main

fn main() -> i32 {
    var parts = 0
    return 8 % parts
}
```

Why: The result doesn't exist.

Fix: Handle zero before dividing.

```ev run 4
module main

fn main() -> i32 {
    var parts = 0
    if parts == 0 { return 4 }
    return 8 / parts
}
```

### errors.shift

Shifting by a negative count, or by the width of the type or more, is a runtime error.

```ev stop fixed-width shift count out of range
module main

fn main() -> i32 {
    var count = 32
    return i32(1) << count
}
```

```ev stop fixed-width shift count out of range
module main

fn main() -> i32 {
    var count = -1
    return i32(1) >> count
}
```

Why: No bit of the value would be left, which is rarely intended.

Fix: Keep the count from 0 up to the width minus one.

```ev run 8
module main

fn main() -> i32 {
    var count = 3
    return i32(1) << count
}
```

### errors.index

An index must be at least 0 and less than the length. This holds for arrays, slices and text.

```ev stop index out of range
module main

fn main() -> i32 {
    let items = []i32{4, 5}
    var at = 2
    return items[at]
}
```

```ev stop index out of range
module main

fn main() -> i32 {
    let items = [2]i32{4, 5}
    var at = -1
    return items[at]
}
```

```ev stop index out of range
module main

fn main() -> i32 {
    let word = "ab"
    var at = 2
    return i32(word[at])
}
```

Why: There is no element at that place.

Fix: Compare the index with `len` first.

```ev run 5
module main

fn main() -> i32 {
    let items = []i32{4, 5}
    var at = len(items) - 1
    return items[at]
}
```

### errors.slice

The bounds of a slice expression must be in order and at most the length.

```ev stop slice bounds out of range
module main

fn main() -> i32 {
    let items = []i32{4, 5}
    var end = 3
    return i32(len(items[0:end]))
}
```

```ev stop slice bounds out of range
module main

fn main() -> i32 {
    let items = []i32{4, 5}
    var start = 2
    return i32(len(items[start:1]))
}
```

Why: Some of the elements don't exist.

Fix: Limit the bounds with `len`.

```ev run 2
module main

fn main() -> i32 {
    let items = []i32{4, 5}
    var end = 2
    return i32(len(items[0:end]))
}
```

### errors.length

`make` needs a length of at least 0.

```ev stop negative length
module main

fn main() -> i32 {
    var size = -1
    return i32(len(make([]i32, size)))
}
```

Why: A slice can't have fewer than no elements.

Fix: Check a length that is calculated or read.

```ev run 3
module main

fn main() -> i32 {
    var size = 3
    return i32(len(make([]i32, size)))
}
```

### errors.unset

Indexing or slicing a slice that was never set is a runtime error. So is calling a function that was never set.

```ev stop value is not indexable
module main

fn main() -> i32 {
    var items []i32
    return items[0]
}
```

```ev stop value is not sliceable
module main

fn main() -> i32 {
    var items []i32
    return i32(len(items[:]))
}
```

```ev stop value is not callable
module main

fn main() -> i32 {
    var next fn() -> i32
    return next()
}
```

Why: There is nothing to read or call yet.

Fix: Set the variable first, or ask `isNil`.

```ev run 4
module main

fn main() -> i32 {
    var next fn() -> i32
    if isNil(next) { return 4 }
    return next()
}
```

### errors.frozen

Writing through a pointer that was never set is a runtime error.

```ev stop cannot write through a pointer to a frozen zero value
module main

type Point struct { X i32 }

fn main() -> i32 {
    var p *mut Point
    p.X = 4
    return p.X
}
```

Why: All such pointers share one zero value, so a write would change it for everyone.

Fix: Point at a variable or a new value first.

```ev run 4
module main

type Point struct { X i32 }

fn main() -> i32 {
    var point = Point{}
    let p *mut Point = &mut point
    p.X = 4
    return p.X
}
```

### errors.map-entry

Setting a field of a map entry that doesn't exist is a runtime error.

```ev stop cannot set a field of a missing map entry
module main

type Point struct { X i32 }

fn main() -> i32 {
    let points = make(map[text]Point)
    points["a"].X = 4
    return 0
}
```

Why: The entry has no record to change.

Fix: Store a whole record first.

```ev run 4
module main

type Point struct { X i32 }

fn main() -> i32 {
    let points = make(map[text]Point)
    points["a"] = Point{}
    points["a"].X = 4
    return points["a"].X
}
```

### errors.depth

At most 262,144 calls can be active at once. One more is the runtime error `call depth exceeded`.

```ev run 200000
module main

fn down(n i32) -> i32 {
    if n == 0 { return 0 }
    return down(n - 1) + 1
}

fn main() -> i32 {
    return down(200000)
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9330CallDepth

### errors.memory

A program has one heap budget for records, text, slices and maps together. An allocation that exceeds the budget stops the program with `runtime: out of memory` and exit status 2. The default is half the computer’s physical memory, up to 32 GiB. Set `EV_MEMORY_LIMIT` to a positive byte count, or use a binary suffix such as `512MiB`. The largest supported budget is 32 GiB.

```ev run 1000
module main

fn main() -> i32 {
    return i32(len(make([]i64, 1000)))
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9330MemoryLimit

### exceptions.uncaught

An exception that nothing catches ends the program with exit status 2. The message names its type, where it was thrown and the active functions.

```ev stop uncaught exception main.Failed at main.ev:64-79
module main

type Failed struct { Code i32 }

fn work() { throw Failed{Code: 4} }

fn main() -> i32 {
    work()
    return 0
}
```

Why: No function said what to do with the failure.

Fix: Catch it in `main`, or before.

```ev run 4
module main

type Failed struct { Code i32 }

fn work() { throw Failed{Code: 4} }

fn main() -> i32 {
    try { work() } catch failure Failed { return failure.Code }
    return 0
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9330UncaughtException

### exceptions.cleanup

Unlike a runtime error, an uncaught exception runs the `finally` blocks and deferred calls on its way out. An exception thrown there is listed after the first as a secondary exception.

Tests: accept languageSpec/m88_language_spec_test.ev:TestM93Case9330UncaughtCleanup

Nothing to reject: This is an order of events, not a restriction.

### tests.found

`ev test` runs each top-level function whose name starts with `Test` and goes on after it, in files whose name ends in `_test.ev`. A folder is searched with the folders inside it.

Tests: accept languageSpec/m88_language_spec_test.ev:TestM93Case9390Discovery

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9390DiscoveryRefused

### tests.signature

A test function takes no parameters and returns nothing.

Tests: accept languageSpec/m88_language_spec_test.ev:TestM93Case9390Signature

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9390SignatureRefused

### tests.failure

A test fails when an assertion fails, at a runtime error, or when nothing catches an exception. The rest of that test is skipped, the other tests still run, and `ev test` ends with exit status 1.

Tests: accept languageSpec/m88_language_spec_test.ev:TestM93Case9390Passing

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9390Failing

### tests.import

`ev test` finds tests only in files that import `std.test`. Elsewhere a name that starts with `Test` has no special meaning. A `_test.ev` file that has such a function but no `use std.test` isn't an error, but `ev test` reports that it skipped it, with a line such as `SKIP own_test.ev: no use std.test`.

Tests: accept languageSpec/m88_language_spec_test.ev:TestM93Case9390ImportNeeded

```ev run 4
module main

fn TestValue(value i32) -> i32 { return value }

fn main() -> i32 {
    return TestValue(4)
}
```

Nothing to reject: A file without the import is an ordinary file.
