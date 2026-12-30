# 11 · Errors and cleanup

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 11`. A failing rule records a
difference between the contract and the compiler. Runtime errors, which no
program can catch, are in chapter 14.

### results.construct

`Result<T, E>` holds a value of type `T` or a problem of type `E`. `Ok(value)` and `Err(problem)` make one, with exactly one value.

```ev reject EV102 line=3
module main

fn read() -> Result<i32, text> { return Ok("a") }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn read() -> Result<i32, text> { return Err(4) }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn read() -> Result<i32, text> { return 4 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn read() -> Result<i32, text> { return Ok(4, 5) }

fn main() -> i32 {
    return 0
}
```

Why: The two sides have their own types, and nothing is converted into a `Result`.

Fix: Wrap a value of the right type in `Ok` or `Err`.

```ev run 4
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Ok(count) { return count }
        Err(_) { return 1 }
        nil { return 2 }
    }
}
```

### results.empty-construct

`Ok()` and `Err()` without a value don't exist.

```ev reject EV102 line=3
module main

fn read() -> Result<i32, text> { return Ok() }

fn main() -> i32 {
    return 0
}
```

Why: Every `Result` carries a value.

Fix: Use `Result<bool, E>` and `Ok(true)` when there is nothing to give back.

```ev run 4
module main

fn save() -> Result<bool, text> { return Ok(true) }

fn main() -> i32 {
    match save() {
        Ok(_) { return 4 }
        default { return 1 }
    }
}
```

### results.context

`Ok` and `Err` need a place that names the whole type, such as a declared variable or the result of a function.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let count = Ok(4)
    return 0
}
```

Why: `Ok(4)` doesn't say what the problem would be.

Fix: Write the type.

```ev run 4
module main

fn main() -> i32 {
    let read Result<i32, text> = Ok(4)
    match read {
        Ok(count) { return count }
        Err(_) { return 1 }
    }
}
```

### results.match

`match` reads a `Result`. It has one `Ok` arm and one `Err` arm, in any order, or a `default`. Each names the value, or uses `_`.

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Ok(count) { return count }
    }
    return 0
}
```

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Err(_) { return 1 }
    }
    return 0
}
```

```ev reject EV102 line=11
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Ok(count) { return count }
        Ok(other) { return other }
        Err(_) { return 1 }
    }
}
```

```ev reject EV102 line=10
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Ok { return 4 }
        Err(_) { return 1 }
    }
}
```

```ev reject EV102 line=11
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(-1) {
        Ok(count) { return count }
        Err(_) { return len(_) }
        nil { return 2 }
    }
}
```

Why: A forgotten problem would go unnoticed.

Fix: Write both arms, with a name where you need the value.

```ev run negative4
module main

use std.cli

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(-1) {
        Err(problem) { cli.Out(problem) }
        Ok(_) { return 1 }
        nil { return 2 }
    }
    return 4
}
```

### results.unset

A `Result` that a function returns may never have been set. A `match` on it also needs a `nil` or `default` arm, as [match.absent](08-records-and-enums.md#matchabsent) says.

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Ok(count) { return count }
        Err(_) { return 1 }
    }
}
```

Why: `var read Result<i32, text>` is neither `Ok` nor `Err`.

Fix: Add a `nil` arm.

```ev run 4
module main

fn read() -> Result<i32, text> {
    var nothing Result<i32, text>
    return nothing
}

fn main() -> i32 {
    match read() {
        Ok(_) { return 1 }
        Err(_) { return 2 }
        nil { return 4 }
    }
}
```

### results.scope

The name in an arm can't be set, and exists only in that arm.

```ev reject EV102 line=10
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Ok(count) { count = 5 }
        default { }
    }
    return 0
}
```

```ev reject EV102 line=13
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(4) {
        Ok(count) { }
        default { }
    }
    return count
}
```

Why: It is a `let` in the block of the arm.

Fix: Set a variable that was declared before the `match`.

```ev run 4
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    var found = 0
    match read(4) {
        Ok(count) { found = count }
        default { }
    }
    return found
}
```

### results.not-the-value

A `Result` can't be used in place of its value.

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    return read(4) + 1
}
```

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    let count i32 = read(4)
    return count
}
```

```ev reject EV102 line=8
module main

type Point struct { X i32 }

fn find() -> Result<Point, text> { return Ok(Point{X: 4}) }

fn main() -> i32 {
    return find().X
}
```

Why: There may be a problem in it.

Fix: Use `match` or `?`.

```ev run 4
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> {
    let count = read(3)?
    return Ok(count + 1)
}

fn main() -> i32 {
    match total() {
        Ok(count) { return count }
        Err(_) { return 1 }
        nil { return 2 }
    }
}
```

### results.not-ignored

A call that gives a `Result` can't stand alone.

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    read(4)
    return 0
}
```

Why: A problem would be lost.

Fix: Use `match` or `?`.

```ev run 4
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    match read(-1) {
        Ok(_) { return 1 }
        default { return 4 }
    }
}
```

### results.copy

`Ok` and `Err` copy a record, so a later change to the original doesn't reach the `Result`.

```ev run 4
module main

type Point struct { X i32 }

fn main() -> i32 {
    var point = Point{X: 4}
    let found Result<Point, text> = Ok(point)
    point.X = 1
    match found {
        Ok(own) { return own.X }
        Err(_) { return 0 }
    }
}
```

Nothing to reject: Storing a record always copies it.

### propagation.result

`let name = value?` takes the value out of an `Ok`. For an `Err`, the function returns that problem at once. The function must return a `Result` with the same type of problem.

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, i32> {
    let count = read(4)?
    return Ok(count)
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn main() -> i32 {
    let count = read(4)?
    return count
}
```

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() {
    let count = read(4)?
}

fn main() -> i32 {
    return 0
}
```

Why: The caller must be able to get the problem.

Fix: Return a `Result` with that type, or handle the problem with `match`.

```ev run 5 negative 4
module main

use std.cli

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn name(count i32) -> Result<text, text> {
    let found = read(count)?
    return Ok($"${found} ")
}

fn show(count i32) {
    match name(count) {
        Ok(word) { cli.Out(word) }
        Err(problem) { cli.Out(problem + " ") }
        nil { }
    }
}

fn main() -> i32 {
    show(5)
    show(-5)
    return 4
}
```

### propagation.pair

`?` also works on a call that gives `(T, bool)`. For `false`, the function returns both results at once. It must have exactly the same results.

```ev reject EV102 line=6
module main

fn read(count i32) -> (i32, bool) { return count, count > 0 }

fn name() -> (text, bool) {
    let count = read(4)?
    return "a", true
}

fn main() -> i32 {
    return 0
}
```

Why: Both results are passed on as they are.

Fix: Take both results, and return your own.

```ev run 35
module main

fn read(count i32) -> (i32, bool) { return count, count > 0 }

fn next(count i32) -> (i32, bool) {
    let found = read(count)?
    return found + 1, true
}

fn main() -> i32 {
    let four, ok = next(3)
    let none, found = next(-5)
    if !ok || found { return 0 }
    return four * 10 + none
}
```

### propagation.place

`?` stands only at the end of the value of a `let` or `var` with one name.

```ev reject EV102 line=8
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> { return read(4)? }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> {
    let count = read(4)? + 1
    return Ok(count)
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=10
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> {
    var count = 0
    count = read(4)?
    return Ok(count)
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=9
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> {
    read(4)?
    return Ok(1)
}

fn main() -> i32 {
    return 0
}
```

Why: Every place where a function can end early is a line of its own.

Fix: Give the value a name first.

```ev run 4
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> {
    var count = read(2)?
    let more = read(count)?
    count += more
    return Ok(count)
}

fn main() -> i32 {
    match total() {
        Ok(count) { return count }
        Err(_) { return 1 }
        nil { return 2 }
    }
}
```

### propagation.function-literal

In a function literal, `?` leaves the literal, not the function around it.

```ev reject EV102 line=10
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> {
    let next = fn() -> i32 {
        let count = read(4)?
        return count
    }
    return Ok(next())
}

fn main() -> i32 {
    return 0
}
```

Why: The literal has results of its own.

Fix: Give the literal a `Result`.

```ev run 4
module main

fn read(count i32) -> Result<i32, text> {
    if count < 0 { return Err("negative") }
    return Ok(count)
}

fn total() -> Result<i32, text> {
    let next = fn() -> Result<i32, text> {
        let count = read(3)?
        return Ok(count + 1)
    }
    return next()
}

fn main() -> i32 {
    match total() {
        Ok(count) { return count }
        Err(_) { return 1 }
        nil { return 2 }
    }
}
```

### throw.value

`throw value` leaves the function with an exception. The value is a record or an enum.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    throw 4
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    throw "failed"
}
```

```ev reject EV102 line=6
module main

type Code i32

fn main() -> i32 {
    throw Code(4)
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    throw []i32{4}
}
```

Why: A `catch` finds the exception by its type, so the type must have a meaning of its own.

Fix: Declare a record or an enum for it.

```ev run 14
module main

type Failed struct { Code i32 }

type Reason enum { Empty Full }

fn check(count i32) -> i32 {
    if count == 0 { throw Reason.Empty }
    throw Failed{Code: count}
}

fn code(count i32) -> i32 {
    try {
        return check(count)
    } catch reason Reason {
        if reason == Reason.Empty { return 1 }
        return 2
    } catch failed Failed {
        return failed.Code
    }
}

fn main() -> i32 {
    return code(0) * 10 + code(4)
}
```

### throw.same-line

The value starts on the same line as `throw`.

```ev reject EV102 line=6
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    throw
    Failed{Code: 4}
}
```

Why: `throw` alone means something else: [throw.again](#throwagain).

Fix: Join the lines.

```ev run 4
module main

type Failed struct { Code i32 }

fn stop() {
    throw Failed{
        Code: 4
    }
}

fn main() -> i32 {
    try { stop() } catch failed Failed { return failed.Code }
    return 0
}
```

### throw.again

`throw` without a value works only in a `catch`. It passes the same exception on.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    throw
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    try { } finally { throw }
    return 0
}
```

```ev reject EV102 line=9
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        throw Failed{Code: 1}
    } catch failed Failed {
        let again = fn() { throw }
        again()
    }
    return 0
}
```

Why: There is no exception to pass on.

Fix: Throw a value.

```ev run a4
module main

use std.cli

type Failed struct { Code i32 }

fn stop() {
    try {
        throw Failed{Code: 4}
    } catch failed Failed {
        cli.Out("a")
        throw
    }
}

fn main() -> i32 {
    try { stop() } catch failed Failed { return failed.Code }
    return 0
}
```

### throw.copy

`throw` copies the record. A later change to the original doesn't reach the `catch`.

```ev run 4
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    var failed = Failed{Code: 4}
    try {
        throw failed
    } catch caught Failed {
        failed.Code = 1
        return caught.Code
    }
}
```

Nothing to reject: Storing a record always copies it.

### catch.type

`catch name Type` handles exceptions of exactly that type, also under another name for it. The first `catch` that fits is used. An exception that none handles goes on to the caller.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    try { } catch failed i32 { }
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    try { } catch failed Missing { }
    return 0
}
```

```ev reject EV101 line=6
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try { } catch failed { }
    return 0
}
```

```ev reject EV102 line=10
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        throw Failed{Code: 1}
    } catch a Failed {
        return 1
    } catch b Failed {
        return 2
    }
}
```

Why: Only records and enums can be thrown, and a second `catch` of one type could never run.

Fix: Name a record or an enum, once.

```ev run 4
module main

type Failed struct { Code i32 }

type Other struct { Code i32 }

alias type Problem = Other

fn stop() { throw Other{Code: 4} }

fn code() -> i32 {
    try {
        stop()
    } catch failed Failed {
        return 1
    }
    return 2
}

fn main() -> i32 {
    try {
        return code()
    } catch failed Problem {
        return failed.Code
    }
}
```

### catch.any

`catch _` handles every exception. It comes last.

```ev reject EV102 line=10
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        throw Failed{Code: 1}
    } catch _ {
        return 1
    } catch failed Failed {
        return 2
    }
}
```

```ev reject EV101 line=6
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try { } catch _ Failed { }
    return 0
}
```

Why: Nothing would be left for a `catch` after it.

Fix: Move it to the end.

```ev run 4
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        throw Failed{Code: 1}
    } catch _ {
        return 4
    }
}
```

### catch.runtime-error

No `catch` handles a runtime error or an expired deadline.

```ev stop division by zero
module main

fn main() -> i32 {
    var count i32 = 0
    try {
        return 1 / count
    } catch _ {
        return 4
    }
}
```

Why: The program is wrong, and can't go on safely.

Fix: Check before.

```ev run 4
module main

type Failed struct { Code i32 }

fn divide(a i32, b i32) -> i32 {
    if b == 0 { throw Failed{Code: 4} }
    return a / b
}

fn main() -> i32 {
    try { return divide(1, 0) } catch failed Failed { return failed.Code }
}
```

### catch.name

The name of the exception can't be changed, and exists only in its `catch`.

```ev reject EV102 line=9
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        throw Failed{Code: 1}
    } catch failed Failed {
        failed.Code = 4
    }
    return 0
}
```

```ev reject EV102 line=7
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try { } catch failed Failed { }
    return failed.Code
}
```

Why: It is a `let` in the block of the `catch`.

Fix: Copy it into a `var`.

```ev run 4
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        throw Failed{Code: 1}
    } catch failed Failed {
        var own = failed
        own.Code += 3
        return own.Code
    }
}
```

### catch.inside

An exception that is thrown in a `catch` isn't handled by the same `try`.

```ev run 4
module main

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        try {
            throw Failed{Code: 1}
        } catch failed Failed {
            throw Failed{Code: 4}
        } catch _ {
            return 9
        }
    } catch failed Failed {
        return failed.Code
    }
}
```

Nothing to reject: It goes on to the next `try` around it.

### try.clauses

`try { ... }` is followed by at least one `catch` or a `finally`. `finally` comes last, once.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    try { return 4 }
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    catch _ { return 1 }
    return 4
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    try { } finally { } catch _ { }
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    try { } finally { } finally { }
    return 0
}
```

Why: Without one of them, `try` changes nothing.

Fix: Add what should happen, in this order.

```ev run ab4
module main

use std.cli

type Failed struct { Code i32 }

fn main() -> i32 {
    try {
        throw Failed{Code: 1}
    } catch _ {
        cli.Out("a")
    } finally {
        cli.Out("b")
    }
    return 4
}
```

### try.every-path

A `try` counts as ending the function only when its block and every `catch` do. [returns.every-path](06-statements.md#returnsevery-path) applies.

```ev reject EV102 line=5
module main

fn read() -> i32 {
    try { return 4 } catch _ { }
}

fn main() -> i32 {
    return read()
}
```

Why: After the `catch`, the function would end without its result.

Fix: Return from the `catch`, or after it.

```ev run 4
module main

fn read() -> i32 {
    try { return 4 } catch _ { return 1 }
}

fn main() -> i32 {
    return read()
}
```

### finally.always

`finally` runs whenever its `try` is left: at the end, with `return`, `break` or `continue`, or with an exception.

```ev run bbcda4
module main

use std.cli

fn say(word text) { cli.Out(word) }

type Failed struct { Code i32 }

fn leave() -> i32 {
    try { return 4 } finally { say("a") }
}

fn main() -> i32 {
    for var at = 0; at < 3; at++ {
        try {
            if at == 0 { continue }
            break
        } finally {
            say("b")
        }
    }
    try {
        try { throw Failed{Code: 1} } finally { say("c") }
    } catch _ {
        say("d")
    }
    return leave()
}
```

Nothing to reject: There is no way to leave a `try` that skips it, except a runtime error.

### finally.no-exit

A `finally` can't `return`, and can't `break` or `continue` a loop around it.

```ev reject EV102 line=7
module main

fn main() -> i32 {
    try {
        return 1
    } finally {
        return 2
    }
}
```

```ev reject EV102 line=8
module main

fn main() -> i32 {
    for {
        try {
            return 1
        } finally {
            break
        }
    }
    return 0
}
```

Why: It would hide the result or the exception that is on its way.

Fix: Set a variable, and decide after the `try`.

```ev run 4
module main

fn main() -> i32 {
    var count = 0
    try {
        count = 1
    } finally {
        for {
            count = 4
            break
        }
    }
    return count
}
```

### finally.result

A `return` in the `try` calculates its value before the `finally` runs. An exception from the `finally` takes its place.

```ev run 45
module main

type Failed struct { Code i32 }

fn read() -> i32 {
    var count = 4
    try { return count } finally { count = 9 }
}

fn fail() -> i32 {
    try { return 1 } finally { throw Failed{Code: 5} }
}

fn main() -> i32 {
    try { return read() * 10 + fail() } catch failed Failed { return read() * 10 + failed.Code }
}
```

Nothing to reject: It is the order in which the statements stand.

### defer.call

`defer f(...)` saves a call until the function ends. The function that is called has no result.

```ev reject EV102 line=6
module main

fn four() -> i32 { return 4 }

fn main() -> i32 {
    defer four()
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    defer 4
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    defer { }
    return 0
}
```

Why: Nobody could use the result, and only a call can be saved.

Fix: Defer a function without a result.

```ev run ba4
module main

use std.cli

fn say(word text) { cli.Out(word) }

fn work() -> i32 {
    defer say("a")
    say("b")
    return 4
}

fn main() -> i32 {
    return work()
}
```

### defer.arguments

The function and its arguments are calculated at the `defer`, not at the end.

```ev run ba4
module main

use std.cli

fn say(word text) { cli.Out(word) }

fn work() {
    var word = "a"
    defer say(word)
    word = "b"
    say(word)
}

fn main() -> i32 {
    work()
    return 4
}
```

Nothing to reject: It is the usual order of a call.

### defer.order

Saved calls run in the opposite order, after every `finally`. A `defer` that wasn't reached saves nothing, and one in a loop saves a call in every round.

```ev run 1032214
module main

use std.cli

fn say(word text) { cli.Out(word) }

fn work(short bool) {
    defer say("1")
    if short { return }
    for var at = 0; at < 2; at++ { defer say("2") }
    try { defer say("3") } finally { say("0") }
}

fn main() -> i32 {
    work(true)
    work(false)
    return 4
}
```

Nothing to reject: What was opened last is closed first.

### defer.exception

Saved calls also run when an exception leaves the function. An exception from a saved call goes on to the caller.

```ev run ab4
module main

use std.cli

fn say(word text) { cli.Out(word) }

type Failed struct { Code i32 }

fn stop() {
    defer say("a")
    throw Failed{Code: 1}
}

fn late() { throw Failed{Code: 4} }

fn work() { defer late() }

fn main() -> i32 {
    try { stop() } catch _ { say("b") }
    try { work() } catch failed Failed { return failed.Code }
    return 0
}
```

Nothing to reject: [exceptions.cleanup](14-running-a-program.md#exceptionscleanup) covers an exception that nobody catches.

### cleanup.names

`try`, `catch`, `finally`, `throw` and `defer` are ordinary names everywhere else.

```ev run 4
module main

fn defer(count i32) -> i32 { return count }

fn main() -> i32 {
    let try = 1
    let catch = 1
    let finally = 1
    return try + catch + finally + (defer(1))
}
```

Nothing to reject: Only the forms in this chapter give them a meaning.
