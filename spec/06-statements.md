# 6 · Statements

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 6`. A failing rule records a
difference between the contract and the compiler.

### blocks.nested

Braces group statements into a block. A block can stand alone, and it has no value.

```ev reject EV101 line=6
module main

fn main() -> i32 {
    return 4
}
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let count = { 4 }
    return count
}
```

Why: Each `}` closes one `{`, and a block doesn't give a result.

Fix: Remove the extra brace, and assign inside the block.

```ev run 4
module main

fn main() -> i32 {
    var count = 0
    {
        count = 4
    }
    return count
}
```

### branches.if

`if` runs a block when its condition is true. The condition is a `bool`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    if count { return 1 }
    return 0
}
```

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn read(p ?*Point) -> i32 {
    if p { return 1 }
    return 0
}

fn main() -> i32 {
    return read(nil)
}
```

Why: Numbers, text and pointers don't stand for true or false.

Fix: Compare the value.

```ev run 1
module main

fn main() -> i32 {
    let count = 4
    if count != 0 { return 1 }
    return 0
}
```

### branches.braces

The condition ends where the block starts. The braces can't be left out, and the condition can't contain a declaration.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    if true return 4
    return 0
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    if let count = 4; count > 3 { return count }
    return 0
}
```

Why: Braces show which statements belong to the condition.

Fix: Use braces, and declare the name before.

```ev run 4
module main

fn main() -> i32 {
    let count = 4
    if count > 3 { return count }
    return 0
}
```

### branches.else

`else` runs its block when the condition is false. It follows the block of an `if`, on the same line or the next.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    else { return 1 }
    return 0
}
```

Why: Without an `if` there is no condition.

Fix: Put it after the block of an `if`.

```ev run 4
module main

fn main() -> i32 {
    var count = 0
    if false { count = 1 } else { count = 4 }
    if false { return 0 }
    else { return count }
}
```

### branches.chain

`else if` adds another condition. The first condition that is true chooses the block, and later ones aren't calculated.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 5
    if count == 1 { return 1 } else if count { return 2 }
    return 0
}
```

Why: Each condition is a `bool`.

Fix: Compare the value.

```ev run ab2
module main

use std.cli

fn is(word text, answer bool) -> bool {
    cli.Out(word)
    return answer
}

fn main() -> i32 {
    if is("a", false) { return 1 } else if is("b", true) { return 2 } else if is("c", true) { return 3 } else { return 4 }
}
```

### branches.value

`if` is a statement. It has no value.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let count = if true { 4 } else { 5 }
    return count
}
```

Why: A block doesn't give a result.

Fix: Assign in each block.

```ev run 4
module main

fn main() -> i32 {
    var count = 5
    if true { count = 4 }
    return count
}
```

### returns.every-path

A function with a result must return or throw on every path. An `if` needs an `else` for this, and a `switch` must cover every value.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let count = 4
    if count == 4 { return 1 }
}
```

```ev reject EV102 line=8
module main

fn read(count i32) -> i32 {
    switch count {
        case 1: return 1
        case 2: return 2
    }
}

fn main() -> i32 {
    return read(1)
}
```

Why: The function would end without its result.

Fix: Return after the last branch, or add the missing one.

```ev run 5
module main

type Failed struct { Code i32 }

fn read(count i32) -> i32 {
    switch count {
        case 1: return 4
        default: throw Failed{Code: 1}
    }
}

fn main() -> i32 {
    let count = read(1)
    if count == 4 { return 5 } else { return 6 }
}
```

### returns.after-loop

A function with a result needs a `return` after a loop that a `break` can leave.

```ev reject EV102 line=7
module main

fn wait(stop bool) -> i32 {
    for {
        if stop { break }
    }
}

fn main() -> i32 {
    return wait(true)
}
```

Why: After the `break`, the function goes on behind the loop.

Fix: Return a value there.

```ev run -1
module main

fn wait(stop bool) -> i32 {
    for {
        if stop { break }
    }
    return -1
}

fn main() -> i32 {
    return wait(true)
}
```

### returns.endless-loop

A function needs no `return` after a `for { ... }` that no `break` leaves. A `break` of a loop inside it doesn't count.

```ev run 4
module main

fn count() -> i32 {
    var total = 0
    for {
        for { break }
        total++
        if total == 4 { return total }
    }
}

fn main() -> i32 {
    return count()
}
```

Nothing to reject: It leaves out a requirement.

### loops.endless

`for { ... }` repeats until a `break`, a `return` or an exception.

```ev run 4
module main

fn main() -> i32 {
    var count = 0
    for {
        count++
        if count == 4 { break }
    }
    return count
}
```

Nothing to reject: It has no condition or other part that could be wrong.

### loops.condition

`for condition { ... }` repeats while the condition is true. It is a `bool`, calculated before each round.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count = 4
    for count { count-- }
    return count
}
```

Why: Numbers don't stand for true or false.

Fix: Compare the value.

```ev run 4
module main

fn main() -> i32 {
    var count = 9
    for count > 4 { count-- }
    for count < 0 { count = 7 }
    return count
}
```

### loops.counted

`for start; condition; step { ... }` runs the start once, checks the condition before each round, and runs the step after each round.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    for var at = 0; at; at++ { }
    return 0
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var at = 0
    for ; at < 4; at++ { }
    return at
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    for var at = 0; at < 4; { at++ }
    return 0
}
```

Why: The condition is a `bool`, and the start and the step can't be left out.

Fix: Write all the parts, or use `for condition { ... }`.

```ev run 6
module main

fn main() -> i32 {
    var total = 0
    for var at = 0; at < 4; at++ { total += at }
    return total
}
```

### loops.no-condition

The condition of a counted loop can be left out. The loop then ends only from inside.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    for var at = 0; at++ { break }
    return 0
}
```

Why: Both semicolons stay, so the parts can be told apart.

Fix: Write `for var at = 0; ; at++`.

```ev run 4
module main

fn main() -> i32 {
    var last = 0
    for var at = 0; ; at++ {
        last = at
        if at == 4 { break }
    }
    return last
}
```

### loops.counter

A counter that is declared in the loop uses `var`. The start can also set a variable that exists.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    for let at = 0; at < 4; at++ { }
    return 0
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    for at := 0; at < 4; at++ { }
    return 0
}
```

Why: The step changes the counter.

Fix: Write `for var at = 0; ...`.

```ev run 43
module main

fn main() -> i32 {
    var total = 0
    var at = 9
    for at = 1; at < 3; at++ { total += at }
    for var i = 0; i < 1; i++ { total += 1 }
    return total * 10 + at
}
```

### loops.scope

A counter that is declared in the loop exists only there.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    for var at = 0; at < 4; at++ { }
    return at
}
```

Why: Its block is the loop.

Fix: Declare it before the loop to use it afterwards.

```ev run 4
module main

fn main() -> i32 {
    var at = 0
    for at < 4 { at++ }
    return at
}
```

### loops.several

One assignment can step several counters.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    for var a = 0; a < 4; a++, a++ { }
    return 0
}
```

Why: The step is one statement.

Fix: Write `a, b = a + 1, b - 1`.

```ev run 45
module main

fn main() -> i32 {
    for var a, b = 0, 9; a < b; a, b = a + 1, b - 1 {
        if b - a == 1 { return a * 10 + b }
    }
    return 0
}
```

### loops.forms

`for` has no other form. There is no `while`, and no loop over the elements of a collection.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    while true { }
    return 0
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    let items = []i32{4}
    for item in items { }
    return 0
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    let items = []i32{4}
    for at, item = range items { }
    return 0
}
```

Why: One form is enough to learn and read.

Fix: Count from 0 to `len(items)`.

```ev run 9
module main

fn main() -> i32 {
    let items = []i32{4, 5}
    var total = 0
    for var at = 0; at < len(items); at++ { total += items[at] }
    return total
}
```

### loops.break

`break` leaves the innermost loop. It works only inside a loop.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if true { break }
    return 0
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    outer: for { break outer }
    return 0
}
```

Why: There is no loop to leave, and a loop has no name.

Fix: Use it in a loop. Use `return` or a variable to leave more than one.

```ev run 3
module main

fn main() -> i32 {
    var rounds = 0
    for var at = 0; at < 3; at++ {
        for {
            rounds++
            break
        }
    }
    return rounds
}
```

### loops.continue

`continue` goes on with the next round of the innermost loop. A counted loop runs its step first. It works only inside a loop.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if true { continue }
    return 0
}
```

Why: There is no loop to continue.

Fix: Use it in a loop.

```ev run 6
module main

fn main() -> i32 {
    var total = 0
    for var at = 0; at < 4; at++ {
        if at == 2 { continue }
        total += at
    }
    var left = 3
    for left > 0 {
        left--
        if left == 1 { continue }
        total += left
    }
    return total
}
```

### loops.inside-switch

`break` and `continue` in a `switch` or `match` belong to the loop around it.

```ev run 4
module main

fn main() -> i32 {
    var count i32 = 0
    for {
        switch count {
            case 4: break
            default: count++
        }
    }
    return count
}
```

Nothing to reject: A `switch` arm needs no `break` of its own.

### switch.selector

`switch value` chooses an arm by comparing one value with constants. The value is an integer, `text`, `bool` or an enum without data, and it is calculated once.

```ev reject EV102 line=7
module main

fn main() -> i32 {
    let word = "abc"
    let letters = word[0:1]
    let letter = 'b'
    switch letter {
        case 'a': return 1
        default: return 2
    }
}
```

```ev reject EV102 line=7
module main

type Point struct { X i32 }

fn main() -> i32 {
    let point = Point{X: 1}
    switch point {
        case Point{X: 1}: return 1
        default: return 2
    }
}
```

```ev reject EV102 line=7
module main

type Shape enum { Dot Line(n i32) }

fn main() -> i32 {
    let shape = Shape.Dot
    switch shape {
        case Shape.Dot: return 1
        default: return 2
    }
}
```

Why: The labels must be known when the program is built.

Fix: Use `if` for other types, and `match` for an enum with data.

```ev run a4
module main

use std.cli

fn pick() -> i32 {
    cli.Out("a")
    return 3
}

fn main() -> i32 {
    switch pick() {
        case 1: return 1
        case 2: return 2
        case 3: return 4
        default: return 5
    }
}
```

### switch.first-use

A `switch` counts as the first use of an integer whose type is still open. It becomes an `i32`.

```ev run 4
module main

fn main() -> i32 {
    let count = 2
    switch count {
        case 2: return 4
        default: return 0
    }
}
```

Nothing to reject: The value is an ordinary integer.

### switch.labels

A label is a literal of the same type as the value, or a variant with the name of its enum. Each `case` has one label.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let count i32 = 1
    switch count {
        case "a": return 1
        default: return 2
    }
}
```

```ev reject EV102 line=7
module main

fn main() -> i32 {
    let count i32 = 1
    let one i32 = 1
    switch count {
        case one: return 1
        default: return 2
    }
}
```

```ev reject EV101 line=6
module main

fn main() -> i32 {
    let count i32 = 1
    switch count {
        case 1, 2: return 1
        default: return 2
    }
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let count u8 = 1
    switch count {
        case 300: return 1
        default: return 2
    }
}
```

```ev reject EV102 line=10
module main

type Color enum { Red Blue }

type Paint enum { Red Blue }

fn main() -> i32 {
    let color = Color.Blue
    switch color {
        case Paint.Red: return 1
        default: return 2
    }
}
```

```ev reject EV102 line=8
module main

type Color enum { Red Blue }

fn main() -> i32 {
    let color = Color.Blue
    switch color {
        case Red: return 1
        default: return 2
    }
}
```

Why: Each label must be a constant that the value can equal.

Fix: Write one constant per `case`.

```ev run 654
module main

type Color enum { Red Blue }

fn main() -> i32 {
    let count i32 = -1
    let word = "b"
    var total = 0
    switch count {
        case -1: total += 4
        default: total += 1
    }
    switch word {
        case "a": total += 10
        case "b": total += 50
    }
    switch Color.Blue {
        case Color.Red: total += 100
        default: total += 600
    }
    return total
}
```

### switch.single-arm

Only the chosen arm runs. It ends at the next label and doesn't fall through. An arm can be empty.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let count i32 = 1
    switch count {
        case 1: fallthrough
        default: return 2
    }
    return 0
}
```

Why: Falling through by accident is a common mistake in other languages.

Fix: Repeat the statements, or call a function in both arms.

```ev run 1
module main

fn main() -> i32 {
    let count i32 = 1
    var total = 0
    switch count {
        case 1: total += 1
        case 2: total += 10
        default: total += 100
    }
    switch count {
        case 1:
        default: total += 1000
    }
    return total
}
```

### switch.scope

Each arm is a block of its own.

```ev reject EV102 line=9
module main

fn main() -> i32 {
    let count i32 = 1
    switch count {
        case 1: let found = 4
        default: let found = 5
    }
    return found
}
```

Why: The name ends with its arm.

Fix: Declare a variable before the `switch`.

```ev run 4
module main

fn main() -> i32 {
    let count i32 = 1
    var found = 0
    switch count {
        case 1:
            let more = 4
            found = more
        default:
            let more = 5
            found = more
    }
    return found
}
```

### switch.arms

A `switch` needs at least one `case`, and every statement belongs to an arm.

```ev reject EV101 line=7
module main

fn main() -> i32 {
    var count i32 = 1
    switch count {
        count++
        case 1: return 1
        default: return 2
    }
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var count i32 = 1
    switch count { default: return 2 }
}
```

Why: A statement before the first label would never run.

Fix: Move it into an arm, or before the `switch`.

```ev run 4
module main

fn main() -> i32 {
    var count i32 = 1
    count++
    switch count {
        case 2: return 4
        default: return 0
    }
}
```

### switch.unique

A label appears once. There is at most one `default`, and it comes last.

```ev reject EV102 line=7
module main

fn main() -> i32 {
    let count i32 = 1
    switch count {
        case 1: return 1
        case 1: return 2
        default: return 3
    }
}
```

```ev reject EV102 line=7
module main

fn main() -> i32 {
    let count i32 = 0
    switch count {
        case 0: return 1
        case -0: return 2
        default: return 3
    }
}
```

```ev reject EV102 line=8
module main

type Color enum { Red Blue }

fn main() -> i32 {
    switch Color.Blue {
        case Color.Red: return 1
        case Color.Red: return 2
        default: return 3
    }
}
```

```ev reject EV101 line=8
module main

fn main() -> i32 {
    let count i32 = 1
    switch count {
        case 1: return 1
        default: return 2
        default: return 3
    }
}
```

```ev reject EV101 line=8
module main

fn main() -> i32 {
    let count i32 = 1
    switch count {
        case 1: return 1
        default: return 2
        case 3: return 3
    }
}
```

Why: The second arm could never run.

Fix: Remove one of the two, and put `default` at the end.

```ev run 4
module main

fn main() -> i32 {
    let count i32 = 3
    switch count {
        case 1: return 1
        case 3: return 4
        default: return 2
    }
}
```

### switch.default

For an integer, text or `bool`, `default` can be left out. A value without an arm then does nothing.

```ev run 4
module main

fn main() -> i32 {
    let count i32 = 5
    var total = 4
    switch count {
        case 1: total = 1
        case 2: total = 2
    }
    return total
}
```

Nothing to reject: A function that needs a result is covered by [returns.every-path](#returnsevery-path).

### switch.enum

A `switch` on an enum that surely holds a variant names every variant, or has a `default`.

```ev reject EV102 line=7
module main

type Color enum { Red Blue }

fn main() -> i32 {
    let color = Color.Blue
    switch color {
        case Color.Red: return 1
    }
    return 0
}
```

Why: A forgotten variant would do nothing without a warning.

Fix: Add the variant that the message names, or a `default`.

```ev run 4
module main

type Color enum { Red Blue }

fn main() -> i32 {
    let color = Color.Blue
    switch color {
        case Color.Red: return 1
        case Color.Blue: return 4
    }
}
```

### switch.absent

An enum that may never have been set needs a `default`, or an `isNil` check first. Parameters, fields, elements and variables may be unset.

```ev reject EV102 line=6
module main

type Color enum { Red Blue }

fn code(color Color) -> i32 {
    switch color {
        case Color.Red: return 1
        case Color.Blue: return 2
    }
}

fn main() -> i32 {
    return code(Color.Red)
}
```

Why: An enum that was never set holds none of its variants.

Fix: Add a `default`, or handle `isNil(color)` before.

```ev run 346
module main

type Color enum { Red Blue }

fn code(color Color) -> i32 {
    switch color {
        case Color.Red: return 1
        case Color.Blue: return 2
        default: return 3
    }
}

fn checked(color Color) -> i32 {
    if isNil(color) { return 4 }
    switch color {
        case Color.Red: return 5
        case Color.Blue: return 6
    }
}

fn main() -> i32 {
    var color Color
    return code(color) * 100 + checked(color) * 10 + checked(Color.Blue)
}
```

### statements.unreachable

A statement that can never run is an error, such as one that follows `return`, `throw`, `break` or `continue` in the same block.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    return 1
    return 2
}
```

```ev reject EV102 line=7
module main

type Bad struct { X i32 }

fn main() -> i32 {
    throw Bad{X: 1}
    return 4
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    for {
        break
        var count = 1
        count++
    }
    return 4
}
```

Why: It is left over, or the statement before it is in the wrong place.

Fix: Remove it, or move it up.

```ev run 4
module main

fn main() -> i32 {
    var count = 1
    if count == 2 { return 1 }
    return 4
}
```

### statements.unused-value

A statement that calculates a value and drops it is an error, such as `1 + 2`, `"a"` or a name by itself. A call is the exception: whether dropping its result is an error is [`statements.dropped-result`](#statementsdropped-result). A local that holds a result and is never read is [`names.unused`](04-names-and-bindings.md#namesunused).

```ev reject EV102 line=4
module main

fn main() -> i32 {
    1 + 2
    return 4
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    count
    return count
}
```

Why: The value was meant for something, or the statement does nothing.

Fix: Use the value, or remove the statement.

```ev run 4
module main

fn main() -> i32 {
    let count = 1 + 3
    return count
}
```

### statements.dropped-result

`_ = ` drops the result of a call on purpose, and `_, _ = ` drops two.

Undecided: Is a call whose result is dropped without `_ = `, such as `fs.Close(handle)` or `add(1, 2)`, an error? Today it builds, except for a dropped `Result`, which is refused. M96 counts the places this would change before the maintainer decides.
