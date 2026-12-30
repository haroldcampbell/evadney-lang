# 7 · Functions

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 7`. A failing rule records a
difference between the contract and the compiler.

### functions.result

`fn Name(a T) -> R { ... }` declares a function with one result. A returned value has the type `R`.

```ev reject EV102 line=4
module main

fn name() -> i32 {
    return "a"
}

fn main() -> i32 {
    return name()
}
```

Why: The caller expects an `i32`.

Fix: Return a value of the declared type.

```ev run 4
module main

fn four() -> i32 { return 4 }

fn main() -> i32 {
    return four()
}
```

### functions.several-results

A function can have several results, in parentheses. `return` gives all of them, in the declared order.

```ev reject EV102 line=4
module main

fn pair() -> (i32, text) {
    return 4
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=4
module main

fn pair() -> (i32, text) {
    return "a", 4
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=8
module main

fn pair() -> (i32, i32) { return 1, 4 }

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return add(pair())
}
```

Why: Count and types must match, and results aren't spread over the parameters of another call.

Fix: Return one value for each result, and give each a name before you pass it on.

```ev run 4
module main

fn pair() -> (i32, text) { return 4, "a" }

fn main() -> i32 {
    let count, name = pair()
    if name != "a" { return 0 }
    return count
}
```

### functions.no-result

A function without `->` has no result. It ends at its last statement, and its call isn't a value.

```ev reject EV102 line=4
module main

fn note() {
    return 4
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=6
module main

fn note() { }

fn main() -> i32 {
    let count = note()
    return 0
}
```

Why: There is no value to return or store.

Fix: Declare a result, or call the function as a statement.

```ev run a4
module main

use std.cli

fn note() { cli.Out("a") }

fn main() -> i32 {
    note()
    return 4
}
```

### functions.bare-return

`return` without a value leaves a function that has no result. End it with `;` or put `}` after it, because a value may also start on the next line.

```ev reject EV102 line=4
module main

fn four() -> i32 {
    return
}

fn main() -> i32 {
    return four()
}
```

```ev reject EV102 line=7
module main

use std.cli

fn note(skip bool) {
    if skip {
        return
        cli.Out("a")
    }
}

fn main() -> i32 {
    return 0
}
```

Why: A function with a result must give one. In the second program, `return` takes the call on the next line as its value.

Fix: Return a value, or write `return;`.

```ev run a4
module main

use std.cli

fn note(skip bool) {
    if skip { return }
    cli.Out("a")
    return;
    cli.Out("b")
}

fn main() -> i32 {
    note(true)
    note(false)
    return 4
}
```

### functions.missing-return

A function with a result can't end without a `return` or `throw`. [returns.every-path](06-statements.md#returnsevery-path) lists the paths.

```ev reject EV102 line=5
module main

fn four() -> i32 {
    let count = 4
}

fn main() -> i32 {
    return four()
}
```

Why: The caller would get no value.

Fix: Return the value.

```ev run 4
module main

fn four() -> i32 {
    let count = 4
    return count
}

fn main() -> i32 {
    return four()
}
```

### functions.parameter

Each parameter has a name and its own type. The last one can have a comma after it.

```ev reject EV101 line=3
module main

fn add(a, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return add(1, 3)
}
```

```ev reject EV101 line=3
module main

fn same(a) -> i32 { return 4 }

fn main() -> i32 {
    return same(1)
}
```

```ev reject EV101 line=3
module main

fn add(a i32, a i32) -> i32 { return a }

fn main() -> i32 {
    return add(1, 3)
}
```

Why: Types are never shared or guessed, and each name is used once.

Fix: Write the type after every name.

```ev run 4
module main

fn add(a i32, b i32,) -> i32 { return a + b }

fn main() -> i32 {
    return add(1, 3)
}
```

### functions.no-default

A parameter has no default value.

```ev reject EV101 line=3
module main

fn add(a i32, b i32 = 3) -> i32 { return a + b }

fn main() -> i32 {
    return add(1)
}
```

Why: Every call shows all of its arguments.

Fix: Pass the value, or write a second function.

```ev run 4
module main

fn add(a i32, b i32) -> i32 { return a + b }

fn addThree(a i32) -> i32 { return add(a, 3) }

fn main() -> i32 {
    return addThree(1)
}
```

### functions.parameter-fixed

A parameter can't be set. `mut` lets a function change what a slice or record holds, not the name itself.

```ev reject EV102 line=4
module main

fn next(count i32) -> i32 {
    count = count + 1
    return count
}

fn main() -> i32 {
    return next(3)
}
```

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn reset(point mut Point) {
    point = Point{X: 4, Y: 4}
}

fn main() -> i32 {
    return 0
}
```

Why: A parameter behaves like a `let`.

Fix: Copy it into a `var`, or set the fields.

```ev run 4
module main

fn next(count i32) -> i32 {
    var following = count
    following++
    return following
}

fn main() -> i32 {
    return next(3)
}
```

### functions.unique

A module has one function of each name. The number and types of the parameters don't tell two functions apart.

```ev reject EV102 line=5
module main

fn show(a i32) -> i32 { return a }

fn show(a text) -> i32 { return 1 }

fn main() -> i32 {
    return show(4)
}
```

Why: A call names exactly one function.

Fix: Give each function its own name.

```ev run 4
module main

fn show(a i32) -> i32 { return a }

fn showText(a text) -> i32 { return 3 }

fn main() -> i32 {
    return show(1) + showText("a")
}
```

### functions.no-methods

A function doesn't belong to a type.

```ev reject EV101 line=5
module main

type Point struct { X i32 Y i32 }

fn (point Point) sum() -> i32 { return point.X + point.Y }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=8
module main

type Point struct { X i32 Y i32 }

fn sum(point Point) -> i32 { return point.X + point.Y }

fn main() -> i32 {
    return Point{X: 1, Y: 3}.sum()
}
```

Why: There are no methods.

Fix: Pass the record as an argument.

```ev run 4
module main

type Point struct { X i32 Y i32 }

fn sum(point Point) -> i32 { return point.X + point.Y }

fn main() -> i32 {
    return sum(Point{X: 1, Y: 3})
}
```

### functions.any-order

Functions can call themselves, and functions declared later in the file.

```ev run 10
module main

fn sum(count i32) -> i32 {
    if count == 0 { return zero() }
    return count + sum(count - 1)
}

fn zero() -> i32 { return 0 }

fn main() -> i32 {
    return sum(4)
}
```

Nothing to reject: The order of declarations has no meaning.

### calls.arguments

A call gives one argument for each parameter, of its type and in its order.

```ev reject EV102 line=6
module main

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return add(1)
}
```

```ev reject EV102 line=6
module main

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return add(1, 2, 3)
}
```

```ev reject EV102 line=6
module main

fn repeat(word text, count i32) -> i32 { return count }

fn main() -> i32 {
    return repeat(4, "a")
}
```

Why: Nothing is left out, added or converted.

Fix: Pass what the declaration lists.

```ev run 4
module main

fn repeat(word text, count i32) -> i32 { return count }

fn main() -> i32 {
    return repeat("a", 4)
}
```

### calls.no-names

Arguments have no names in a call.

```ev reject EV101 line=6
module main

fn subtract(a i32, b i32) -> i32 { return a - b }

fn main() -> i32 {
    return subtract(b: 1, a: 5)
}
```

Why: The order alone decides.

Fix: Write the values in order. Use a record when many values need names.

```ev run 4
module main

fn subtract(a i32, b i32) -> i32 { return a - b }

fn main() -> i32 {
    return subtract(5, 1)
}
```

### calls.trailing-comma

A call has no comma after its last argument, also when it covers several lines.

```ev reject EV101 line=6
module main

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return add(1, 3,)
}
```

Why: After a comma, another argument must follow.

Fix: Remove the comma.

```ev run 4
module main

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return add(
        1,
        3
    )
}
```

### calls.order

A call finds its function first, and then calculates the arguments from left to right, each once.

```ev run abc4
module main

use std.cli

fn pick() -> fn(i32, i32) -> i32 {
    cli.Out("a")
    return fn(a i32, b i32) -> i32 { return a + b }
}

fn count(word text, value i32) -> i32 {
    cli.Out(word)
    return value
}

fn main() -> i32 {
    return pick()(count("b", 1), count("c", 3))
}
```

Nothing to reject: The order is fixed, so every program can rely on it.

### calls.value

A function is a value. A variable, a parameter or a field that holds one is called like a named function.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    return count()
}
```

Why: An integer isn't a function.

Fix: Call a function, or read the value without `()`.

```ev run 244
module main

type Rule struct { Run fn(i32) -> i32 }

fn double(a i32) -> i32 { return a * 2 }

fn twice(run fn(i32) -> i32, a i32) -> i32 { return run(run(a)) }

fn main() -> i32 {
    let run = double
    let rule = Rule{Run: double}
    return run(1) * 100 + rule.Run(2) * 10 + twice(double, 1)
}
```

### calls.unset

A function value that was never set can't be called.

```ev stop value is not callable
module main

fn main() -> i32 {
    var run fn() -> i32
    return run()
}
```

Why: It is `nil`.

Fix: Set it, or compare it with `nil` first.

```ev run 4
module main

fn main() -> i32 {
    var run fn() -> i32
    if run == nil { run = fn() -> i32 { return 4 } }
    return run()
}
```

### calls.shadowed-module

A local name hides a module of the same name. `name.Field(...)` then calls the function in the local value.

```ev run 4
module main

use std.text

type Words struct { ByteLen fn(text) -> i32 }

fn main() -> i32 {
    let text = Words{ByteLen: fn(word text) -> i32 { return 4 }}
    return text.ByteLen("a")
}
```

Nothing to reject: A local name always comes first.

### closures.literal

`fn(a T) -> R { ... }` is a function without a name. It has at most one result, and must match the type it is used as.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let add fn(i32) -> i32 = fn(a text) -> i32 { return 4 }
    return add(3)
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let pair = fn(a i32) -> (i32, i32) { return a, a }
    return 0
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let add = fn next(a i32) -> i32 { return a + 1 }
    return add(3)
}
```

Why: A caller relies on the type. The name belongs to the variable.

Fix: Use the same parameter types. Declare a named function for several results.

```ev run 4
module main

fn main() -> i32 {
    let add = fn(a i32) -> i32 { return a + 1 }
    var total i32 = 0
    let place = &mut total
    let note = fn() { *place += 1 }
    note()
    return add(2) + total
}
```

### closures.self

A function literal can't call itself through the variable that receives it.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let sum fn(i32) -> i32 = fn(count i32) -> i32 {
        if count == 0 { return 0 }
        return count + sum(count - 1)
    }
    return sum(4)
}
```

Why: The variable doesn't exist until the literal is complete.

Fix: Declare a named function.

```ev run 10
module main

fn sum(count i32) -> i32 {
    if count == 0 { return 0 }
    return count + sum(count - 1)
}

fn main() -> i32 {
    let add = sum
    return add(4)
}
```

### closures.capture

A function literal can use the `let` names and parameters around it, also after the function around it has returned. It can't set them.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let count i32 = 3
    let next = fn() {
        count = 4
    }
    next()
    return count
}
```

Why: A captured name stays as fixed as it was.

Fix: Return the new value.

```ev run 4
module main

fn adder(more i32) -> fn(i32) -> i32 {
    let half = more / 2
    return fn(a i32) -> i32 { return a + half + half }
}

fn main() -> i32 {
    let add = adder(2)
    return add(2)
}
```

### closures.capture-variable

A function literal can't use a `var` from outside.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var count i32 = 3
    let read = fn() -> i32 { return count }
    return read()
}
```

Why: The variable could change between the literal and the call.

Fix: Copy it into a `let`, or take a pointer to share it.

```ev run 4
module main

fn main() -> i32 {
    var count i32 = 3
    let before = count
    let place = &count
    count = 1
    let read = fn() -> i32 { return before + *place }
    return read()
}
```

### closures.capture-copy

Capturing copies integers, text, records and fixed arrays. Slices and maps are shared.

```ev run 43
module main

fn main() -> i32 {
    let items = []i32{1}
    let pair = [2]i32{1, 3}
    let read = fn() -> i32 { return items[0] * 10 + pair[1] }
    items[0] = 4
    return read()
}
```

Nothing to reject: It works like passing the value to a function.

### permissions.slice-read

A function can't change the elements of a plain slice parameter, whatever name it reaches them through.

```ev reject EV102 line=4
module main

fn set(items []i32) {
    items[0] = 4
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

fn set(items []i32) {
    var same = items
    same[0]++
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn set(points []Point) {
    points[0].X = 4
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=4
module main

fn grow(items []i32) {
    let more = append(items, 4)
}

fn main() -> i32 {
    return 0
}
```

Why: The declaration tells callers that their slice stays as it is.

Fix: Declare `items mut []i32`, or work on a copy.

```ev run 43
module main

fn largest(items []i32) -> i32 {
    var own = []i32{items...}
    own[0] = 4
    return own[0] * 10 + items[0]
}

fn main() -> i32 {
    return largest([]i32{3})
}
```

### permissions.slice-escape

A plain slice parameter can't be returned, stored or kept by a function literal. A copy can.

```ev reject EV102 line=4
module main

fn same(items []i32) -> []i32 {
    return items
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=6
module main

type Box struct { Items []i32 }

fn wrap(items []i32) -> Box {
    return Box{Items: items}
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=4
module main

fn reader(items []i32) -> fn() -> i32 {
    return fn() -> i32 { return items[0] }
}

fn main() -> i32 {
    return 0
}
```

Why: Someone could change the caller's elements later.

Fix: Return `[]i32{items...}` or a part such as `items[0:1]`, which has its own elements.

```ev run 4
module main

fn first(items []i32) -> []i32 { return items[0:1] }

fn main() -> i32 {
    let items = []i32{4, 5}
    var part = first(items)
    part[0] = 1
    return items[0]
}
```

### permissions.element-copy

A record, fixed array or enum with data that is read from the slice is a copy, and can be returned. If it holds a slice, map or function, it stays read-only.

```ev reject EV102 line=6
module main

type Box struct { Items []i32 }

fn first(boxes []Box) -> Box {
    return boxes[0]
}

fn main() -> i32 {
    return 0
}
```

Why: The copy still shares `Items` with the caller.

Fix: Copy the inner slice, or declare `boxes mut []Box`.

```ev run 4
module main

type Point struct { X i32 Y i32 }

fn first(points []Point) -> Point { return points[0] }

fn main() -> i32 {
    let points = []Point{Point{X: 4, Y: 1}}
    var own = first(points)
    own.X = 9
    return points[0].X
}
```

### permissions.slice-write

`items mut []T` lets a function change the elements. The call says `mut` too.

```ev reject EV102 line=7
module main

fn set(items mut []i32) { items[0] = 4 }

fn main() -> i32 {
    let items = []i32{1}
    set(items)
    return items[0]
}
```

```ev reject EV102 line=7
module main

fn first(items []i32) -> i32 { return items[0] }

fn main() -> i32 {
    let items = []i32{1}
    return first(mut items)
}
```

Why: Declaration and call both show who can change what.

Fix: Write `mut` in both places, or in neither.

```ev run 4
module main

fn set(items mut []i32) { items[0] = 4 }

fn main() -> i32 {
    let items = []i32{1}
    set(mut items)
    return items[0]
}
```

### permissions.slice-forward

A function can pass on only the permission it has.

```ev reject EV102 line=6
module main

fn set(items mut []i32) { items[0] = 4 }

fn both(items []i32) {
    set(mut items)
}

fn main() -> i32 {
    return 0
}
```

Why: Otherwise a plain parameter would promise nothing.

Fix: Declare `items mut []i32` here as well.

```ev run 4
module main

fn set(items mut []i32) { items[0] = 4 }

fn both(items mut []i32) { set(mut items) }

fn main() -> i32 {
    let items = []i32{1}
    both(mut items)
    return items[0]
}
```

### permissions.record-read

A function can't set the fields of a plain record parameter.

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn move(point Point) {
    point.X = 4
}

fn main() -> i32 {
    return 0
}
```

Why: The caller's record stays as it is.

Fix: Declare `point mut Point`, or copy it into a `var`.

```ev run 41
module main

type Point struct { X i32 Y i32 }

fn moved(point Point) -> Point {
    var next = point
    next.X = 4
    return next
}

fn main() -> i32 {
    let point = Point{X: 1, Y: 3}
    return moved(point).X * 10 + point.X
}
```

### permissions.record-write

`point mut Point` lets a function set the fields of the caller's record. The call says `mut` too.

```ev reject EV102 line=9
module main

type Point struct { X i32 Y i32 }

fn move(point mut Point) { point.X = 4 }

fn main() -> i32 {
    var point = Point{X: 1, Y: 3}
    move(point)
    return point.X
}
```

```ev reject EV102 line=9
module main

type Point struct { X i32 Y i32 }

fn read(point Point) -> i32 { return point.X }

fn main() -> i32 {
    var point = Point{X: 1, Y: 3}
    return read(mut point)
}
```

Why: Declaration and call both show who can change what.

Fix: Write `mut` in both places, or in neither.

```ev run 4
module main

type Point struct { X i32 Y i32 }

fn move(point mut Point) { point.X = 4 }

fn main() -> i32 {
    var point = Point{X: 1, Y: 3}
    move(mut point)
    return point.X
}
```

### permissions.record-place

A record that is passed with `mut` is a `var`, a parameter with `mut`, or a field or element reached from one of them.

```ev reject EV102 line=9
module main

type Point struct { X i32 Y i32 }

fn move(point mut Point) { point.X = 4 }

fn main() -> i32 {
    let point = Point{X: 1, Y: 3}
    move(mut point)
    return point.X
}
```

```ev reject EV102 line=8
module main

type Point struct { X i32 Y i32 }

fn move(point mut Point) { point.X = 4 }

fn main() -> i32 {
    move(mut Point{X: 1, Y: 3})
    return 0
}
```

```ev reject EV102 line=8
module main

type Point struct { X i32 Y i32 }

fn move(point mut Point) { point.X = 4 }

fn both(point Point) {
    move(mut point)
}

fn main() -> i32 {
    return 0
}
```

Why: There must be a place that keeps the change.

Fix: Use a `var`, or declare the parameter with `mut`.

```ev run 44
module main

type Point struct { X i32 Y i32 }
type Line struct { From Point }

fn move(point mut Point) { point.X = 4 }

fn both(point mut Point) { move(mut point) }

fn main() -> i32 {
    var line = Line{From: Point{X: 1, Y: 3}}
    var points = []Point{Point{X: 1, Y: 3}}
    both(mut line.From)
    move(mut points[0])
    return line.From.X * 10 + points[0].X
}
```

### permissions.record-once

One call can't get the same record twice with `mut`. A record contains its fields, and two elements of one slice count as the same place.

```ev reject EV102 line=9
module main

type Point struct { X i32 Y i32 }

fn swap(a mut Point, b mut Point) { a.X = b.X }

fn main() -> i32 {
    var point = Point{X: 1, Y: 3}
    swap(mut point, mut point)
    return 0
}
```

```ev reject EV102 line=10
module main

type Point struct { X i32 Y i32 }
type Line struct { From Point To Point }

fn start(line mut Line, point mut Point) { line.From.X = point.X }

fn main() -> i32 {
    var line = Line{From: Point{X: 1, Y: 3}, To: Point{X: 2, Y: 3}}
    start(mut line, mut line.To)
    return 0
}
```

```ev reject EV102 line=9
module main

type Point struct { X i32 Y i32 }

fn swap(a mut Point, b mut Point) { a.X = b.X }

fn main() -> i32 {
    var points = []Point{Point{X: 1, Y: 3}, Point{X: 2, Y: 3}}
    swap(mut points[0], mut points[1])
    return 0
}
```

Why: Writing one could change the other in the middle of the function.

Fix: Pass different records. Two fields of one record are different.

```ev run 45
module main

type Point struct { X i32 Y i32 }
type Line struct { From Point To Point }

fn set(a mut Point, b mut Point) {
    a.X = 4
    b.X = 5
}

fn main() -> i32 {
    var line = Line{From: Point{X: 1, Y: 3}, To: Point{X: 2, Y: 3}}
    set(mut line.From, mut line.To)
    return line.From.X * 10 + line.To.X
}
```

### permissions.other-types

Only slices and records take `mut`.

```ev reject EV102 line=3
module main

fn next(count mut i32) { count++ }

fn main() -> i32 {
    return 0
}
```

Why: An integer is copied into the function.

Fix: Return the new value, or take a pointer.

```ev run 4
module main

fn next(count *mut i32) { *count += 1 }

fn main() -> i32 {
    var count i32 = 3
    next(&mut count)
    return count
}
```

### permissions.function-type

`mut` is part of a function's type.

```ev reject EV102 line=6
module main

fn set(items mut []i32) { items[0] = 4 }

fn main() -> i32 {
    let run fn([]i32) = set
    return 0
}
```

```ev reject EV102 line=8
module main

type Point struct { X i32 Y i32 }

fn move(point mut Point) { point.X = 4 }

fn main() -> i32 {
    let run fn(Point) = move
    return 0
}
```

Why: A caller of `run` wouldn't know that its value can change.

Fix: Write `fn(mut []i32)`.

```ev run 44
module main

fn set(items mut []i32) { items[0] = 4 }

type Point struct { X i32 Y i32 }

fn move(point mut Point) { point.X = 4 }

fn main() -> i32 {
    let run fn(mut []i32) = set
    let items = []i32{1}
    run(mut items)
    let step fn(mut Point) = move
    var point = Point{X: 1, Y: 3}
    step(mut point)
    return items[0] * 10 + point.X
}
```

### variadic.declaration

`items ...T` takes any number of `T` values, which the function gets as a `[]T`. Only the last parameter can do this.

```ev reject EV101 line=3
module main

fn count(items ...i32, more i32) -> i32 { return more }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=6
module main

fn count(items ...i32) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    return count(1, "a")
}
```

Why: The compiler couldn't tell where the values end.

Fix: Put it last, and pass values of its type.

```ev run 16
module main

fn sum(start i32, items ...i32) -> i32 {
    var total = start
    for var at = 0; at < len(items); at++ { total += items[at] }
    return total
}

fn main() -> i32 {
    return sum(1) * 10 + sum(1, 2, 3)
}
```

### variadic.spread

`items...` passes every element of a slice or fixed array. It can stand among other values, more than once.

```ev reject EV102 line=7
module main

fn count(items ...i32) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    let items = []i32{1, 2}
    return count(items)
}
```

```ev reject EV102 line=6
module main

fn count(items []i32) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    return count([]i32{1}...)
}
```

```ev reject EV102 line=7
module main

fn count(first i32, items ...i32) -> i32 { return first }

fn main() -> i32 {
    let items = []i32{1, 2}
    return count(items...)
}
```

Why: A slice isn't one element, and only a parameter with `...` takes several values.

Fix: Write `items...` for a parameter with `...`, and pass the slice itself for a `[]T`.

```ev run 12345
module main

fn join(items ...i32) -> i32 {
    var total = 0
    for var at = 0; at < len(items); at++ { total = total * 10 + items[at] }
    return total
}

fn main() -> i32 {
    let items = []i32{2, 3}
    let more = [1]i32{5}
    return join(1, items..., 4, more...)
}
```

### variadic.spread-type

The elements must have exactly the type of the parameter. A `text` isn't spread into bytes.

```ev reject EV102 line=7
module main

fn count(items ...i64) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    let items = []i32{1, 2}
    return count(items...)
}
```

```ev reject EV102 line=6
module main

fn count(items ...byte) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    return count("ab"...)
}
```

Why: A spread converts nothing.

Fix: Convert first, as in `[]byte(word)`.

```ev run 4
module main

fn count(items ...byte) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    let word = "abcd"
    return count([]byte(word)...)
}
```

### variadic.own-slice

The function always gets a new slice, which is never `nil`. It can change it without touching the caller's.

```ev run 4
module main

fn set(items ...i32) -> bool {
    if isNil(items) { return false }
    if len(items) > 0 { items[0] = 9 }
    return true
}

fn main() -> i32 {
    let items = []i32{4}
    let none []i32 = nil
    if !set() || !set(none...) || !set(items...) { return 0 }
    return items[0]
}
```

Nothing to reject: The slice belongs to the call.

### variadic.function-type

`...` is part of a function's type.

```ev reject EV102 line=6
module main

fn count(items ...i32) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    let run fn([]i32) -> i32 = count
    return 0
}
```

```ev reject EV102 line=3
module main

fn main(words ...text) -> i32 { return 0 }
```

Why: The two are called in different ways, and `main` has no parameters.

Fix: Write `fn(...i32) -> i32`.

```ev run 4
module main

fn count(items ...i32) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    let run fn(...i32) -> i32 = count
    return run(1, 2) + run(3, 4)
}
```

### variadic.no-mut

A parameter with `...` takes no `mut`.

```ev reject EV101 line=3
module main

fn set(items mut ...i32) { }

fn main() -> i32 {
    return 0
}
```

Why: The function already has a slice of its own.

Fix: Declare `items mut []i32` to change the caller's slice.

```ev run 4
module main

fn set(items ...i32) -> i32 {
    items[0] = 4
    return items[0]
}

fn main() -> i32 {
    return set(1)
}
```
