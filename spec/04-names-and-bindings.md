# 4 · Names and bindings

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 4`. A failing rule records a
difference between the contract and the compiler.

A binding gives a name to a value. `let` names a value for good, and `var`
declares a variable that can change.

### bindings.let-typed

`let name Type = value` names a value with a declared type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let count i32 = "a"
    return count
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let count i32 = nil
    return count
}
```

Why: The value must fit the declared type.

Fix: Give a value of that type.

```ev run 4
module main

fn main() -> i32 {
    let count i32 = 4
    return count
}
```

### bindings.let-inferred

`let name = value` takes the type from the value.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let word = "a"
    return word
}
```

Why: `word` is a `text`, because its value is one.

Fix: Use the name where its type fits.

```ev run 3
module main

fn main() -> i32 {
    let word = "abc"
    return i32(len(word))
}
```

### bindings.var-typed

`var name Type = value` declares a variable with a declared type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    var count i32 = "a"
    return count
}
```

Why: The value must fit the declared type.

Fix: Give a value of that type.

```ev run 5
module main

fn main() -> i32 {
    var count i32 = 4
    count = 5
    return count
}
```

### bindings.var-inferred

`var name = value` takes the type from the value, and keeps it.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var word = "a"
    word = 4
    return 0
}
```

Why: `word` is a `text` for as long as it exists.

Fix: Assign a value of the same type, or declare another variable.

```ev run 3
module main

fn main() -> i32 {
    var word = "a"
    word = "abc"
    return i32(len(word))
}
```

### bindings.default

With a declared type the value can be left out, for `let` and for `var`. The name then holds the zero of its type: 0, `false`, an empty text, or a record of zeros. An enum holds none of its variants.

```ev run 4
module main

type Point struct { X i32 }

type Color enum { Red Blue }

fn main() -> i32 {
    var count i32
    let word text
    var done bool
    let point Point
    var color Color
    if word != "" || done || color == Color.Red || color == Color.Blue { return 0 }
    return count + point.X + 4
}
```

Nothing to reject: Every type has a zero, so any type can be declared this way.

### bindings.is-nil

`isNil(name)` is true while a value has never been set. It takes one value of any type. A zero that was assigned counts as set.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count i32
    if isNil(count, count) { return 4 }
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if isNil() { return 4 }
    return 0
}
```

Why: It asks about one value.

Fix: Ask about each value separately.

```ev run 4
module main

fn main() -> i32 {
    var count i32
    let before = isNil(count)
    count = 0
    if before && !isNil(count) { return 4 }
    return 0
}
```

### bindings.needs-type

A declaration needs a type or a value.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let count
    return 4
}
```

Why: Nothing says what `count` can hold.

Fix: Write a type or a value.

```ev run 4
module main

fn main() -> i32 {
    let count i32
    return count + 4
}
```

### bindings.inferable

A value gives its type to a name only if it has one of its own. `nil` hasn't, and neither has a call without a result.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let point = nil
    return 0
}
```

```ev reject EV102 line=6
module main

fn work() { }

fn main() -> i32 {
    let result = work()
    return 0
}
```

Why: There is no type to take.

Fix: Declare the type, or call the function as a statement.

```ev run 4
module main

type Point struct { X i32 }

fn work() { }

fn main() -> i32 {
    let point ?*Point = nil
    work()
    if point == nil { return 4 }
    return 0
}
```

### bindings.spelling

The name comes before the type, for a parameter and a field too. `let` or `var` starts the declaration of a value.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let i32 count = 4
    return 4
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    i32 count = 4
    return count
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    count := 4
    return count
}
```

```ev reject EV102 line=3
module main

fn same(i32 value) -> i32 { return value }

fn main() -> i32 {
    return same(4)
}
```

```ev reject EV102 line=3
module main

type Point struct { i32 X }

fn main() -> i32 {
    return 0
}
```

Why: One spelling makes declarations easy to find.

Fix: Write `let count i32 = 4` or `var count = 4`.

```ev run 4
module main

fn main() -> i32 {
    let count i32 = 4
    return count
}
```

### bindings.fixed

A `let` name and a parameter can't be given another value.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    count = 5
    return count
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    count += 1
    return count
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    count++
    return count
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{4}
    items = []i32{5}
    return items[0]
}
```

```ev reject EV102 line=4
module main

fn next(count i32) -> i32 {
    count = count + 1
    return count
}

fn main() -> i32 {
    return next(4)
}
```

Why: A reader can rely on the first value.

Fix: Use `var`, or a new name.

```ev run 5
module main

fn next(count i32) -> i32 { return count + 1 }

fn main() -> i32 {
    var count = 4
    count = next(count)
    return count
}
```

### bindings.contents

`let` fixes the name, not the elements of a slice or map that it names. A fixed array belongs to its name, so its elements are fixed too.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = [2]i32{4, 5}
    items[0] = 6
    return items[0]
}
```

Why: A slice and a map refer to elements that others can share. An array holds its own.

Fix: Declare the array with `var`.

```ev run 678
module main

fn main() -> i32 {
    let items = []i32{4, 5}
    let ages = make(map[text]i32)
    var pair = [2]i32{1, 2}
    items[0] = 6
    ages["a"] = 7
    pair[0] = 8
    return items[0] * 100 + ages["a"] * 10 + pair[0]
}
```

### bindings.several

One declaration can name several values, or all the results of a call. There must be one name for each.

```ev reject EV102 line=6
module main

fn both() -> (i32, i32) { return 4, 5 }

fn main() -> i32 {
    let a = both()
    return a
}
```

```ev reject EV102 line=6
module main

fn both() -> (i32, i32) { return 4, 5 }

fn main() -> i32 {
    let a, b, c = both()
    return a
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    var a, b = 4
    return a
}
```

Why: A result without a name would be lost unnoticed.

Fix: Name each result, and write `_` for one that isn't needed.

```ev run 456
module main

fn both() -> (i32, i32) { return 4, 5 }

fn main() -> i32 {
    let a, b = both()
    var c, d = 6, "x"
    if d != "x" { return 0 }
    return a * 100 + b * 10 + c
}
```

### bindings.ignored

`_` drops a value, in a declaration and in an assignment. It can appear more than once, and it names nothing.

```ev reject EV102 line=7
module main

fn both() -> (i32, i32) { return 4, 5 }

fn main() -> i32 {
    let a, _ = both()
    return _
}
```

Why: The value is gone.

Fix: Give the value a name to use it.

```ev run 5
module main

fn both() -> (i32, i32) { return 4, 5 }

fn main() -> i32 {
    var b = 0
    let _, _ = both()
    _, b = both()
    return b
}
```

### assignments.declared

Assignment changes a variable that exists. It doesn't declare one.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    count = 4
    return count
}
```

Why: A misspelled name would silently become a second variable.

Fix: Declare the name with `var` first.

```ev run 4
module main

fn main() -> i32 {
    var count = 0
    count = 4
    return count
}
```

### assignments.type

The value must fit the type of the variable.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count = 4
    count = "a"
    return count
}
```

Why: A variable keeps the type that it was declared with.

Fix: Convert the value, or use another variable.

```ev run 5
module main

fn main() -> i32 {
    var count = 4
    count = 5
    return count
}
```

### assignments.count

Several targets need as many values, or a call with as many results.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var a = 1
    var b = 2
    a, b = 3
    return a
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var a = 1
    var b = "x"
    a, b = b, a
    return a
}
```

Why: Each target takes the value at its own place, with the type of that target.

Fix: Give one fitting value for each target.

```ev run 45
module main

fn both() -> (i32, i32) { return 4, 5 }

fn main() -> i32 {
    var a = 1
    var b = 2
    a, b = both()
    return a * 10 + b
}
```

### assignments.together

All values are calculated before the first target changes, so two variables can swap.

```ev run 54
module main

fn main() -> i32 {
    var a = 4
    var b = 5
    a, b = b, a
    return a * 10 + b
}
```

Nothing to reject: This is an order of events, not a restriction.

### assignments.order

Values are calculated from left to right, and before the calls and indexes in the targets.

```ev run abcd0
module main

use std.cli

fn step(word text) -> i32 {
    cli.Out(word)
    return 0
}

fn main() -> i32 {
    let items = []i32{1, 2}
    items[step("c")], items[step("d")] = step("a"), step("b")
    return items[0]
}
```

Nothing to reject: This is an order of events, not a restriction.

### assignments.target-order

When one assignment has several targets, an index in a target is worked out before any target changes.

```ev run 90
module main

fn main() -> i32 {
    var at = 0
    var items = []i32{0, 0}
    at, items[at] = 1, 9
    return items[0] * 10 + items[1]
}
```

Nothing to reject: This is an order, not a restriction.

### assignments.statement

An assignment is a statement and has no value. The same goes for `++` and `--`, which come after the name.

```ev reject EV101 line=6
module main

fn main() -> i32 {
    var a = 1
    var b = 2
    a = b = 3
    return a
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var a = 1
    let b = a++
    return b
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var a = 1
    ++a
    return a
}
```

Why: A change inside an expression is easy to miss.

Fix: Write the change on its own line.

```ev run 4
module main

fn main() -> i32 {
    var a = 1
    var b = 2
    b = 3
    a = b
    a++
    return a
}
```

### assignments.add

`count += value` means `count = count + value`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count = 4
    count += "a"
    return count
}
```

Why: The addition needs two values of the same type.

Fix: Convert the value first.

```ev run 7
module main

fn main() -> i32 {
    var count = 4
    count += 3
    return count
}
```

### assignments.subtract

`count -= value` means `count = count - value`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count = 4
    count -= "a"
    return count
}
```

Why: The subtraction needs two values of the same type.

Fix: Convert the value first.

```ev run 1
module main

fn main() -> i32 {
    var count = 4
    count -= 3
    return count
}
```

### assignments.multiply

`count *= value` means `count = count * value`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count = 4
    count *= "a"
    return count
}
```

Why: The multiplication needs two values of the same type.

Fix: Convert the value first.

```ev run 12
module main

fn main() -> i32 {
    var count = 4
    count *= 3
    return count
}
```

### assignments.divide

`count /= value` means `count = count / value`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count = 4
    count /= "a"
    return count
}
```

Why: The division needs two values of the same type.

Fix: Convert the value first.

```ev run 4
module main

fn main() -> i32 {
    var count = 13
    count /= 3
    return count
}
```

### assignments.remainder

`count %= value` means `count = count % value`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count = 4
    count %= "a"
    return count
}
```

Why: The remainder needs two values of the same type.

Fix: Convert the value first.

```ev run 3
module main

fn main() -> i32 {
    var count = 13
    count %= 5
    return count
}
```

### assignments.compound-types

Both sides follow the rules of the operator. `+=` also joins text. No other compound assignment works on text, and none works on `bool`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var word = "a"
    word -= "b"
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var done = true
    done += true
    return 0
}
```

Why: Text can't be subtracted, and `bool` isn't a number.

Fix: Build a new value instead.

```ev run 3
module main

fn main() -> i32 {
    var word = "a"
    word += "bc"
    return i32(len(word))
}
```

### assignments.compound-operators

Only `+`, `-`, `*`, `/` and `%` have a compound form.

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var count = 1
    count <<= 3
    return count
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var count = 7
    count &= 3
    return count
}
```

Why: The bit operators are written out.

Fix: Write `count = count << 3`.

```ev run 8
module main

fn main() -> i32 {
    var count = 1
    count = count << 3
    return count
}
```

### assignments.increment

`count++` adds one to an integer.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var word = "a"
    word++
    return 0
}
```

Why: Only a number has a next value.

Fix: Use it with an integer.

```ev run 5
module main

fn main() -> i32 {
    var count = 4
    count++
    return count
}
```

### assignments.decrement

`count--` subtracts one from an integer.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var word = "a"
    word--
    return 0
}
```

Why: Only a number has a previous value.

Fix: Use it with an integer.

```ev run 3
module main

fn main() -> i32 {
    var count = 4
    count--
    return count
}
```

### assignments.once

A compound assignment, `++` or `--` works out its target once, before the value on its right, and stores the result in the place that it read.

```ev run abc6
module main

use std.cli

fn step(word text) -> i32 {
    cli.Out(word)
    return 0
}

fn main() -> i32 {
    let items = []i32{4}
    items[step("a")] += step("b") + 1
    items[step("c")]++
    return items[0]
}
```

Nothing to reject: This is an order of events, not a restriction.

### scope.block

A name can be used from its declaration to the end of its block.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    { let count = 4 }
    return count
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let next = count + 1
    let count = 4
    return next
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    if true { let count = 4 }
    return count
}
```

Why: Outside its block the name doesn't exist.

Fix: Declare the name in the block that needs it, before its first use.

```ev run 4
module main

fn main() -> i32 {
    var count = 0
    {
        let more = 4
        count += more
    }
    return count
}
```

### scope.duplicate

A block can't declare a name twice.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    let count = 5
    return count
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    var count = "a"
    return 0
}
```

Why: A reader couldn't tell which one is meant.

Fix: Choose another name, or change a variable.

```ev run 5
module main

fn main() -> i32 {
    var count = 4
    count = 5
    return count
}
```

### scope.shadow

An inner block can declare a name again, also with another type. The outer one is hidden until the block ends, and its value stays. The body of a function counts as an inner block of its parameters and of the module.

```ev reject EV102 line=7
module main

fn main() -> i32 {
    let count = 4
    {
        let count = "a"
        return count
    }
}
```

Why: Inside the block the name means the inner value.

Fix: Use another name when both are needed.

```ev run 48
module main

fn double(count i32) -> i32 {
    let count = count * 2
    return count
}

fn main() -> i32 {
    let count = 4
    {
        let count = "a"
        if count != "a" { return 0 }
    }
    let double = double(count)
    return count * 10 + double
}
```

### names.unused

A local and a private function that nothing uses are errors, also when the local holds the result of a call. A parameter may go unused.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let total = 4
    return 0
}
```

```ev reject EV102 line=6
module main

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    let total = add(1, 2)
    return 4
}
```

```ev reject EV102 line=3
module main

fn helper() -> i32 { return 1 }

fn main() -> i32 {
    return 0
}
```

Why: It is left over, or the program forgot to use it.

Fix: Remove it or comment it out.

```ev run 4
module main

fn first(a i32, b i32) -> i32 { return a }

fn main() -> i32 {
    let total = 4
    return first(total, 1)
}
```

### names.unused-import

An import that nothing uses is an error.

```ev reject EV104 line=3
module main

use std.fs

fn main() -> i32 {
    return 4
}
```

Why: It suggests a dependency that the file doesn't have.

Fix: Delete the import.

```ev run total 4
module main

use std.cli

fn main() -> i32 {
    cli.Out("total ")
    return 4
}
```
