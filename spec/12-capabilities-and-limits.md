# 12 · Capabilities and limits

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 12`. A failing rule records a
difference between the contract and the compiler.

### annotations.known

An annotation starts with `@` and stands before a declaration. Only the ones in this chapter exist.

```ev reject EV101 line=3
module main

@fast
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return four()
}
```

Why: An unknown annotation would do nothing without a warning.

Fix: Remove it.

```ev run 4
module main

@trace_root
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return four()
}
```

### annotations.trace-root

`@trace_root` marks a function, or every function of a group, for tracing. It has no arguments and stands there once.

```ev reject EV102 line=3
module main

@trace_root("a")
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return four()
}
```

```ev reject EV102 line=4
module main

@trace_root
@trace_root
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return four()
}
```

```ev reject EV102 line=3
module main

@trace_root
type Point struct { X i32 }

fn main() -> i32 {
    return 0
}
```

Why: Only functions run.

Fix: Write it once, before a function or a group.

```ev run 4
module main

@trace_root
@rejected_scopes("filesystem") {
    fn four() -> i32 { return 4 }
}

fn main() -> i32 {
    return four()
}
```

### scopes.group

`@permitted_scopes(...) { ... }` and `@rejected_scopes(...) { ... }` limit what the functions in the braces can do. The names are texts, at least one.

```ev reject EV101 line=3
module main

@rejected_scopes() {
    fn four() -> i32 { return 4 }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@rejected_scopes("") {
    fn four() -> i32 { return 4 }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@rejected_scopes(memory) {
    fn four() -> i32 { return 4 }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=4
module main

@rejected_scopes("memory")
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=4
module main

@rejected_scopes("memory") {
    type Point struct { X i32 }
}

fn main() -> i32 {
    return 0
}
```

Why: The list is read when the program is checked, and only functions do anything.

Fix: Write the names in quotes, and the functions in braces.

```ev run 4
module main

@permitted_scopes("memory")
@rejected_scopes("network", "filesystem") {
    fn four() -> i32 { return 4 }
}

fn main() -> i32 {
    return four()
}
```

### scopes.permitted

Functions in a `@permitted_scopes` group can reach only the scopes on the list. A name such as `memory` includes `memory.allocate`.

```ev reject EV106 line=6
module main

use std.fs

@permitted_scopes("memory") {
    fn clean() { fs.Remove("a") }
}

fn main() -> i32 {
    return 0
}
```

Why: Deleting a file belongs to `filesystem`.

Fix: Add the scope, or move the call out of the group.

```ev run 4
module main

@permitted_scopes("memory") {
    fn four() -> i32 { return i32(len([]i32{1, 2, 3, 4})) }
}

fn main() -> i32 {
    return four()
}
```

### scopes.rejected

Functions in a `@rejected_scopes` group can't reach the scopes on the list. This counts more than `@permitted_scopes`.

```ev reject EV106 line=5
module main

@permitted_scopes("memory")
@rejected_scopes("memory.allocate") {
    fn items() -> []i32 { return []i32{1} }
}

fn main() -> i32 {
    return 0
}
```

Why: A new slice takes memory.

Fix: Pass the slice in, or allow the scope.

```ev run 4
module main

@permitted_scopes("memory")
@rejected_scopes("memory.allocate") {
    fn first(items []i32) -> i32 { return items[0] }
}

fn main() -> i32 {
    return first([]i32{4})
}
```

### scopes.through-calls

The limit also holds for everything that the functions call. They are checked even when nobody calls them.

```ev reject EV106 line=5
module main

use std.fs

fn clean() { fs.Remove("a") }

@rejected_scopes("filesystem") {
    fn work() { clean() }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV106 line=4
module main

@rejected_scopes("filesystem") {
    fn work(run fn() -> i32) -> i32 { return run() }
}

fn main() -> i32 {
    return 0
}
```

Why: A helper would be a way around the limit, and nobody knows what an unknown function does.

Fix: Call only functions that keep to the limit.

```ev run 4
module main

use std.fs

fn clean() { fs.Remove("a") }

fn four() -> i32 { return 4 }

@rejected_scopes("filesystem") {
    fn work() -> i32 { return four() }
}

fn main() -> i32 {
    if false { clean() }
    return work()
}
```

### scopes.local-module

Scope checks follow the resolved module. A local module named `path` or `store` can supply a pure function in a memory-only scope group.

Tests: accept moduleRules/m93_module_rules_test.ev:TestM95LocalModuleScopes

Nothing to reject: The existing scope restrictions on standard-library calls are exercised by `scopes.through-calls`.

### scopes.no-nesting

A group can't stand in another group.

```ev reject EV101 line=4
module main

@rejected_scopes("memory") {
    @permitted_scopes("memory") {
        fn four() -> i32 { return 4 }
    }
}

fn main() -> i32 {
    return 0
}
```

Why: The inner group could loosen the outer one.

Fix: Write two groups side by side.

```ev run 45
module main

@rejected_scopes("memory") {
    fn four() -> i32 { return 4 }
}

@permitted_scopes("memory") {
    fn five() -> i32 { return 5 }
}

fn main() -> i32 {
    return four() * 10 + five()
}
```

### scopes.exceptions

`throw` and `defer` need `memory.allocate`. An exception that can leave the function needs `diagnostics.emit`.

```ev reject EV106 line=6
module main

type Failed struct { Code i32 }

@rejected_scopes("diagnostics.emit") {
    fn stop() { throw Failed{Code: 1} }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV106 line=7
module main

type Failed struct { Code i32 }

@rejected_scopes("memory.allocate") {
    fn stop() -> i32 {
        try { throw Failed{Code: 1} } catch _ { return 4 }
    }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV106 line=6
module main

fn done() { }

@rejected_scopes("memory.allocate") {
    fn work() { defer done() }
}

fn main() -> i32 {
    return 0
}
```

Why: The value is stored, and an exception that nobody catches is printed.

Fix: Catch the exception in the function, and allow the memory.

```ev run 4
module main

type Failed struct { Code i32 }

@rejected_scopes("diagnostics.emit") {
    fn stop() -> i32 {
        try { throw Failed{Code: 4} } catch failed Failed { return failed.Code }
    }
}

fn main() -> i32 {
    return stop()
}
```

### scopes.unknown-name

A name in a scope group must be a scope that exists, either one of the language or one that the program defines.

```ev reject EV106 line=3
module main

@rejected_scopes("filesytem") {
    fn work() -> i32 { return 4 }
}

fn main() -> i32 {
    return work()
}
```

Why: A misspelled name would leave the group without its protection.

Fix: Correct the name.

```ev run 4
module main

@rejected_scopes("filesystem") {
    fn work() -> i32 { return 4 }
}

fn main() -> i32 {
    return work()
}
```

A scope that the program defines in an enum that extends `authority.Scope` is known too, and so is the part of a name before a dot.

```ev run 4
module main

use std.authority

type AppScope enum<authority.Scope> {
    Audit: "app.audit"
}

@rejected_scopes("app.audit", "memory") {
    fn work() -> i32 { return 4 }
}

fn main() -> i32 {
    return work()
}
```

### scopes.output

Writing to the terminal needs no scope.

```ev run hi 4
module main

use std.cli

@permitted_scopes("memory") {
    fn work() { cli.Out("hi ") }
}

fn main() -> i32 {
    work()
    return 4
}
```

Nothing to reject: No group refuses it.

### complexity.constant

Functions in `@complexity("constant") { ... }` have no loop. There is also `"linear"`, and nothing else.

```ev reject EV107 line=4
module main

@complexity("constant") {
    fn work(count i32) -> i32 {
        for var at = 0; at < 3; at++ { }
        return count
    }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@complexity("quadratic") {
    fn four() -> i32 { return 4 }
}

fn main() -> i32 {
    return 0
}
```

Why: A loop can run any number of times.

Fix: Use `"linear"`, or write the steps out.

```ev run 4
module main

@complexity("constant") {
    fn next(count i32) -> i32 { return count + 1 }
}

fn main() -> i32 {
    return next(3)
}
```

### complexity.linear

Functions in `@complexity("linear") { ... }` have loops, but no loop inside a loop.

```ev reject EV107 line=4
module main

@complexity("linear") {
    fn work(count i32) -> i32 {
        for var a i32 = 0; a < count; a++ {
            for var b i32 = 0; b < count; b++ { }
        }
        return count
    }
}

fn main() -> i32 {
    return 0
}
```

Why: The rounds would multiply.

Fix: Put the loops one after the other, or remove the annotation.

```ev run 4
module main

@complexity("linear") {
    fn sum(count i32) -> i32 {
        var total i32 = 0
        for var a i32 = 0; a < count; a++ { total++ }
        for var b i32 = 0; b < count; b++ { total++ }
        return total
    }
}

fn main() -> i32 {
    return sum(2)
}
```

### complexity.calls

These functions can call only functions with the same limit or a stricter one. They can't call themselves or an unknown function.

```ev reject EV107 line=6
module main

fn four() -> i32 { return 4 }

@complexity("linear") {
    fn work() -> i32 { return four() }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV107 line=8
module main

@complexity("linear") {
    fn four() -> i32 { return 4 }
}

@complexity("constant") {
    fn work() -> i32 { return four() }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV107 line=6
module main

@complexity("linear") {
    fn down(count i32) -> i32 {
        if count == 0 { return 0 }
        return down(count - 1)
    }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV107 line=4
module main

@complexity("linear") {
    fn work(run fn() -> i32) -> i32 { return run() }
}

fn main() -> i32 {
    return 0
}
```

Why: The limit says nothing if the work happens in another function.

Fix: Give the function that is called a limit too.

```ev run 4
module main

@complexity("constant") {
    fn four() -> i32 { return 4 }
}

@complexity("linear") {
    fn work() -> i32 { return four() }
}

fn main() -> i32 {
    return work()
}
```

### cost.constant

`@cost_bound("constant", depth: n)` promises that a function takes a limited number of steps for every input. The compiler must be able to prove it.

```ev reject EV102 line=5
module main

@cost_bound("constant", depth: 1)
fn work(count i32) -> i32 {
    for var at i32 = 0; at < count; at++ { }
    return count
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=4
module main

@cost_bound("constant", depth: 1)
fn work(run fn() -> i32) -> i32 { return run() }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=6
module main

@cost_bound("constant", depth: 1)
fn down(count i32) -> i32 {
    if count == 0 { return 0 }
    return down(count - 1)
}

fn main() -> i32 {
    return 0
}
```

Why: The number of rounds or calls depends on the input.

Fix: Remove the loop, or use `"linear"`.

```ev run 4
module main

@cost_bound("constant", depth: 1)
fn next(count i32) -> i32 { return count + 1 }

fn main() -> i32 {
    return next(3)
}
```

### cost.linear

`@cost_bound("linear", size: items, depth: n)` promises that the steps grow no faster than the length of the slice parameter `items`.

```ev reject EV102 line=6
module main

@cost_bound("linear", size: items, depth: 1)
fn work(items []i32) -> i32 {
    var total i32 = 0
    for var a = 0; a < len(items); a++ {
        for var b = 0; b < len(items); b++ { total += items[b] }
    }
    return total
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=4
module main

@cost_bound("linear", size: count, depth: 1)
fn work(count i32) -> i32 { return count }

fn main() -> i32 {
    return 0
}
```

Why: Two loops inside each other take `len(items)` times as many steps, and only a slice has a length.

Fix: Go through the slice once.

```ev run 4
module main

@cost_bound("linear", size: items, depth: 1)
fn sum(items []i32) -> i32 {
    var total i32 = 0
    for var at = 0; at < len(items); at++ { total += items[at] }
    return total
}

fn main() -> i32 {
    return sum([]i32{1, 3})
}
```

### cost.arguments

`depth` is always needed, and is 0 or more. `size` is needed for `"linear"` and not allowed for `"constant"`. A function has one `@cost_bound`.

```ev reject EV101 line=3
module main

@cost_bound("constant")
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@cost_bound("constant", depth: -1)
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@cost_bound("linear", depth: 1)
fn first(items []i32) -> i32 { return items[0] }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@cost_bound("constant", size: items, depth: 1)
fn first(items []i32) -> i32 { return items[0] }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=4
module main

@cost_bound("constant", depth: 1)
@cost_bound("constant", depth: 2)
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

Why: Without them, the promise isn't complete.

Fix: Give both kinds what they need.

```ev run 45
module main

@cost_bound("constant", depth: 0)
fn four() -> i32 { return 4 }

@cost_bound("linear", depth: 0, size: items)
fn first(items []i32) -> i32 { return items[0] }

fn main() -> i32 {
    return four() * 10 + first([]i32{5})
}
```

### cost.depth

`depth` says how many calls deep the compiler follows the work. A deeper call needs a checked summary of its cost, which `ev cost` writes.

```ev reject EV102 line=6
module main

fn next(count i32) -> i32 { return count + 1 }

@cost_bound("constant", depth: 0)
fn work(count i32) -> i32 { return next(count) }

fn main() -> i32 {
    return 0
}
```

Why: The work of `next` isn't included in the proof.

Fix: Raise `depth`, or give the compiler the summary.

```ev run 4
module main

fn next(count i32) -> i32 { return count + 1 }

@cost_bound("constant", depth: 1)
fn work(count i32) -> i32 { return next(count) }

fn main() -> i32 {
    return work(3)
}
```

Tests: accept composedCost/m23_cost_test.ev:TestCostSummariesAndAdvisory

### deadlines.duration

`@deadline(milliseconds: n)` gives each call of a function a limited time. `milliseconds` comes first and is more than 0. A function has one deadline.

```ev reject EV101 line=3
module main

@deadline()
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@deadline(milliseconds: 0)
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=4
module main

@deadline(milliseconds: 20)
@deadline(milliseconds: 30)
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@deadline(milliseconds: 20) {
    fn four() -> i32 { return 4 }
}

fn main() -> i32 {
    return 0
}
```

Why: A call without time could never finish.

Fix: Write one positive number, before one function.

```ev run 4
module main

@deadline(milliseconds: 5000)
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return four()
}
```

### deadlines.expired

When the time is over, the program stops. No `catch` can handle it.

```ev stop DeadlineExceeded
module main

@deadline(milliseconds: 20)
fn wait() -> i32 {
    for { }
    return 1
}

fn main() -> i32 {
    try { return wait() } catch _ { return 4 }
}
```

Why: The function had no other plan.

Fix: Name a `handler`.

```ev run 4
module main

@deadline(milliseconds: 20, handler: late)
fn wait() -> i32 {
    for { }
    return 1
}

fn late() -> i32 { return 4 }

fn main() -> i32 {
    return wait()
}
```

### deadlines.handler

`handler: name` names a function of the same module that gives the result when the time is over. It has no parameters, and the same results.

```ev reject EV102 line=4
module main

@deadline(milliseconds: 20, handler: late)
fn four() -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=4
module main

@deadline(milliseconds: 20, handler: late)
fn four() -> i32 { return 4 }

fn late(count i32) -> i32 { return count }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=4
module main

@deadline(milliseconds: 20, handler: late)
fn four() -> i32 { return 4 }

fn late() -> text { return "a" }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

@deadline(handler: late, milliseconds: 20)
fn four() -> i32 { return 4 }

fn late() -> i32 { return 1 }

fn main() -> i32 {
    return 0
}
```

Why: Its result takes the place of the function's own.

Fix: Give it the same results and no parameters.

```ev run 4
module main

@deadline(milliseconds: 20, handler: late)
fn wait() -> (i32, bool) {
    for { }
    return 1, true
}

fn late() -> (i32, bool) { return 4, false }

fn main() -> i32 {
    let count, ok = wait()
    if ok { return 0 }
    return count
}
```

### deadlines.nested

When functions with deadlines call each other, the one that ends first counts. Its own handler gives the result, and the function it belongs to ends.

```ev run 45
module main

@deadline(milliseconds: 5000, handler: nine)
fn long() -> i32 { return short() * 10 }

@deadline(milliseconds: 20, handler: four)
fn short() -> i32 {
    for { }
    return 1
}

fn nine() -> i32 { return 9 }

fn four() -> i32 { return 4 }

@deadline(milliseconds: 20, handler: five)
fn outer() -> i32 { return inner() * 10 }

@deadline(milliseconds: 5000, handler: nine)
fn inner() -> i32 {
    for { }
    return 1
}

fn five() -> i32 { return 5 }

fn main() -> i32 {
    return long() + outer()
}
```

Nothing to reject: Any function with a deadline can call another one.

### deadlines.cleanup

`finally` and saved calls still run when the time is over, each once. The compiler must be able to prove that they end.

```ev reject EV102 line=7
module main

@deadline(milliseconds: 20)
fn work(count i32) {
    try {
        for { }
    } finally {
        for var at i32 = 0; at < count; at++ { }
    }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=7
module main

fn done() { }

@deadline(milliseconds: 20)
fn work(count i32) {
    for var at i32 = 0; at < count; at++ { defer done() }
}

fn main() -> i32 {
    return 0
}
```

Why: Cleanup without a limit would undo the deadline.

Fix: Do a fixed amount of cleanup.

```ev run 4
module main

@deadline(milliseconds: 20, handler: late)
fn work(items mut []i32) {
    try {
        for { }
    } catch _ {
        items[0] = 9
    } finally {
        items[0] += 4
    }
}

fn late() { }

fn main() -> i32 {
    let items = []i32{0}
    work(mut items)
    return items[0]
}
```

### requires.capability

`@requires(Scope.Name, parameter)` lets a function start only with a permission in that parameter. The first part is a name from an enum that extends `authority.Scope`, and the second a parameter of type `authority.Capability`.

```ev reject EV102 line=6
module main

use std.authority
use std.trace

@requires(trace.SystemScope.Store, other)
fn guarded(grant authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

use std.trace

@requires(trace.SystemScope.Store, grant)
fn guarded(grant i32) -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=7
module main

use std.authority

type Color enum { Red Blue }

@requires(Color.Red, grant)
fn guarded(grant authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

use std.authority

@requires("store", grant)
fn guarded(grant authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=6
module main

use std.authority
use std.trace

@requires(trace.SystemScope.Store, grant) {
    fn guarded(grant authority.Capability) -> i32 { return 4 }
}

fn main() -> i32 {
    return 0
}
```

Why: Only a `Capability` can show that the permission was given.

Fix: Name a scope, and the parameter that carries it.

```ev run 5
module main

use std.authority
use std.trace

@requires(trace.SystemScope.Store, grant)
fn guarded(grant authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    let grant, given = authority.Request(trace.SystemScope.Store)
    if given { return guarded(grant) }
    return 5
}
```

### requires.several

A function can have several `@requires`. All of them must hold, and each stands there once.

```ev reject EV102 line=7
module main

use std.authority
use std.trace

@requires(trace.SystemScope.Store, grant)
@requires(trace.SystemScope.Store, grant)
fn guarded(grant authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    return 0
}
```

Why: The second one adds nothing.

Fix: Remove it.

```ev run 5
module main

use std.authority
use std.trace

type Reports enum<authority.Scope> { Read: "reports.read" }

@requires(Reports.Read, read)
@requires(trace.SystemScope.Store, store)
fn guarded(read authority.Capability, store authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    let read, first = authority.Request(Reports.Read)
    let store, second = authority.Request(trace.SystemScope.Store)
    if first && second { return guarded(read, store) }
    return 5
}
```

### requires.at-the-call

The permission is checked at every call, after the arguments are calculated and before the function starts. Without it, the program stops.

```ev stop authorization denied entering guarded requiring scope store
module main

use std.authority
use std.trace

@requires(trace.SystemScope.Store, grant)
fn guarded(grant authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    var grant authority.Capability
    return guarded(grant)
}
```

Why: The parameter holds no permission.

Fix: Ask with `authority.Request`, and check that it was given.

```ev run 5
module main

use std.authority
use std.trace

@requires(trace.SystemScope.Store, grant)
fn guarded(grant authority.Capability) -> i32 { return 4 }

fn main() -> i32 {
    let grant, given = authority.Request(trace.SystemScope.Store)
    if !given { return 5 }
    return guarded(grant)
}
```

Tests: accept functionCapabilities/m25_capability_test.ev:TestCapabilityRequirementsAndEntryGate
