# 10 · Generics

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 10`. A failing rule records
a difference between the contract and the compiler.

### aliases.transparent

`alias type Name = Type` gives a type another name. Both names mean the same type.

```ev reject EV102 line=6
module main

alias type Items = []i32

fn main() -> i32 {
    let a Items = []text{"a"}
    return 0
}
```

```ev reject EV102 line=3
module main

alias type Items = Nope

fn main() -> i32 {
    return 0
}
```

Why: `Items` is `[]i32`, so it takes only that.

Fix: Use a value of the type that the alias names.

```ev run 41
module main

type Point struct { X i32 }

alias type Place = Point

alias type Items = []i32

fn read(p Point) -> i32 { return p.X }

fn main() -> i32 {
    let a Items = []i32{1}
    let b []i32 = a
    let p Place = Point{X: 4}
    return read(p) * 10 + b[0]
}
```

Tests: reject generics/m21/generics_test.ev:TestGenericDiagnostics

### aliases.spelling

An alias is declared with `alias type`.

```ev reject EV102 line=3
module main

type Items = []i32

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

alias Items = []i32

fn main() -> i32 {
    return 0
}
```

Why: `type` alone declares a new type, and the two must not be confused.

Fix: Write `alias type Items = []i32`.

```ev run 4
module main

alias type Items = []i32

fn main() -> i32 {
    let a Items = []i32{4}
    return a[0]
}
```

### aliases.word

`alias` is an ordinary name everywhere else.

```ev run 43
module main

fn alias(alias i32) -> i32 { return alias }

fn main() -> i32 {
    let n = alias(3)
    let alias = 4
    return alias * 10 + n
}
```

Nothing to reject: The word has a meaning only before `type`.

### aliases.simple

An alias can't name an integer type, `text`, `bool` or `char`.

```ev reject EV102 line=3
module main

alias type Id = i32

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

alias type Name = text

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

alias type Flag = bool

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

alias type Letter = char

fn main() -> i32 {
    return 0
}
```

Why: It would look checked, but accept any value of that type.

Fix: Declare a new type, such as `type Id i32`.

```ev run 4
module main

type Id i32

fn main() -> i32 {
    let id = Id(4)
    return i32(id)
}
```

### aliases.simple-argument

An alias can't stand for a simple type through its parameter either.

```ev reject EV102 line=6
module main

alias type Same<T> = T

fn main() -> i32 {
    let a Same<i32> = 4
    return a
}
```

Why: `Same<i32>` is another name for `i32`, which [aliases.simple](#aliasessimple) refuses.

Fix: Write `i32`, or declare a new type.

```ev run 45
module main

type Id i32

alias type Items<T> = []T

fn main() -> i32 {
    let a = Id(4)
    let b Items<i32> = []i32{5}
    return i32(a) * 10 + b[0]
}
```

### aliases.construct

The alias of a record, enum, slice or map makes values as the type itself does, also with `new` and `make`.

```ev run 46
module main

type Point struct { X i32 }

type Color enum { Red Blue }

alias type Place = Point

alias type Paint = Color

alias type Items = []i32

fn main() -> i32 {
    let p = Place{X: 4}
    let items = Items{5, 6}
    if Paint.Blue != Color.Blue { return 0 }
    return p.X * 10 + items[1]
}
```

```ev run 7
module main

type Point struct { X i32 }

alias type Place = Point

alias type Rows<T> = []T

alias type Ages = map[text]i32

fn main() -> i32 {
    let p = new(Place)
    p.X = 4
    let rows = make(Rows<text>, 2)
    let ages = make(Ages)
    ages["Ann"] = 1
    return p.X + i32(len(rows)) + ages["Ann"]
}
```

Nothing to reject: An alias is the same type, so whatever the type refuses is refused by that type's own rules.

### aliases.private-type

A public alias can't name a private record, enum, new type, alias or constraint of its module.

```ev reject EV102 line=5
module main

type point struct { X i32 }

alias type Pub = point

fn main() -> i32 {
    return 0
}
```

Why: Another module could then declare a value of a type that it can't make or read.

Fix: Make the type public, or the alias private.

```ev run 4
module main

type point struct { X i32 }

alias type place = point

fn main() -> i32 {
    let p = place{X: 4}
    return p.X
}
```

### aliases.parameters

An alias can take type parameters. Each use gives every argument.

```ev reject EV102 line=5
module main

alias type Test<T> = fn(T) -> bool

fn ask(test Test) -> bool { return test(4) }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

alias type Test<T> = fn(T) -> bool

fn ask(test Test<i32, i32>) -> bool { return test(4) }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=8
module main

alias type Test<T> = fn(T) -> bool

fn ask(test Test<i32>) -> bool { return test(4) }

fn main() -> i32 {
    if ask(fn(x text) -> bool { return true }) { return 1 }
    return 0
}
```

Why: Without the argument the type isn't complete, and with it the callback must match.

Fix: Give one argument for each parameter, and a value of that type.

```ev run 1
module main

alias type Test<T> = fn(T) -> bool

fn ask(test Test<i32>) -> bool { return test(4) }

fn main() -> i32 {
    if ask(fn(x i32) -> bool { return x == 4 }) { return 1 }
    return 0
}
```

### aliases.constraint

A constraint on the parameter of an alias holds for every use.

```ev reject EV102 line=6
module main

alias type Numbers<T: Integer> = []T

fn main() -> i32 {
    let a Numbers<text> = []text{"a"}
    return 0
}
```

Why: `text` isn't an integer type.

Fix: Use a type that the constraint allows.

```ev run 4
module main

alias type Numbers<T: Integer> = []T

fn main() -> i32 {
    let a Numbers<i32> = []i32{4}
    return a[0]
}
```

### aliases.cycle

An alias can't be defined through itself.

```ev reject EV102 line=3
module main

alias type First = Second

alias type Second = First

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

alias type Items = []Items

fn main() -> i32 {
    return 0
}
```

Why: Replacing the name by its type would never end.

Fix: End the chain at a type. Use a record for a type that contains itself.

```ev run 4
module main

alias type First = Second

alias type Second = []i32

fn main() -> i32 {
    let a First = []i32{4}
    return a[0]
}
```

### aliases.nested

An alias can be an argument of itself. That is not a cycle.

```ev run 4
module main

alias type Items<T> = []T

fn main() -> i32 {
    let a Items<Items<i32>> = [][]i32{[]i32{4}}
    return a[0][0]
}
```

Nothing to reject: `Items<Items<i32>>` ends at `[][]i32`. [Cycles](#aliasescycle) have their own rule.

### generics.function

A function declares type parameters in angle brackets after its name. Inside, a parameter is a type.

```ev reject EV101 line=3
module main

fn both<T, T>(a T, b T) -> T { return a }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

fn same<>(a i32) -> i32 { return a }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn same<T>(a T) -> T { return 1 }

fn main() -> i32 {
    return 0
}
```

Why: Each parameter needs its own name, and `T` can be another type than `i32`.

Fix: Name each parameter once, and return a value of type `T`.

```ev run 46
module main

fn swap<A, B>(a A, b B) -> (B, A) { return b, a }

fn pair<T>(a T) -> []T {
    let b T = a
    return []T{a, b}
}

fn main() -> i32 {
    let n, word = swap("ab", 4)
    return n * 10 + i32(len(word)) + pair(4)[1]
}
```

### generics.parameter-names

A type parameter can't have the name of a built-in type, or of a type in its package.

```ev reject EV102 line=3
module main

fn same<i32>(a i32) -> i32 { return a }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Post struct { X i32 }

fn same<Post>(a Post) -> Post { return a }

fn main() -> i32 {
    return 0
}
```

Why: A reader can't tell the parameter from the type.

Fix: Choose another name, such as `T`.

```ev run 4
module main

fn same<T>(a T) -> T { return a }

fn main() -> i32 {
    return same(4)
}
```

### generics.explicit

A call can write its type arguments after the name. Then it writes all of them, and the values must fit.

```ev reject EV102 line=6
module main

fn both<A, B>(a A, b B) -> A { return a }

fn main() -> i32 {
    return both<i32>(1, 2)
}
```

```ev reject EV102 line=6
module main

fn same<T>(a T) -> T { return a }

fn main() -> i32 {
    let a = same<text>(1)
    return 0
}
```

```ev reject EV102 line=6
module main

fn same(a i32) -> i32 { return a }

fn main() -> i32 {
    return same<i32>(1)
}
```

Why: An argument is missing, has another type, or belongs to a function that takes none.

Fix: Write one type for each parameter, or leave all of them out.

```ev run 40
module main

fn both<A, B>(a A, b B) -> A { return a }

fn none<T>() -> []T { return []T{} }

fn main() -> i32 {
    return both<i32, text>(4, "a") * 10 + i32(len(none<text>()))
}
```

### generics.inferred

Arguments that are left out come from the types of the values and callbacks. The expected result isn't used.

```ev reject EV102 line=6
module main

fn none<T>() -> []T { return []T{} }

fn main() -> i32 {
    let a []i32 = none()
    return 0
}
```

```ev reject EV102 line=6
module main

fn same<T>(a T) -> T { return a }

fn main() -> i32 {
    let a = same(nil)
    return 0
}
```

```ev reject EV102 line=6
module main

fn both<T>(a T, b T) -> T { return a }

fn main() -> i32 {
    let a = both(1, "a")
    return 0
}
```

```ev reject EV102 line=6
module main

fn apply<A, R>(a A, f fn(A) -> R) -> R { return f(a) }

fn main() -> i32 {
    return apply(4, fn(s text) -> i32 { return 1 })
}
```

Why: No value tells the type, or two values disagree.

Fix: Write the type arguments, or pass values that agree.

```ev run 45
module main

fn none<T>() -> []T { return []T{} }

fn apply<A, R>(a A, f fn(A) -> R) -> R { return f(a) }

fn get<V>(m map[text]V, key text) -> V { return m[key] }

fn main() -> i32 {
    let n = apply("abcd", fn(s text) -> i32 { return i32(len(s)) })
    return n * 10 + get(map[text]i32{"a": 5}, "a") + i32(len(none<i32>()))
}
```

### generics.no-widening

Inference doesn't widen an integer to make two arguments agree.

```ev reject EV102 line=8
module main

fn last<T>(a T, b T) -> T { return b }

fn main() -> i32 {
    let small i8 = 5
    let big i64 = 4
    return i32(last(big, small))
}
```

Why: The two arguments ask for different types.

Fix: Write the type argument, or convert one value.

```ev run 54
module main

fn last<T>(a T, b T) -> T { return b }

fn main() -> i32 {
    let small i8 = 5
    let big i64 = 4
    return i32(last<i64>(big, small)) * 10 + i32(last(small, i8(big)))
}
```

### generics.values

A generic function with written arguments is a function value.

```ev reject EV102 line=8
module main

fn same<T>(a T) -> T { return a }

fn apply(f fn(i32) -> i32) -> i32 { return f(4) }

fn main() -> i32 {
    return apply(same)
}
```

```ev reject EV102 line=6
module main

fn same<T>(a T) -> T { return a }

fn main() -> i32 {
    let f fn(text) -> text = same<i32>
    return 0
}
```

Why: Without arguments the function has no single type.

Fix: Write the arguments, such as `same<i32>`.

```ev run 45
module main

fn same<T>(a T) -> T { return a }

fn apply(f fn(i32) -> i32) -> i32 { return f(4) }

fn main() -> i32 {
    let f = same<i32>
    return apply(same<i32>) * 10 + f(5)
}
```

### generics.nested-brackets

Closing brackets of nested arguments can stand together, as in `Box<Box<i32>>`. `>>` between numbers still shifts.

```ev reject EV101 line=6
module main

type Box<T> struct { V T }

fn main() -> i32 {
    let a Box<Box<i32> = Box{V: Box{V: 4}}
    return a.V.V
}
```

```ev reject EV101 line=6
module main

type Box<T> struct { V T }

fn main() -> i32 {
    let a = Box<Box<i32>{V: Box{V: 4}}
    return 0
}
```

Why: Each opening bracket needs a closing one.

Fix: Close every bracket.

```ev run 44
module main

type Box<T> struct { V T }

fn main() -> i32 {
    let a Box<Box<i32>> = Box{V: Box{V: 4}}
    return a.V.V * 10 + 16 >> 2
}
```

### generics.no-type-of-types

A type parameter can't take arguments itself.

```ev reject EV102 line=3
module main

fn count<F>(a F<i32>) -> i32 { return 1 }

fn main() -> i32 {
    return 0
}
```

Why: `F` stands for a complete type.

Fix: Use the whole type as the parameter.

```ev run 1
module main

type Box<T> struct { V T }

fn count<F>(a F) -> i32 { return 1 }

fn main() -> i32 {
    return count(Box{V: 4})
}
```

### generics.operations

Without a constraint, a value of a type parameter can be stored, passed and returned. Operations on it need a constraint.

```ev reject EV102 line=3
module main

fn add<T>(a T, b T) -> T { return a + b }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn less<T>(a T, b T) -> bool { return a < b }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn first<T>(a T) -> i32 { return a[0] }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn read<T>(a T) -> i32 { return a.X }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn empty<T>(a T) -> T { return nil }

fn main() -> i32 {
    return 0
}
```

Why: `T` can be a type without this operation. The function is checked even when nothing calls it.

Fix: Add a constraint, or take a callback that does the work.

```ev run 42
module main

fn add<T: Integer>(a T, b T) -> T { return a + b }

fn with<T>(a T, b T, f fn(T, T) -> T) -> T { return f(a, b) }

fn main() -> i32 {
    let word = with("a", "b", fn(a text, b text) -> text { return a + b })
    return add(1, 3) * 10 + i32(len(word))
}
```

### generics.conversion

A value of a type parameter converts only when every type it can stand for does.

```ev reject EV102 line=3
module main

fn number<T>(a T) -> i64 { return i64(a) }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn number<T: text | i32>(a T) -> i64 { return i64(a) }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn word<T>(a T) -> text { return text(a) }

fn main() -> i32 {
    return 0
}
```

Why: `T` can be a text or a record, which isn't a number.

Fix: Give `T` a constraint such as `Integer`.

```ev run 200
module main

fn number<T: Integer>(a T) -> i64 { return i64(a) }

fn main() -> i32 {
    let a u8 = 200
    return i32(number(a))
}
```

### generics.copy

A stored `T` copies when it is a record, an enum with data or a fixed array, also inside a type such as `Box<T>`. A slice, map or pointer stays shared.

```ev run 12345
module main

type Point struct { X i32 }

type Box<T> struct { V T }

fn twice<T>(a T) -> []T { return []T{a, a} }

fn boxes<T>(a T) -> []Box<T> {
    let box = Box{V: a}
    return []Box<T>{box, box}
}

fn keep<T>(a T) -> fn() -> T { return fn() -> T { return a } }

fn main() -> i32 {
    let points = twice(Point{X: 1})
    points[0].X = 5
    let held = boxes(Point{X: 2})
    held[0].V.X = 5
    let pairs = twice([1]i32{3})
    pairs[0][0] = 5
    var p = Point{X: 4}
    let later = keep(p)
    p.X = 5
    let shared = twice([]i32{0})
    shared[0][0] = 5
    return points[1].X * 10000 + held[1].V.X * 1000 + pairs[1][0] * 100 + later().X * 10 + shared[1][0]
}
```

Nothing to reject: The copy follows the concrete type, as it does outside generic code. No program is refused for it.

### generics.zero

`var x T` holds the zero value of the type that `T` stands for. So does an element that `make([]T, n)` fills and a missing entry of a `map[text]T`, also when `T` is a fixed array.

```ev run 4
module main

type Color enum { Red Blue }

fn zero<T>() -> T {
    var x T
    return x
}

fn main() -> i32 {
    if zero<text>() != "" || !isNil(zero<Color>()) || *zero<*i32>() != 0 { return 0 }
    return zero<i32>() + 4
}
```

```ev run 4
module main

fn first<T>() -> T {
    let items = make([]T, 1)
    return items[0]
}

fn missing<T>() -> T {
    let found = make(map[text]T)
    return found["x"]
}

fn main() -> i32 {
    var pair = first<[2]i32>()
    pair[0] = 9
    let other = missing<[2]i32>()
    return pair[0] + first<[2]i32>()[1] + other[1] - 5
}
```

Nothing to reject: Every type has a zero value.

### generics.new

Generic code can write `new(T)`. It gives a pointer to the zero of the actual type.

```ev run 4
module main

fn fresh<T>() -> *mut T { return new(T) }

fn main() -> i32 {
    let p = fresh<i32>()
    let before = *p
    *p = 4
    return before * 10 + *p
}
```

Nothing to reject: It is an additional form.

### constraints.integer

`Integer` allows every integer type and nothing else. Arithmetic then uses the width of the type that `T` stands for, so its overflow stops the program.

```ev reject EV102 line=6
module main

fn next<T: Integer>(a T) -> T { return a + 1 }

fn main() -> i32 {
    let a = next("a")
    return 0
}
```

```ev reject EV102 line=8
module main

type Id i32

fn next<T: Integer>(a T) -> T { return a + 1 }

fn main() -> i32 {
    let a = next(Id(4))
    return 0
}
```

```ev reject EV102 line=3
module main

fn most<T: Integer>(a T) -> T { return a + 300 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn negative<T: Integer>(a T) -> T { return -a }

fn main() -> i32 {
    return 0
}
```

Why: Text and new types aren't integer types. `T` can be a `u8`, which holds neither 300 nor a negative number.

Fix: Pass an integer, and use only numbers that every integer type holds.

```ev run 5
module main

fn next<T: Integer>(a T) -> T { return a + 1 }

fn main() -> i32 {
    let a u8 = 4
    let b i64 = 5000000000
    if next(b) != 5000000001 { return 0 }
    return i32(next(a))
}
```

Tests: reject m71IntegerTypes/m71_integer_types_test.ev:TestM71Case7151GenericsAndEnums

### constraints.mixed-widths

A `T` and another integer type don't mix when neither holds every value of the other.

```ev reject EV102 line=3
module main

fn add<T: Integer, U: Integer>(a T, b U) -> T { return a + b }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn add<T: Integer>(a T, b i64) -> T { return a + b }

fn main() -> i32 {
    return 0
}
```

Why: `T` can be narrower than the other type, and then the result may not fit.

Fix: Take both values as `T`, or convert one side.

```ev run 4
module main

fn add<T: Integer>(a T, b T) -> T { return a + b }

fn main() -> i32 {
    return add(1, 3)
}
```

### constraints.declaration

`constraint Name = A | B` names the types that a parameter allows. It has at least one member, and can use other constraints, also later ones. A constraint isn't a type.

```ev reject EV101 line=4
module main

constraint Small =
constraint Large = i64

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=8
module main

constraint Small = i32 | text

fn same<T: Small>(a T) -> T { return a }

fn main() -> i32 {
    let a = same(true)
    return 0
}
```

```ev reject EV102 line=6
module main

constraint Small = i32 | text

fn main() -> i32 {
    let a Small = 1
    return 0
}
```

Why: Each use of `T` is one of the named types, and a value has one type.

Fix: Name the types that are allowed, and use the constraint after a type parameter.

```ev run 45
module main

constraint Any = Small | Point

constraint Small = i32 | text

type Point struct { X i32 }

fn same<T: Any>(a T) -> T { return a }

fn main() -> i32 {
    if same("a") != "a" { return 0 }
    return same(4) * 10 + same(Point{X: 5}).X
}
```

### constraints.exact

A type argument is exactly one of the members. Nothing converts or widens to fit, and a new type isn't its base.

```ev reject EV102 line=7
module main

fn same<T: i64>(a T) -> T { return a }

fn main() -> i32 {
    let a i32 = 4
    return i32(same(a))
}
```

```ev reject EV102 line=8
module main

type Id i32

fn same<T: i32>(a T) -> T { return a }

fn main() -> i32 {
    return i32(same(Id(4)))
}
```

Why: `i32` isn't `i64`, and `Id` isn't `i32`.

Fix: Convert the value first, or add the type to the constraint.

```ev run 45
module main

type Id i32

fn same<T: i64 | Id>(a T) -> T { return a }

fn main() -> i32 {
    let a i32 = 4
    return i32(same(i64(a))) * 10 + i32(same(Id(5)))
}
```

### constraints.inline

A parameter can list its types directly, as in `<T: i32 | text>`.

```ev reject EV102 line=6
module main

fn same<T: i32 | text>(a T) -> T { return a }

fn main() -> i32 {
    let a = same(true)
    return 0
}
```

```ev reject EV102 line=3
module main

fn same<T: i32 | Nope>(a T) -> T { return a }

fn main() -> i32 {
    return 0
}
```

Why: `bool` isn't listed, and `Nope` isn't a type.

Fix: Pass a type from the list, or add it.

```ev run 4
module main

constraint Word = text

fn same<T: Integer | Word>(a T) -> T { return a }

fn main() -> i32 {
    if same("a") != "a" { return 0 }
    return same(4)
}
```

### constraints.cycle

A constraint that a function uses can't contain itself or an unknown name.

```ev reject EV102 line=7
module main

constraint First = Second

constraint Second = First

fn same<T: First>(a T) -> T { return a }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

constraint First = Nope | i32

fn same<T: First>(a T) -> T { return a }

fn main() -> i32 {
    return 0
}
```

Why: The list of types would never end, or would name nothing.

Fix: End every constraint at types.

```ev run 4
module main

constraint First = Second

constraint Second = i32

fn same<T: First>(a T) -> T { return a }

fn main() -> i32 {
    return same(4)
}
```

### constraints.unused

The same holds for a constraint that nothing uses.

```ev reject EV102 line=3
module main

constraint Number = Nope

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

constraint Number = Number

fn main() -> i32 {
    return 0
}
```

Why: A package could publish a constraint that nobody can use.

Fix: Name a type that exists.

```ev run 4
module main

constraint Number = i32

fn main() -> i32 {
    return 4
}
```

### constraints.repeated-member

A constraint lists each type once.

```ev reject EV102 line=3
module main

constraint Small = i32 | i32

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn same<T: text | text>(a T) -> T { return a }

fn main() -> i32 {
    return 0
}
```

Why: The second one adds nothing, so it is probably a mistake for another type.

Fix: Remove it, or write the type that you meant.

```ev run 4
module main

constraint Small = i32 | text

fn same<T: Small>(a T) -> T { return a }

fn main() -> i32 {
    return same(4)
}
```

### constraints.overlap

Named constraints that share a type can be combined. The shared type counts once.

```ev reject EV102 line=11
module main

constraint Key = i32 | text

constraint Flag = i32 | bool

fn same<T: Key | Flag>(a T) -> T { return a }

fn main() -> i32 {
    let a i64 = 4
    return i32(same(a))
}
```

Why: Neither constraint contains `i64`.

Fix: Convert the value, or add its type to a constraint.

```ev run 4
module main

constraint Key = i32 | text

constraint Flag = i32 | bool

fn same<T: Key | Flag>(a T) -> T { return a }

fn main() -> i32 {
    if !same(true) || same("a") != "a" { return 0 }
    return same(4)
}
```

### constraints.operations

A generic function can use an operation only when every allowed type has it.

```ev reject EV102 line=3
module main

fn add<T: i32 | bool>(a T, b T) -> T { return a + b }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn same<T>(a T, b T) -> bool { return a == b }

fn main() -> i32 {
    return 0
}
```

Why: Two `bool` values can't be added, and some types don't compare.

Fix: Leave out the types without the operation.

```ev run 4
module main

fn add<T: i32 | i64>(a T, b T) -> T { return a + b }

fn same<T: i64 | text>(a T, b T) -> bool { return a == b }

fn main() -> i32 {
    if !same("a", "a") { return 0 }
    return add(1, 3)
}
```

### constraints.different-operations

An operator that every allowed type has can be used, also when it means something else for each. With `T: i32 | text`, `+` adds numbers and joins text. A `T` can be joined to text when every allowed type is text or an integer.

```ev reject EV102 line=3
module main

fn subtract<T: i32 | text>(a T, b T) -> T { return a - b }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

fn add<T: char | i32>(a T, b T) -> T { return a + b }

fn main() -> i32 {
    return 0
}
```

Why: Text has no `-`.

Fix: Use an operator that every type has, or leave out the types without it.

```ev run 42
module main

fn add<T: i32 | text>(a T, b T) -> T { return a + b }

fn twice<T: i32 | text>(a T) -> T {
    var total = a
    total += a
    return total
}

fn less<T: i32 | text>(a T, b T) -> bool { return a < b }

fn label<T: i32 | text>(a T) -> text { return "v" + a }

fn main() -> i32 {
    if label(4) != "v4" || label("x") != "vx" { return 0 }
    if add<text>("hello ", "world") != "hello world" { return 0 }
    if twice("ab") != "abab" || twice(4) != 8 { return 0 }
    if !less("a", "b") || less(2, 1) { return 0 }
    return add<i32>(40, 2)
}
```

### constraints.forwarding

A generic function passes its `T` on only when the other function allows every type that `T` can be.

```ev reject EV102 line=5
module main

fn inner<T: i32>(a T) -> T { return a }

fn outer<T: i32 | text>(a T) -> T { return inner(a) }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

fn inner<T: Integer>(a T) -> T { return a }

fn outer<T>(a T) -> T { return inner(a) }

fn main() -> i32 {
    return 0
}
```

Why: `outer` allows types that `inner` refuses.

Fix: Give the outer function the same or a narrower constraint.

```ev run 4
module main

fn inner<T: i32 | text>(a T) -> T { return a }

fn outer<T: i32>(a T) -> T { return inner(a) }

fn main() -> i32 {
    return outer(4)
}
```

### generic-types.declaration

A record, or an enum with data, can take type parameters. Every parameter is used by a field, and a generic enum has a variant with data.

```ev reject EV102 line=3
module main

type Box<T> struct { N i32 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

type Opt<T, U> enum { None Some(v T) }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

type Color<T> enum { Red Blue }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

type Two<T, T> struct { V T }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=3
module main

type Id<T> i32

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

type Code<T> enum<i32> { Some(v T) }

fn main() -> i32 {
    return 0
}
```

Why: A parameter without a use says nothing, and the other kinds of types hold no `T`.

Fix: Remove the parameter, or use it in a field.

```ev run 45
module main

type Box<T> struct { V T }

type Opt<T> enum { None Some(v T) }

fn main() -> i32 {
    let box = Box<i32>{V: 4}
    match Opt<i32>.Some(5) {
        None { return 0 }
        Some(v) { return box.V * 10 + v }
    }
}
```

### generic-types.arguments

A type position, such as a parameter or a field, writes one argument for each parameter. Only a generic type takes arguments.

```ev reject EV102 line=5
module main

type Box<T> struct { V T }

fn read(a Box) -> i32 { return 1 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Box<T> struct { V T }

type Outer struct { B Box }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Box<T> struct { V T }

fn read(a Box<i32, i32>) -> i32 { return 1 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Point struct { X i32 }

fn read(a Point<i32>) -> i32 { return a.X }

fn main() -> i32 {
    return 0
}
```

Why: The arguments are part of the type.

Fix: Write every argument, such as `Box<i32>`.

```ev run 4
module main

type Box<T> struct { V T }

type Outer struct { B Box<i32> }

fn read(a Box<i32>) -> i32 { return a.V }

fn main() -> i32 {
    return read(Outer{B: Box{V: 4}}.B)
}
```

### generic-types.construction

A literal or variant writes its arguments, or takes them from the expected type, or else from the values.

```ev reject EV102 line=6
module main

type Bag<T> struct { N i32 Items []T }

fn main() -> i32 {
    let a = Bag{N: 1}
    return 0
}
```

```ev reject EV102 line=6
module main

type Opt<T> enum { None Some(v T) }

fn main() -> i32 {
    let a = Opt.None
    return 0
}
```

```ev reject EV102 line=6
module main

type Box<T> struct { V T }

fn main() -> i32 {
    let a = Box<i32>{V: "a"}
    return 0
}
```

```ev reject EV102 line=6
module main

type Opt<T> enum { None Some(v T) }

fn main() -> i32 {
    let a = Opt<i32>.Some("a")
    return 0
}
```

```ev reject EV102 line=6
module main

type Two<T> struct { A T B T }

fn main() -> i32 {
    let a = Two{A: 1, B: "a"}
    return 0
}
```

Why: Nothing tells the type, or a value disagrees with it.

Fix: Write the arguments, or declare the type of the variable.

```ev run 456
module main

type Bag<T> struct { N i32 Items []T }

type Opt<T> enum { None Some(v T) }

fn main() -> i32 {
    let a Bag<text> = Bag{N: 4}
    let b = Bag{N: 5, Items: []i32{6}}
    let none = Opt<i32>.None
    if none != Opt<i32>.None { return 0 }
    return a.N * 100 + b.N * 10 + b.Items[0]
}
```

### generic-types.identity

Two uses are the same type when their arguments are equal, in every module and through aliases. Otherwise they are different types.

```ev reject EV102 line=7
module main

type Box<T> struct { V T }

fn main() -> i32 {
    let a = Box{V: "a"}
    let b Box<i32> = a
    return 0
}
```

```ev reject EV102 line=7
module main

type Opt<T> enum { None Some(v T) }

fn main() -> i32 {
    let a Opt<text> = Opt.Some("a")
    let b Opt<i32> = a
    return 0
}
```

Why: `Box<text>` holds a text, and `Box<i32>` holds a number.

Fix: Build a value with the arguments that are needed.

```ev run 4
module main

type Box<T> struct { V T }

alias type Number = Box<i32>

fn main() -> i32 {
    let a Number = Box{V: 4}
    let b Box<i32> = a
    if a != b { return 0 }
    return b.V
}
```

Tests: accept m78GenericTypes/m78_generic_types_test.ev:TestM78Case7803Modules

### generic-types.constraint

A constraint on a parameter holds wherever the type is used.

```ev reject EV102 line=6
module main

type Total<T: Integer> struct { V T }

fn main() -> i32 {
    let a = Total{V: "a"}
    return 0
}
```

```ev reject EV102 line=5
module main

type Total<T: Integer> struct { V T }

fn read(a Total<text>) -> i32 { return 1 }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=5
module main

type Total<T: Integer> struct { V T }

fn read<T>(a Total<T>) -> i32 { return 1 }

fn main() -> i32 {
    return 0
}
```

Why: `text` isn't an integer type, and a `T` without a constraint could be one.

Fix: Use an allowed type, and repeat the constraint in a generic function.

```ev run 5
module main

type Total<T: Integer> struct { V T }

fn next<T: Integer>(a Total<T>) -> T { return a.V + 1 }

fn main() -> i32 {
    return next(Total{V: 4})
}
```

### generic-types.functions

A generic function can take, build, match and return a generic type, and infers through it.

```ev reject EV102 line=5
module main

type Box<T> struct { V T }

fn wrap<T>(a T) -> Box<T> { return Box{V: 1} }

fn main() -> i32 {
    return 0
}
```

Why: `T` can be another type than `i32`.

Fix: Build the value from a `T`.

```ev run 42
module main

type Opt<T> enum { None Some(v T) }

fn wrap<T>(a T) -> Opt<T> { return Opt.Some(a) }

fn read<T>(a Opt<T>, other T) -> T {
    match a {
        nil { return other }
        None { return other }
        Some(v) { return v }
    }
}

fn main() -> i32 {
    return read(wrap(4), 1) * 10 + read(Opt<i32>.None, 2)
}
```

### generic-types.recursion

A generic type can contain itself through a slice, map or pointer, with its parameters passed on unchanged.

```ev reject EV102 line=3
module main

type Tree<T> struct { Value T Next Tree<T> }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

type Tree<T> struct { Value T Next []Tree<[]T> }

fn main() -> i32 {
    return 0
}
```

Why: The first has no end, and the second needs a new type at every level.

Fix: Use `[]Tree<T>` or `?*Tree<T>`.

```ev run 3
module main

type Tree<T> struct { Value T Children []Tree<T> }

fn count<T>(tree Tree<T>) -> i32 {
    var total i32 = 1
    for var i = 0; i < len(tree.Children); i++ { total += count(tree.Children[i]) }
    return total
}

fn main() -> i32 {
    let leaf = Tree{Value: "b"}
    return count(Tree{Value: "a", Children: []Tree<text>{leaf, leaf}})
}
```
