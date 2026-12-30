# 08 · Records and enums

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 8`. A failing rule records
a difference between the contract and the compiler.

### records.declaration

A record type gives each field a name and a type. A field name appears once.

```ev reject EV101 line=5
module main

type Point struct {
    X i32
    X i32
}

fn main() -> i32 {
    return 0
}
```

Why: `p.X` could mean either field.

Fix: Give each field its own name.

```ev run 4
module main

type Point struct {
    X i32
    Y i32
}

fn main() -> i32 {
    let p = Point{X: 3, Y: 4}
    return p.Y
}
```

### records.keyed

A literal can name the fields it sets, in any order. Each name must be a field of the record.

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1, Z: 2}
    return p.X
}
```

Why: `Point` declares no field `Z`.

Fix: Use the declared name, or add the field to the record.

```ev run 2
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{Y: 1, X: 2}
    return p.X
}
```

### records.positional

A literal without field names lists the values in the order of the fields, and not more of them than there are fields.

```ev reject EV102 line=6
module main

type User struct { Name text Age i32 }

fn main() -> i32 {
    let u = User{30, "Ada"}
    return u.Age
}
```

```ev reject EV102 line=6
module main

type User struct { Name text Age i32 }

fn main() -> i32 {
    let u = User{"Ada", 30, 1}
    return u.Age
}
```

Why: The first value belongs to `Name`, and a third value has no field.

Fix: List one value for each field in order, or name the fields.

```ev run 30
module main

type User struct { Name text Age i32 }

fn main() -> i32 {
    let u = User{"Ada", 30}
    return u.Age
}
```

### records.field-type

Each value in a literal must have its field's type.

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1, Y: "2"}
    return p.X
}
```

Why: `Y` holds an `i32`, not text.

Fix: Give a value of the field's type. Parse text first if it holds a number.

```ev run 2
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1, Y: 2}
    return p.Y
}
```

### records.omitted-field

A field that a keyed literal leaves out holds its type's zero value: `0`, `false`, `""`, or `nil` for a slice, map, record or `?*T`. An enum holds no variant, a fixed array holds zeros, and a plain pointer points to a zero that can't be written.

```ev run 0
module main

type Inner struct { N i32 }

type State enum { Waiting Ready }

type All struct {
    Number i32
    Flag bool
    Word text
    Items []i32
    Index map[text]i32
    Part Inner
    Pair [2]i32
    Maybe ?*i32
    To *i32
    Now State
}

fn main() -> i32 {
    let a = All{}
    if a.Number != 0 || a.Flag || a.Word != "" { return 1 }
    if a.Items != nil || a.Index != nil || a.Part != nil || a.Maybe != nil { return 2 }
    if !isNil(a.Now) || *a.To != 0 { return 3 }
    return a.Pair[0] + a.Pair[1]
}
```

Nothing to reject: Every type has a zero value, so any field can be left out.

### records.select

`value.Field` reads a field that the record declares.

```ev reject EV102 line=7
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1, Y: 2}
    return p.Z
}
```

Why: `Point` declares no field `Z`.

Fix: Use the declared name.

```ev run 2
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1, Y: 2}
    return p.Y
}
```

### records.unset

A record variable or element that never received a value is `nil`. Reading a field gives the field's zero value and leaves the record `nil`. The first field write creates the record, with every other field zero. A literal such as `Point{}` is not `nil`.

```ev run 3
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    var p Point
    if p != nil || p.X != 0 || p != nil { return 1 }
    p.Y = 3
    if p == nil || p.X != 0 { return 2 }
    let empty = Point{}
    if empty == nil { return 3 }
    let points = make([]Point, 2)
    if points[1] != nil { return 4 }
    return p.Y
}
```

Nothing to reject: Reading and writing an unset record are both allowed.

### records.unset-path

A nested field write creates each unset record on its path. Passing an unset record to a `mut` parameter creates it before the call, even if the function writes nothing.

```ev run 3
module main

type Point struct { X i32 }

type Line struct { End Point }

fn touch(p mut Point) {}

fn main() -> i32 {
    var line Line
    line.End.X = 3
    if line == nil || line.End == nil { return 1 }
    var p Point
    touch(mut p)
    if p == nil { return 2 }
    return line.End.X
}
```

Nothing to reject: Both create the record instead of failing.

### records.missing-entry

A field write through a map key without an entry does not create the record. It stops the program with `cannot set a field of a missing map entry`.

```ev run 3
module main

type Point struct { X i32 }

fn main() -> i32 {
    var points = make(map[text]Point)
    points["a"] = Point{X: 1}
    points["a"].X = 3
    return points["a"].X
}
```

Tests: reject m79RecordStorage/m79_record_storage_test.ev:TestM79Case7912MissingMapKey

### records.let

A `let` record protects its fields, including the fields of records inside it.

```ev reject EV102 line=7
module main

type Point struct { X i32 }

fn main() -> i32 {
    let p = Point{X: 1}
    p.X = 2
    return p.X
}
```

```ev reject EV102 line=9
module main

type Point struct { X i32 }

type Line struct { End Point }

fn main() -> i32 {
    let line = Line{End: Point{X: 1}}
    line.End.X = 2
    return line.End.X
}
```

Why: `let` fixes the whole record, and the inner record is part of it.

Fix: Declare the record with `var` if it has to change.

```ev run 2
module main

type Point struct { X i32 }

type Line struct { End Point }

fn main() -> i32 {
    var line = Line{End: Point{X: 1}}
    line.End.X = 2
    return line.End.X
}
```

### records.let-contents

The elements of a slice or map inside a `let` record can change. The field that holds the slice or map can't.

```ev reject EV102 line=7
module main

type Post struct { Tags []i32 }

fn main() -> i32 {
    let post = Post{Tags: []i32{1}}
    post.Tags = []i32{2}
    return post.Tags[0]
}
```

Why: The assignment replaces the field, which belongs to the `let` record.

Fix: Write to an element, or declare the record with `var` to replace the slice.

```ev run 7
module main

type Post struct { Tags []i32 Seen map[text]i32 }

fn main() -> i32 {
    let post = Post{Tags: []i32{1}, Seen: map[text]i32{}}
    post.Tags[0] = 2
    post.Seen["a"] = 5
    return post.Tags[0] + post.Seen["a"]
}
```

### records.write-result

A field write needs a record that a variable holds. The result of a call or a literal is not one.

```ev reject EV102 line=8
module main

type Point struct { X i32 }

fn origin() -> Point { return Point{X: 1} }

fn main() -> i32 {
    origin().X = 4
    return origin().X
}
```

Why: The call returns a copy, so the write is lost.

Fix: Keep the record in a `var` and change that.

```ev run 4
module main

type Point struct { X i32 }

fn origin() -> Point { return Point{X: 1} }

fn main() -> i32 {
    var p = origin()
    p.X = 4
    return p.X
}
```

### records.finite

A record can't contain itself through its fields, through fixed arrays or through other records.

```ev reject EV102 line=3
module main

type Node struct { Value i32 Next Node }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

type Node struct { Value i32 Next [2]Node }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

type Left struct { Other Right }

type Right struct { Other Left }

fn main() -> i32 {
    return 0
}
```

Why: Records and arrays are stored in place, so such a record would never end.

Fix: Break the cycle with a slice, a map or a `?*T` pointer.

```ev run 6
module main

type Node struct { Value i32 Next ?*Node Kids []Node Named map[text]Node }

fn main() -> i32 {
    let leaf = Node{Value: 3}
    if leaf.Next != nil { return 0 }
    let n = Node{Kids: []Node{leaf}, Named: map[text]Node{"a": leaf}}
    return n.Kids[0].Value + n.Named["a"].Value
}
```

### records.copy

A record copies when you bind, assign, append or return it, and when you store it in a field, an element, an enum variant or a `Result`. Later changes to the original don't reach the copy.

```ev run 1
module main

type Point struct { X i32 }

type Box struct { Inside Point }

type Shape enum { None Dot(at Point) }

fn first(items []Point) -> Point { return items[0] }

fn main() -> i32 {
    var p = Point{X: 1}
    var list = []Point{}
    list = append(list, p)
    let bound = p
    var assigned Point
    assigned = p
    let box = Box{Inside: p}
    let items = []Point{p}
    let index = map[text]Point{"a": p}
    let dot = Shape.Dot(p)
    let found Result<Point, text> = Ok(p)
    p.X = 9
    var result = first(list)
    result.X = 5
    if list[0].X != 1 { return 5 }
    if bound.X + assigned.X + box.Inside.X + items[0].X + index["a"].X != 5 { return 1 }
    match dot {
        None { return 2 }
        Dot(at) { if at.X != 1 { return 3 } }
    }
    match found {
        Ok(at) { return at.X }
        Err(_) { return 4 }
    }
}
```

Nothing to reject: A copy is always allowed. A program that expects a shared record gets an old value instead of an error.

### records.copy-depth

Records and fixed arrays inside a copied record are copied too. Slices, maps and pointers inside it stay shared.

```ev run 9
module main

type Inner struct { N i32 Pair [2]i32 }

type Outer struct { Part Inner Items []i32 Index map[text]i32 At *i32 }

fn main() -> i32 {
    var n i32 = 1
    let a = Outer{Part: Inner{N: 1, Pair: [2]i32{1, 1}}, Items: []i32{1}, Index: map[text]i32{"a": 1}, At: &n}
    var b = a
    b.Part.N = 2
    b.Part.Pair[0] = 2
    if a.Part.N != 1 || a.Part.Pair[0] != 1 { return 1 }
    b.Items[0] = 3
    b.Index["a"] = 3
    n = 3
    return a.Items[0] + a.Index["a"] + *a.At
}
```

Nothing to reject: Changing shared contents through a copy is allowed.

### records.other-module

Records that different modules declare are different types, even with the same name and fields.

```ev reject EV102 line=8
module main

use std.text

type Cell struct { Text text Width i64 }

fn main() -> i32 {
    let cell text.Cell = Cell{Text: "a", Width: 1}
    return i32(cell.Width)
}
```

Why: The value has the type `Cell` of this module, not that of `std.text`.

Fix: Construct the type that the receiver expects.

```ev run 1
module main

use std.text

fn main() -> i32 {
    let cell text.Cell = text.Cell{Text: "a", Width: 1}
    return i32(cell.Width)
}
```

### records.repeated-field

A literal sets each field once.

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1, X: 2}
    return p.X
}
```

Why: One of the two values would be lost.

Fix: Remove one value, or use the name of the field that you meant.

```ev run 12
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1, Y: 2}
    return p.X * 10 + p.Y
}
```

### records.mixed-literal

A literal names all of its values or none of them.

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{1, Y: 2}
    return p.X
}
```

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{Y: 1, 2}
    return p.X
}
```

Why: It isn't clear which field an unnamed value belongs to.

Fix: Name every value.

```ev run 21
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{Y: 1, X: 2}
    let q = Point{1, 2}
    return p.X * 10 + q.X
}
```

### records.short-literal

A literal without field names lists a value for every field.

```ev reject EV102 line=6
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{1}
    return p.X
}
```

Why: A forgotten value would silently become zero.

Fix: List every value, or name the ones you set.

```ev run 103
module main

type Point struct { X i32 Y i32 }

fn main() -> i32 {
    let p = Point{X: 1}
    let q = Point{2, 3}
    return p.X * 100 + p.Y * 10 + q.Y
}
```

### equality.records

`==` compares two records field by field, including nested records and arrays. A record that was never set equals one whose fields are all zero. A record with a field that has no `==` can't be compared.

```ev reject EV102 line=7
module main

type Post struct { ID i32 Tags []text }

fn main() -> i32 {
    let a = Post{ID: 1}
    if a == a { return 1 }
    return 0
}
```

Why: `Tags` is a slice, and slices have no `==`.

Fix: Compare the fields that matter.

```ev run 7
module main

type Point struct { X i32 Pair [2]i32 }

type Line struct { From Point To Point }

type Post struct { ID i32 Tags []text }

fn main() -> i32 {
    let a = Line{From: Point{X: 1}}
    var b = a
    if a != b { return 1 }
    b.From.Pair[1] = 5
    if a == b { return 2 }
    var unset Point
    if unset != Point{} { return 3 }
    let post = Post{ID: 7}
    if post.ID == Post{ID: 7}.ID { return 7 }
    return 0
}
```

### equality.arrays

`==` compares two fixed arrays of the same type element by element. The element type must have `==`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = [1][]i32{[]i32{1}}
    if a == a { return 1 }
    return 0
}
```

Why: The elements are slices, which have no `==`.

Fix: Compare elements of a type that has `==`.

```ev run 1
module main

fn main() -> i32 {
    let a = [2]i32{1, 2}
    if a == [2]i32{1, 2} && a != [2]i32{1, 3} { return 1 }
    return 0
}
```

### equality.same-type

Both sides of `==` have one type. Integers of different widths may mix as in other operations.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if "a" == 1 { return 1 }
    return 0
}
```

```ev reject EV102 line=8
module main

type Point struct { X i32 }

type Size struct { X i32 }

fn main() -> i32 {
    if Point{X: 1} == Size{X: 1} { return 1 }
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if [2]i32{1, 2} == [3]i32{1, 2, 3} { return 1 }
    return 0
}
```

Why: Values of different types have no common meaning to compare.

Fix: Convert one side, or compare the parts that share a type.

```ev run 1
module main

type Point struct { X i32 }

type Size struct { X i32 }

fn main() -> i32 {
    let n i64 = 1
    if Point{X: 1}.X == Size{X: 1}.X && i32(1) == n { return 1 }
    return 0
}
```

### equality.order

`<`, `<=`, `>` and `>=` work on integers, `char`, `text` and `bool`, where `false` is less than `true`. Records, fixed arrays, pointers and enums have no order.

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn main() -> i32 {
    if Point{X: 1} < Point{X: 2} { return 1 }
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if [1]i32{1} < [1]i32{2} { return 1 }
    return 0
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &x
    if p < p { return 1 }
    return 0
}
```

```ev reject EV102 line=6
module main

type Level enum { Low High }

fn main() -> i32 {
    if Level.Low < Level.High { return 1 }
    return 0
}
```

Why: Nothing says which part of the value decides the order.

Fix: Compare a field or a backing value that has an order.

```ev run 1
module main

type Point struct { X i32 }

fn main() -> i32 {
    if Point{X: 1}.X < Point{X: 2}.X && 2 <= 2 && 2 >= 2 && 'a' < 'b' && "ab" > "a" && false < true { return 1 }
    return 0
}
```

### equality.nil-only

A slice, map, function or `interface` compares only with `nil`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = []i32{1}
    if a == a { return 1 }
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = map[text]i32{}
    if a == a { return 1 }
    return 0
}
```

```ev reject EV102 line=7
module main

fn one() -> i32 { return 1 }

fn main() -> i32 {
    let f fn() -> i32 = one
    if f == f { return 1 }
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a interface = "a"
    if a == a { return 1 }
    return 0
}
```

Why: `==` could mean the same storage or the same contents.

Fix: Compare with `nil`, or compare the lengths and then the elements.

```ev run 1
module main

fn one() -> i32 { return 1 }

fn main() -> i32 {
    let a []i32 = nil
    let m = map[text]i32{}
    let f fn() -> i32 = one
    let x interface = "a"
    if a == nil && m != nil && f != nil && x != nil { return 1 }
    return 0
}
```

### equality.result

A `Result` has no `==`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let r Result<i32, text> = Ok(1)
    if r == r { return 1 }
    return 0
}
```

Why: The value inside can be read only after checking which case it is.

Fix: Use `match` or `?`, and compare what is inside.

```ev run 1
module main

fn main() -> i32 {
    let r Result<i32, text> = Ok(1)
    match r {
        Ok(v) { return v }
        Err(_) { return 0 }
    }
}
```

### equality.pointers

Two pointers of the same type are equal when both refer to the same variable. The values they point to don't matter.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    var y i64 = 1
    if &x == &y { return 1 }
    return 0
}
```

Why: An `i32` and an `i64` are never the same variable.

Fix: Read through the pointers to compare the values.

```ev run 1
module main

fn main() -> i32 {
    var x i32 = 1
    var y i32 = 1
    let p = &x
    let q = &y
    if p == &x && p != q && *p == *q { return 1 }
    return 0
}
```

### equality.optional-pointer

A `?*T` compares with `nil` and with another pointer to the same type. A plain `*T` doesn't compare with `nil`.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &x
    if p == nil { return 0 }
    return 1
}
```

Why: A plain pointer is never `nil`, so the check says nothing.

Fix: Remove the check, or declare the pointer `?*T` if it may be missing.

```ev run 1
module main

fn main() -> i32 {
    var x i32 = 1
    let p ?*i32 = &x
    if p == nil || p != &x { return 0 }
    return 1
}
```

### equality.parameter

Values of a type parameter have `==` when every type its constraint allows is an integer, `text`, `bool`, `char` or a new type. They have an order when every allowed type supports ordering. Each instantiation uses the order of its actual type.

```ev reject EV102 line=3
module main

fn same<T>(a T, b T) -> bool { return a == b }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Point struct { X i32 }

fn same<T: Point | text>(a T, b T) -> bool { return a == b }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Point struct { X i32 }

fn less<T: i32 | Point>(a T, b T) -> bool { return a < b }

fn main() -> i32 {
    return 0
}
```

Why: The body must work for every type the constraint allows.

Fix: Add a constraint that lists only types from this rule, and use ordered members for an order.

```ev run 1
module main

type ID i32

fn same<T: i32 | text | bool | char | ID>(a T, b T) -> bool { return a == b }

fn less<T: Integer>(a T, b T) -> bool { return a < b }

fn main() -> i32 {
    if !less(1, 2) { return 0 }
    if same(1, 1) && !same("a", "b") && same(true, true) && same('a', 'a') && same(ID(2), ID(2)) { return 1 }
    return 0
}
```

### equality.new-type-order

A new type compares as its base does, except that one based on `bool` has no order.

```ev reject EV102 line=6
module main

type Flag bool

fn main() -> i32 {
    if Flag(false) < Flag(true) { return 1 }
    return 0
}
```

Why: The order of `false` and `true` says nothing about the new type.

Fix: Convert to `bool` if that order is meant.

```ev run 1
module main

type Flag bool

type Size i32

fn main() -> i32 {
    if bool(Flag(false)) < bool(Flag(true)) && Flag(true) == Flag(true) && Size(1) < Size(2) { return 1 }
    return 0
}
```

### equality.left-first

The left side of a comparison keeps its value from before the right side runs.

```ev run 5
module main

fn change(items mut []i32) -> i32 {
    items[0] = 5
    return 1
}

fn main() -> i32 {
    var items = []i32{1}
    if items[0] == change(mut items) { return items[0] }
    return 0
}
```

Nothing to reject: The order in which the two sides run is not something a program can get wrong.

### enums.plain

An enum is its own type, with an ordered list of named variants. A number is not one of its values, and a variant doesn't convert to a number.

```ev reject EV102 line=6
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    let s State = 1
    return 0
}
```

```ev reject EV102 line=6
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    let n = i32(State.Ready)
    return n
}
```

Why: A plain enum has no numbers behind its variants.

Fix: Name the variant. If numbers matter, declare backing values and read them with `enums.Value`.

```ev run 1
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    let s State = State.Ready
    if s == State.Ready && s != State.Waiting { return 1 }
    return 0
}
```

### enums.unique-variants

Each variant name appears once in its enum.

```ev reject EV101 line=5
module main

type State enum {
    Ready
    Ready
}

fn main() -> i32 {
    return 0
}
```

Why: `State.Ready` could mean either variant.

Fix: Give each variant its own name.

```ev run 1
module main

type State enum {
    Ready
    Done
}

fn main() -> i32 {
    if State.Ready != State.Done { return 1 }
    return 0
}
```

### enums.public-variants

The variants of a public enum start with an uppercase letter. A private enum may use lowercase names.

```ev reject EV101 line=3
module main

type State enum { Waiting ready }

fn main() -> i32 {
    return 0
}
```

Why: `State` is public, so all its variants are public too.

Fix: Start the variant with an uppercase letter, or make the enum private.

```ev run 1
module main

type State enum { Waiting Ready }

type step enum { first second }

fn main() -> i32 {
    if State.Ready != State.Waiting && step.first != step.second { return 1 }
    return 0
}
```

### enums.zero

An enum that never received a value holds no variant, not even the first one. `isNil` recognizes it. `nil` itself can't be assigned to an enum or compared with it.

```ev reject EV102 line=6
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    let s State = nil
    return 0
}
```

```ev reject EV102 line=7
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    var s State
    if s == nil { return 1 }
    return 0
}
```

Why: `nil` belongs to slices, maps, functions, records and `?*T`.

Fix: Leave out the value to get an enum without a variant, and ask with `isNil(s)`.

```ev run 1
module main

type Size enum<i32> { Small: 0 Large: 9 }

fn main() -> i32 {
    var s Size
    if s == Size.Small || !isNil(s) { return 0 }
    s = Size.Small
    if isNil(s) { return 0 }
    return 1
}
```

### enums.select

A variant is written with its enum's name, and the enum must declare it. An imported enum also needs its module's name.

```ev reject EV102 line=6
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    let s State = Ready
    return 0
}
```

```ev reject EV102 line=7
module main

use std.text

fn main() -> i32 {
    let parts, status = text.Split("a b", " ", 4)
    if status == EditStatus.Ok { return 1 }
    return 0
}
```

```ev reject EV102 line=6
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    let s = State.Done
    return 0
}
```

Why: Variant names are not names of the module, and `State` has no variant `Done`.

Fix: Write a declared variant in full: `State.Ready`, or `text.EditStatus.Ok` for an imported enum.

```ev run 1
module main

use std.text

type State enum { Waiting Ready }

fn main() -> i32 {
    let s State = State.Ready
    let parts, status = text.Split("a b", " ", 4)
    if s == State.Ready && status == text.EditStatus.Ok { return 1 }
    return 0
}
```

### enums.same-enum

Values of two different enums can't be compared or assigned to each other, even when their variants look the same.

```ev reject EV102 line=8
module main

type Size enum { Small Large }

type Risk enum { Small Large }

fn main() -> i32 {
    if Size.Small == Risk.Small { return 1 }
    return 0
}
```

```ev reject EV102 line=8
module main

type Size enum { Small Large }

type Risk enum { Small Large }

fn main() -> i32 {
    let s Size = Risk.Small
    return 0
}
```

Why: Each declaration makes a separate type.

Fix: Use a variant of the expected enum.

```ev run 1
module main

type Size enum { Small Large }

fn main() -> i32 {
    let s Size = Size.Small
    if s == Size.Small { return 1 }
    return 0
}
```

### enums.backing-type

An enum can give its variants backing values of an integer type or `text`. No other type can back an enum.

```ev reject EV102 line=3
module main

type Flag enum<bool> { On: "on" }

fn main() -> i32 {
    return 0
}
```

Why: `bool` is not an integer type or `text`.

Fix: Use an integer type or `text`.

```ev run 1
module main

use std.enums

type Flag enum<text> { On: "on" }

type Size enum<i64> { Large: 9000000000 }

type Code enum<u8> { Last: 255 }

fn main() -> i32 {
    if enums.Value(Flag.On) == "on" && enums.Value(Size.Large) == 9000000000 && enums.Value(Code.Last) == 255 { return 1 }
    return 0
}
```

### enums.integer-backing

With an integer backing type, every variant has an integer literal that fits the type.

```ev reject EV101 line=3
module main

type Size enum<i32> { Small Large: 2 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

type Size enum<i32> { Small: 2147483648 }

fn main() -> i32 {
    return 0
}
```

Why: Backing values are not counted automatically, and this one is too large for `i32`.

Fix: Write a value for each variant, within the range of the type.

```ev run 2
module main

use std.enums

type Size enum<i32> { Small: -1 Large: 2 }

fn main() -> i32 {
    return enums.Value(Size.Large)
}
```

### enums.text-backing

With `enum<text>`, every variant has a text literal.

```ev reject EV101 line=3
module main

type Color enum<text> { Red: 1 }

fn main() -> i32 {
    return 0
}
```

Why: The backing type is text, and `1` is a number.

Fix: Use a text literal, or an integer backing type.

```ev run 3
module main

use std.enums

type Color enum<text> { Red: "red" }

fn main() -> i32 {
    return i32(len(enums.Value(Color.Red)))
}
```

### enums.unique-backing

Each backing value appears once in its enum. Text values that differ only in case are different.

```ev reject EV101 line=3
module main

type Size enum<i32> { Small: 1 Large: 1 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

type Color enum<text> { Red: "red" Rose: "red" }

fn main() -> i32 {
    return 0
}
```

Why: Parsing the value could not tell which variant is meant.

Fix: Give each variant its own value.

```ev run 1
module main

type Color enum<text> { Red: "red" Loud: "RED" }

fn main() -> i32 {
    if Color.Red != Color.Loud { return 1 }
    return 0
}
```

### enums.backing-literal

A literal that matches a backing value becomes that variant where the enum is expected.

```ev reject EV102 line=6
module main

type Size enum<i32> { Small: 1 Large: 9 }

fn main() -> i32 {
    let s Size = 5
    return 0
}
```

Why: No variant has the value 5.

Fix: Use the value of a variant, or its name.

```ev run 1
module main

type Size enum<i32> { Small: 1 Large: 9 }

fn largest() -> Size { return 9 }

fn main() -> i32 {
    let s Size = 9
    var t = Size.Small
    t = 9
    if s == Size.Large && t == Size.Large && largest() == Size.Large { return 1 }
    return 0
}
```

### enums.backing-literal-places

The same holds for a literal written as an argument, a record field, an element, a map key or a map value.

```ev reject EV102 line=8
module main

type Color enum<text> { Red: "red" Blue: "blue" }

fn isBlue(c Color) -> bool { return c == Color.Blue }

fn main() -> i32 {
    if isBlue("green") { return 1 }
    return 0
}
```

Why: No variant has the value `green`.

Fix: Use the value of a variant, or its name.

```ev run 1
module main

type Color enum<text> { Red: "red" Blue: "blue" }

type Car struct { Paint Color }

fn isBlue(c Color) -> bool { return c == Color.Blue }

fn main() -> i32 {
    let car = Car{Paint: "blue"}
    let colors = []Color{"blue"}
    let counts = map[Color]i32{"blue": 1}
    let named = map[text]Color{"a": "blue"}
    if !isBlue("blue") { return 2 }
    if car.Paint != Color.Blue || colors[0] != Color.Blue { return 3 }
    if counts[Color.Blue] != 1 || named["a"] != Color.Blue { return 4 }
    return 1
}
```

### enums.backing-variable

A variable of the backing type doesn't become an enum value, even when its value matches.

```ev reject EV102 line=7
module main

type Size enum<i32> { Small: 1 Large: 9 }

fn main() -> i32 {
    let n i32 = 9
    let s Size = n
    return 0
}
```

Why: The compiler can't know that the variable holds a declared value.

Fix: Parse it with `enums.TryParse` and check the result.

```ev run 1
module main

use std.enums

type Size enum<i32> { Small: 1 Large: 9 }

fn main() -> i32 {
    let n i32 = 9
    let s, ok = enums.TryParse(Size, n)
    if ok && s == Size.Large { return 1 }
    return 0
}
```

### enums.backing-compare

A backed enum compares with a value of its backing type, on either side. A value that no variant has is unequal to all of them.

```ev reject EV102 line=6
module main

type Color enum<text> { Red: "red" }

fn main() -> i32 {
    if Color.Red == 1 { return 1 }
    return 0
}
```

Why: The backing type is `text`.

Fix: Compare with a text value.

```ev run 1
module main

type Color enum<text> { Red: "red" }

fn main() -> i32 {
    let word = "red"
    if Color.Red == word && word == Color.Red && Color.Red != "green" { return 1 }
    return 0
}
```

### enums.parse

`enums.TryParse(Type, value)` returns the matching variant and `true`, or the first variant and `false`. The enum needs a backing type, and the value must have that type. Text matches only with the same case. Both results must be received.

```ev reject EV102 line=8
module main

use std.enums

type State enum { Waiting Ready }

fn main() -> i32 {
    let s, ok = enums.TryParse(State, 0)
    return 0
}
```

```ev reject EV102 line=8
module main

use std.enums

type Size enum<i32> { Small: 1 Large: 9 }

fn main() -> i32 {
    let s, ok = enums.TryParse(Size, "9")
    return 0
}
```

```ev reject EV102 line=8
module main

use std.enums

type Size enum<i32> { Small: 1 Large: 9 }

fn main() -> i32 {
    let s = enums.TryParse(Size, 5)
    return 0
}
```

Why: There must be a backing value of that type to look for. Without the flag, a failed parse looks like the first variant.

Fix: Declare a backing type, pass a value of it, and check the flag.

```ev run 1
module main

use std.enums

type Size enum<i32> { Small: 1 Large: 9 }

type Color enum<text> { Red: "red" }

fn main() -> i32 {
    let s, ok = enums.TryParse(Size, 9)
    let missed, found = enums.TryParse(Size, 5)
    let c, loud = enums.TryParse(Color, "RED")
    if ok && s == Size.Large && !found && missed == Size.Small && !loud { return 1 }
    return 0
}
```

### enums.defined

`enums.IsDefined(Type, value)` tells whether a variant has that backing value. The value must have the backing type.

```ev reject EV102 line=8
module main

use std.enums

type Size enum<i32> { Small: 1 Large: 9 }

fn main() -> i32 {
    if enums.IsDefined(Size, "9") { return 1 }
    return 0
}
```

Why: `Size` is backed by `i32`, not text.

Fix: Pass a value of the backing type.

```ev run 1
module main

use std.enums

type Size enum<i32> { Small: 1 Large: 9 }

fn main() -> i32 {
    if enums.IsDefined(Size, 9) && !enums.IsDefined(Size, 5) { return 1 }
    return 0
}
```

### enums.value

`enums.Value(member)` returns the backing value, in the backing type. A plain enum has none.

```ev reject EV102 line=8
module main

use std.enums

type State enum { Waiting Ready }

fn main() -> i32 {
    return enums.Value(State.Ready)
}
```

Why: `State` declares no backing values.

Fix: Declare a backing type and a value for each variant.

```ev run 7
module main

use std.enums

type State enum<i32> { Waiting: 4 Ready: 7 }

fn main() -> i32 {
    return enums.Value(State.Ready)
}
```

### enums.open-base

Only a text enum may be declared without variants. It is an open base that other enums extend.

```ev reject EV102 line=3
module main

type Scope enum {}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

type Scope enum<i32> {}

fn main() -> i32 {
    return 0
}
```

Why: Any other enum without variants has no values.

Fix: Declare a variant, or write `enum<text> {}` for an open base.

```ev run 12
module main

use std.enums

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s Scope = Reports.Read
    return i32(len(enums.Value(s)))
}
```

### enums.extension

An enum extends an open base by naming it in angle brackets. An enum that has variants can't be extended.

```ev reject EV102 line=5
module main

type Scope enum<text> { All: "all" }

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    return 0
}
```

Why: `Scope` has a variant, so its list is closed.

Fix: Leave the base empty and move its variants to an extension.

```ev run 1
module main

type Scope enum<text> {}

type Common enum<Scope> { All: "all" }

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s Scope = Reports.Read
    if s != Common.All { return 1 }
    return 0
}
```

### enums.extension-values

An extension declares at least one variant. All extensions of a base have different backing texts, and none is empty.

```ev reject EV102 line=5
module main

type Scope enum<text> {}

type Reports enum<Scope> {}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=7
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "read" }

type Files enum<Scope> { Read: "read" }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "" }

fn main() -> i32 {
    return 0
}
```

Why: A base value is recognized by its text, and empty text is the base's zero value.

Fix: Give every variant its own text, such as one that starts with the enum's name.

```ev run 1
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

type Files enum<Scope> { Read: "files.read" }

fn main() -> i32 {
    let a Scope = Reports.Read
    let b Scope = Files.Read
    if a != b { return 1 }
    return 0
}
```

### enums.widen

A variant of an extension fits where its base is expected: in an assignment, argument, result, comparison or element. A base value doesn't fit where the extension is expected, and a slice of the extension doesn't become a slice of the base.

```ev reject EV102 line=9
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s Scope = Reports.Read
    let r Reports = s
    return 0
}
```

```ev reject EV102 line=9
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let r = []Reports{Reports.Read}
    let s []Scope = r
    return 0
}
```

Why: The base value could come from another extension, and a shared slice could receive one.

Fix: Recover the variant with `enums.TryParse` and check the result. Declare a slice with the base as its element type.

```ev run 1
module main

use std.enums

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn pick() -> Scope { return Reports.Read }

fn check(s Scope) -> bool { return s == Reports.Read }

fn main() -> i32 {
    let items = []Scope{Reports.Read}
    let s Scope = Reports.Read
    let r, ok = enums.TryParse(Reports, enums.Value(s))
    if !ok || r != Reports.Read { return 0 }
    if check(pick()) && check(Reports.Read) && check(items[0]) { return 1 }
    return 0
}
```

### enums.base-value

A base value comes from an extension. The base's zero value has empty text. Base values compare by their text.

```ev reject EV102 line=8
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s Scope = "reports.read"
    return 0
}
```

Why: Text is not checked against the extensions, so it can't become a base value.

Fix: Name the variant of the extension.

```ev run 1
module main

use std.enums

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s Scope = Reports.Read
    var none Scope
    if s == Reports.Read && enums.Value(none) == "" { return 1 }
    return 0
}
```

### enums.base-switch

A `switch` on a base needs `default`.

```ev reject EV102 line=9
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s Scope = Reports.Read
    switch s {
    case Reports.Read:
        return 1
    }
    return 0
}
```

Why: Another module can add an extension, so the list of cases is never complete.

Fix: Add a `default` case.

```ev run 1
module main

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s Scope = Reports.Read
    switch s {
    case Reports.Read:
        return 1
    default:
        return 0
    }
}
```

### enums.base-parse

`enums.TryParse` and `enums.IsDefined` need an enum with variants, not an open base.

```ev reject EV102 line=10
module main

use std.enums

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let s, ok = enums.TryParse(Scope, "reports.read")
    return 0
}
```

```ev reject EV102 line=10
module main

use std.enums

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    if enums.IsDefined(Scope, "reports.read") { return 1 }
    return 0
}
```

Why: A base has no list of its own to search.

Fix: Name the extension.

```ev run 1
module main

use std.enums

type Scope enum<text> {}

type Reports enum<Scope> { Read: "reports.read" }

fn main() -> i32 {
    let r, ok = enums.TryParse(Reports, "reports.read")
    if ok && r == Reports.Read && enums.IsDefined(Reports, "reports.read") { return 1 }
    return 0
}
```

### enums.data

A variant can carry data in named, typed fields. A field name appears once in its variant.

```ev reject EV101 line=3
module main

type Game enum { Pending Tied(goals i32, goals i32) }

fn main() -> i32 {
    return 0
}
```

Why: Two fields of one variant have the same name.

Fix: Give each field its own name.

```ev run 23
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(2, 3)
    match g {
        Pending { return 0 }
        Tied(home, away) { return home * 10 + away }
    }
}
```

### enums.data-values

A variant with data takes one value for each field, in declaration order, with the field's type. A variant without data is written without parentheses.

```ev reject EV102 line=6
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(2)
    return 0
}
```

```ev reject EV102 line=6
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(2, "3")
    return 0
}
```

```ev reject EV102 line=6
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied
    return 0
}
```

```ev reject EV102 line=6
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Pending()
    return 0
}
```

Why: The values must match the declared fields exactly.

Fix: Give one value of the right type for each field, and drop empty parentheses.

```ev run 1
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(2, 3)
    if g != Game.Pending { return 1 }
    return 0
}
```

### enums.data-backing

An enum with a backing type can't have variants with data.

```ev reject EV102 line=3
module main

type Game enum<text> { Pending: "pending" Tied(home i32) }

fn main() -> i32 {
    return 0
}
```

Why: One backing value can't stand for every home score.

Fix: Remove the backing type, or move the data to a record.

```ev run 1
module main

type Game enum { Pending Tied(home i32) }

fn main() -> i32 {
    let g = Game.Pending
    if g == Game.Pending { return 1 }
    return 0
}
```

### enums.data-default

An enum with data also starts without a variant, whether or not its first variant has data. This holds for `var`, `make`, `new`, an omitted field, a fixed array and a missing map entry.

```ev run 4
module main

type Game enum { Won(points i32) Pending }

type Match struct { ID i32 Result Game }

fn main() -> i32 {
    var g Game
    let made = make([]Game, 1)
    let fresh = new(Game)
    let m = Match{ID: 1}
    var pair [2]Game
    let games = map[text]Game{}
    if !isNil(g) || !isNil(made[0]) || !isNil(*fresh) { return 1 }
    if !isNil(m.Result) || !isNil(pair[1]) || !isNil(games["a"]) { return 2 }
    g = Game.Won(0)
    if isNil(g) { return 3 }
    return 4
}
```

Nothing to reject: Every enum can start without a variant. `match` asks for the missing case where it matters.

### enums.data-lookup

The value of a two-result map lookup may hold no variant, also after a check that the key was found.

```ev reject EV102 line=9
module main

type Game enum { Won(points i32) Pending }

fn main() -> i32 {
    let games = map[text]Game{"a": Game.Won(7)}
    let g, found = games["a"]
    if !found { return 0 }
    match g {
        Won(points) { return points }
        Pending { return 0 }
    }
}
```

Why: The map can store an enum that never received a value.

Fix: Add a `nil` arm.

```ev run 7
module main

type Game enum { Won(points i32) Pending }

fn main() -> i32 {
    let games = map[text]Game{"a": Game.Won(7)}
    let g, found = games["a"]
    if !found { return 0 }
    match g {
        nil { return 1 }
        Won(points) { return points }
        Pending { return 0 }
    }
}
```

Tests: reject m75EnumsWithData/m75_enums_with_data_test.ev:TestM75Case7512MissingEntry

### enums.data-compare

`==` works on an enum with data only when one side names a variant without data.

```ev reject EV102 line=7
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 1)
    if g == Game.Tied(1, 1) { return 1 }
    return 0
}
```

```ev reject EV102 line=8
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Pending
    let h = Game.Pending
    if g == h { return 1 }
    return 0
}
```

Why: Comparing the variants says nothing about the data they carry.

Fix: Use `match` and compare the fields.

```ev run 1
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 1)
    if g != Game.Pending { return 1 }
    return 0
}
```

### enums.data-read

Only `match` reads an enum with data. It has no fields to select, and `switch` refuses it.

```ev reject EV102 line=7
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    return g.home
}
```

```ev reject EV102 line=7
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    switch g {
    case Game.Pending:
        return 0
    default:
        return 1
    }
}
```

Why: The field exists only in one of the variants.

Fix: Use `match`, which handles each variant.

```ev run 1
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Pending { return 0 }
        Tied(home, _) { return home }
    }
}
```

### enums.data-limits

An enum with data can't be a map key or an interpolated value, and `std.enums` doesn't accept it.

```ev reject EV102 line=6
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let m = map[Game]i32{}
    return 0
}
```

```ev reject EV102 line=7
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Pending
    let s = $"${g}"
    return 0
}
```

```ev reject EV102 line=8
module main

use std.enums

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let v = enums.Value(Game.Pending)
    return 0
}
```

Why: Each of these needs a plain or backed value, and the data has no such form.

Fix: Use `match` to get a key or a text for each variant.

```ev run 7
module main

type Game enum { Pending Tied(home i32, away i32) }

fn label(g Game) -> text {
    match g {
        nil { return "" }
        Pending { return "pending" }
        Tied(home, away) { return $"${home}-${away}" }
    }
}

fn main() -> i32 {
    let m = map[text]i32{label(Game.Tied(1, 2)): 7}
    return m["1-2"]
}
```

### enums.data-mut

A `mut` parameter can't be an enum with data.

```ev reject EV102 line=5
module main

type Game enum { Pending Tied(home i32, away i32) }

fn finish(g mut Game) {}

fn main() -> i32 {
    return 0
}
```

Why: The fields of a variant can't be assigned, so there is nothing to change in place.

Fix: Return the new value, or put the enum in a record and pass that as `mut`.

```ev run 1
module main

type Game enum { Pending Tied(home i32, away i32) }

type Match struct { Result Game }

fn finish(m mut Match) { m.Result = Game.Tied(1, 1) }

fn main() -> i32 {
    var m = Match{}
    finish(mut m)
    if m.Result != Game.Pending { return 1 }
    return 0
}
```

### enums.data-copy

An enum with data copies as a record does. Records and fixed arrays in its fields copy; slices, maps and pointers stay shared.

```ev run 155
module main

type Team struct { Points i32 Scores []i32 }

type Game enum { Pending Won(team Team, at *i32) }

fn main() -> i32 {
    var day i32 = 1
    var team = Team{Points: 1, Scores: []i32{1}}
    let g = Game.Won(team, &day)
    team.Points = 5
    team.Scores[0] = 5
    day = 5
    match g {
        Pending { return 0 }
        Won(t, at) { return t.Points * 100 + t.Scores[0] * 10 + *at }
    }
}
```

Nothing to reject: A copy is always allowed.

### enums.data-recursive

An enum with data can contain itself, directly, through a record or through a pointer, slice or map.

```ev run 6
module main

type Pair struct { Left Expr Right Expr }

type Expr enum { Num(n i32) Neg(e Expr) Add(p Pair) Sum(items []Expr) }

fn value(e Expr) -> i32 {
    match e {
        nil { return 0 }
        Num(n) { return n }
        Neg(inner) { return -value(inner) }
        Add(p) { return value(p.Left) + value(p.Right) }
        Sum(items) { return value(items[0]) }
    }
}

fn main() -> i32 {
    let three = Expr.Num(3)
    return value(Expr.Add(Pair{Left: Expr.Neg(Expr.Neg(three)), Right: Expr.Sum([]Expr{three})}))
}
```

Nothing to reject: A value without a variant ends the chain, so the type has no endless value.

### match.exhaustive

A `match` names every variant once, or has a `default` arm for the rest. It works on enums with and without data.

```ev reject EV102 line=7
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Tied(home, _) { return home }
    }
    return 0
}
```

```ev reject EV102 line=7
module main

type State enum { Waiting Ready }

fn main() -> i32 {
    let s = State.Ready
    match s {
        Waiting { return 1 }
    }
    return 0
}
```

```ev reject EV102 line=10
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Pending { return 0 }
        Tied(home, _) { return home }
        Tied(_, away) { return away }
    }
}
```

Why: A missing variant has no code to run, and a second arm for a variant could never run.

Fix: Write one arm for each variant, or add a `default` arm.

```ev run 7
module main

type Game enum { Pending Tied(home i32, away i32) }

type State enum { Waiting Ready }

fn main() -> i32 {
    let g = Game.Pending
    match g {
        Tied(home, _) { return home }
        default {}
    }
    let s = State.Ready
    match s {
        Waiting { return 1 }
        Ready { return 7 }
    }
}
```

### match.absent

A `match` on a value that may hold no variant also needs a `nil` or `default` arm, or an `isNil` check before it. That is every parameter, field, element, lookup and call result, and every `var`. A `nil` arm wins over `default`.

```ev reject EV102 line=6
module main

type Game enum { Pending Tied(home i32, away i32) }

fn points(g Game) -> i32 {
    match g {
        Pending { return 0 }
        Tied(home, _) { return home }
    }
}

fn main() -> i32 {
    return points(Game.Pending)
}
```

```ev reject EV102 line=8
module main

type Game enum { Pending Tied(home i32, away i32) }

fn first() -> Game { return Game.Pending }

fn main() -> i32 {
    match first() {
        Pending { return 0 }
        Tied(home, _) { return home }
    }
}
```

Why: The value may never have been set, and then no arm runs.

Fix: Add a `nil` arm, or return early with `if isNil(g)`.

```ev run 5612
module main

type Game enum { Pending Tied(home i32, away i32) }

fn points(g Game) -> i32 {
    match g {
        nil { return 5 }
        Tied(home, _) { return home }
        default { return 0 }
    }
}

fn away(g Game) -> i32 {
    if isNil(g) { return 6 }
    match g {
        Pending { return 0 }
        Tied(_, away) { return away }
    }
}

fn main() -> i32 {
    var g Game
    let unset = points(g) * 10 + away(g)
    g = Game.Tied(1, 2)
    return unset * 100 + points(g) * 10 + away(g)
}
```

### match.variant

An arm names a variant of the matched enum, without the name of the enum.

```ev reject EV101 line=8
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Pending
    match g {
        Game.Pending { return 1 }
        default { return 0 }
    }
}
```

```ev reject EV102 line=8
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Pending
    match g {
        Lost { return 1 }
        default { return 0 }
    }
}
```

Why: The value already determines the enum, and only its variants can occur.

Fix: Write the variant alone.

```ev run 1
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Pending
    match g {
        Pending { return 1 }
        default { return 0 }
    }
}
```

### match.fields

An arm gives one name for each field of its variant. `_` skips a field.

```ev reject EV102 line=9
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Pending { return 0 }
        Tied(home) { return home }
    }
}
```

```ev reject EV102 line=9
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Pending { return 0 }
        Tied { return 1 }
    }
}
```

Why: A missing name hides that the variant carries more data.

Fix: Name every field, or write `_` for one you don't need.

```ev run 2
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Pending { return 0 }
        Tied(_, away) { return away }
    }
}
```

### match.scope

The names in an arm exist only in that arm and can't be assigned.

```ev reject EV102 line=11
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Pending {}
        Tied(home, _) {}
    }
    return home
}
```

```ev reject EV102 line=10
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Pending { return 0 }
        Tied(home, _) {
            home = 5
            return home
        }
    }
}
```

Why: The other arms have no such value, and the name stands for the matched data.

Fix: Copy the value to a `var` declared outside the `match`.

```ev run 6
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    var goals i32 = 0
    match g {
        Pending {}
        Tied(home, _) { goals = home }
    }
    goals += 5
    return goals
}
```

### match.statement

`match` is a statement. It gives no value, and an arm has no condition and no pattern inside a pattern.

```ev reject EV102 line=7
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    let n = match g { Pending { 0 } Tied(home, _) { home } }
    return n
}
```

```ev reject EV101 line=8
module main

type Game enum { Pending Tied(home i32, away i32) }

fn main() -> i32 {
    let g = Game.Tied(1, 2)
    match g {
        Tied(home, _) if home > 0 { return home }
        default { return 0 }
    }
}
```

```ev reject EV101 line=10
module main

type Side enum { Left(n i32) Right }

type Move enum { Stay Step(to Side) }

fn main() -> i32 {
    let m = Move.Step(Side.Left(3))
    match m {
        Step(Left(n)) { return n }
        default { return 0 }
    }
}
```

Why: Each arm covers a whole variant, so the list of arms shows what is handled.

Fix: Assign or return in the arm, and test further inside it.

```ev run 3
module main

type Side enum { Left(n i32) Right }

type Move enum { Stay Step(to Side) }

fn main() -> i32 {
    let m = Move.Step(Side.Left(3))
    var n i32 = 0
    match m {
        Stay {}
        Step(to) {
            match to {
                nil {}
                Left(steps) { if steps > 0 { n = steps } }
                Right {}
            }
        }
    }
    return n
}
```

### match.value

`match` needs an enum or a `Result`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let n i32 = 1
    match n {
        default { return 1 }
    }
}
```

Why: A number has no variants.

Fix: Use `switch` or `if`.

```ev run 7
module main

fn main() -> i32 {
    let n i32 = 1
    switch n {
    case 1:
        return 7
    default:
        return 0
    }
}
```
