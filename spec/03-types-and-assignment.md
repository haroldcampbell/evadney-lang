# 03 · Types and assignment

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 3`. A failing rule records
a difference between the contract and the compiler.

### types.signed-word

An `i32` holds integers from −2,147,483,648 through 2,147,483,647.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n i32 = 2147483648
    return 0
}
```

Why: The positive limit is one below 2³¹.

Fix: Use `i64` for values above the limit.

```ev run 1
module main

fn main() -> i32 {
    let n i64 = 2147483648
    return i32(n - 2147483647)
}
```

### types.signed-long

An `i64` holds signed integers from −2⁶³ through 2⁶³−1.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n i64 = 9223372036854775808
    return 0
}
```

Why: The positive literal exceeds the signed range.

Fix: Use `u64` when the full domain is nonnegative.

```ev run 1
module main

fn main() -> i32 {
    let n u64 = 9223372036854775808
    return i32(n >> 63)
}
```

### types.byte

`byte` and `u8` name the same unsigned eight-bit type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let b byte = 256
    return 0
}
```

Why: 256 exceeds the byte range of 0 through 255.

Fix: Choose a wider type for 256. Keep individual byte values within range.

```ev run 255
module main

fn main() -> i32 {
    let b byte = 255
    let n u8 = b
    return n
}
```

### types.boolean

A `bool` holds `true` or `false`. Conditions require a boolean.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if 1 { return 1 }
}
```

Why: An integer does not express a boolean condition.

Fix: Compare the number with zero if the intent is to test for a nonzero value.

```ev run 1
module main

fn main() -> i32 {
    if 1 != 0 { return 1 }
    return 0
}
```

### types.character

A character literal represents one ASCII character or a supported escape.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let c char = 'ab'
    return i32(c)
}
```

Why: Two characters cannot fit in one character literal.

Fix: Use double quotes for a sequence, or single quotes for one character.

```ev run 1
module main

fn main() -> i32 {
    let c char = 'a'
    if c == 'a' { return 1 }
    return 0
}
```

### types.text

`text` stores bytes. Its length counts bytes.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word text = 'a'
    return 0
}
```

Why: A character literal has type `char`.

Fix: Use a double-quoted text literal for a string.

```ev run 2
module main

fn main() -> i32 {
    let word text = "é"
    return i32(len(word))
}
```

### types.any-name

`any` is an ordinary name. It has no built-in type meaning.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let any any = 7
    return 0
}
```

Why: No type called `any` was declared.

Fix: Give the binding a concrete type. For alternatives, declare an enum with data.

```ev run 7
module main

fn main() -> i32 {
    let any i32 = 7
    return any
}
```

### types.inner-types

Collection elements, pointer targets and function results must match exactly when converting to a container of `interface`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let xs = []text{"a"}
    let ys []interface = xs
    return 0
}
```

Why: An entire slice cannot be reinterpreted as a slice of interface values.

Fix: Construct a new slice and store each supported value separately.

```ev run 1
module main

fn main() -> i32 {
    let xs = []text{"a"}
    let ys = []interface{xs[0]}
    return i32(len(ys))
}
```

Tests: reject m82NilAndInterface/m82_nil_interface_test.ev:TestM82Case8230InnerTypes

### types.nil-destinations

Optional pointers, slices, maps, functions and records can hold `nil`. Numbers cannot.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n i32 = nil
    return 0
}
```

Why: An integer needs a numeric value.

Fix: Use zero for a numeric zero. Model absence explicitly when zero is meaningful.

```ev run 0
module main

fn main() -> i32 {
    let n i32 = 0
    return n
}
```

Tests: accept m82NilAndInterface/m82_nil_interface_test.ev:TestM82Case8220NilAllowed

Tests: reject m82NilAndInterface/m82_nil_interface_test.ev:TestM82Case8221NilRefused

### types.nil-context

`nil` needs a destination that supplies its type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let xs = nil
    return 0
}
```

Why: The initializer alone does not specify which type is absent.

Fix: Annotate the binding with the intended nullable type.

```ev run 0
module main

fn main() -> i32 {
    let xs []i32 = nil
    return i32(len(xs))
}
```

### types.interface

A single managed reference can become an `interface`. A scalar cannot.

```ev reject EV102 line=6
module main

type Box struct { N i32 }

fn main() -> i32 {
    let x interface = 7
    return 0
}
```

Why: An integer has no managed reference to store.

Fix: Wrap the number in a record if the interface needs to carry it.

```ev run 7
module main

type Box struct { N i32 }

fn main() -> i32 {
    let x interface = Box{N: 7}
    if typeName(x) == "Box" { return 7 }
    return 0
}
```

Tests: accept m82NilAndInterface/m82_nil_interface_test.ev:TestM82Case8231InterfaceRoutes

Tests: accept m82NilAndInterface/m82_nil_interface_test.ev:TestM82Case8233InterfaceArguments

### types.named-record

A record type is identified by its declaration.

```ev reject EV102 line=8
module main

type A struct { N i32 }
type B struct { N i32 }

fn main() -> i32 {
    let a = A{N: 7}
    let b B = a
    return 0
}
```

Why: Two records with identical fields still have different types.

Fix: Construct the intended record and copy the fields explicitly.

```ev run 7
module main

type A struct { N i32 }
type B struct { N i32 }

fn main() -> i32 {
    let a = A{N: 7}
    let b B = B{N: a.N}
    return b.N
}
```

### types.imported-name

A type from another module is written with its module name.

```ev reject EV102 line=6
module main

use std.json

fn main() -> i32 {
    let limits Limits = json.DefaultLimits()
    return 0
}
```

Why: Importing a module does not add its types to the local names.

Fix: Put the module name before the type name.

```ev run 1
module main

use std.json

fn main() -> i32 {
    let limits json.Limits = json.DefaultLimits()
    if limits == json.DefaultLimits() { return 1 }
    return 0
}
```

### types.array-length

A fixed array's length is part of its type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let xs [3]i32 = [2]i32{1, 2}
    return i32(len(xs))
}
```

Why: A two-element array cannot be assigned to a three-element array.

Fix: Use the actual length or construct the extra element.

```ev run 2
module main

fn main() -> i32 {
    let xs [2]i32 = [2]i32{1, 2}
    return xs[1]
}
```

### types.slice

`[]T` has a variable length and a fixed element type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let xs []i32 = []i32{1, "2"}
    return 0
}
```

Why: The second element has the wrong type.

Fix: Choose one element type and provide values of that type.

```ev run 2
module main

fn main() -> i32 {
    let xs []i32 = []i32{1, 2}
    return i32(len(xs))
}
```

### types.map

A map has a declared key type and value type. A lookup requires a compatible key.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 7}
    return m[1]
}
```

Why: An integer cannot index a map keyed by text.

Fix: Supply the corresponding text key or change the map declaration.

```ev run 7
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 7}
    return m["a"]
}
```

### types.map-key

A map key must have a comparable type. `text`, `bool`, integers and enums qualify. Records, arrays, slices, maps, pointers and functions do not.

```ev reject EV102 line=6
module main

type City struct { Name text }

fn main() -> i32 {
    let m = map[City]i32{}
    return 0
}
```

Why: A record cannot serve as a map key, even though two records can be compared with `==`.

Fix: Key the map by a field that identifies the record.

```ev run 7
module main

type City struct { Name text }

fn main() -> i32 {
    let home = City{Name: "a"}
    let m = map[text]i32{"a": 7}
    return m[home.Name]
}
```

### types.pointer

`&` takes the address of a mutable local. `*T` permits reading the pointed value.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let n i32 = 7
    let p *i32 = &n
    return 0
}
```

Why: An immutable binding cannot supply this address.

Fix: Declare the addressed storage with `var`. Use a value directly when no pointer is needed.

```ev run 7
module main

fn main() -> i32 {
    var n i32 = 7
    let p *i32 = &n
    return *p
}
```

### types.function

A function type includes its parameter types and its result, if present.

```ev reject EV102 line=6
module main

fn same(x i32) -> i32 { return x }

fn main() -> i32 {
    let f fn(i32) = same
    return 0
}
```

Why: A function returning a value does not match a function type with no result.

Fix: Include the result type in the receiving declaration.

```ev run 7
module main

fn same(x i32) -> i32 { return x }

fn main() -> i32 {
    let f fn(i32) -> i32 = same
    return f(7)
}
```

### types.result

`Result<T, E>` carries a `T` in `Ok` or an `E` in `Err`.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let r Result<i32, text> = Err(7)
    return 0
}
```

Why: The error payload must have the second type.

Fix: Supply a text explanation for this error.

```ev run 7
module main

fn main() -> i32 {
    let r Result<i32, text> = Err("missing")
    match r { Ok(v) { return v } Err(e) { return i32(len(e)) } }
    return 0
}
```

### types.decimal

A decimal integer literal uses decimal digits with no extra leading zero.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    return 075
}
```

Why: Leading zeros make the intended base unclear.

Fix: Remove the leading zero for decimal or use an explicit base prefix.

```ev run 75
module main

fn main() -> i32 {
    return 75
}
```

### types.signed-minimum

Unary minus can form the minimum signed value even though its magnitude exceeds the positive maximum.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n i8 = -129
    return 0
}
```

Why: The negative value is below the destination minimum.

Fix: Keep the value within range or widen its type.

```ev run 0
module main

fn main() -> i32 {
    let n i8 = -128
    return i32(n) + 128
}
```

### types.quoted-text

Double-quoted text interprets escape sequences.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let s = "\\q
}
```

Why: A double-quoted string needs a closing quote.

Fix: Close the quote after the last character. Write a doubled backslash to preserve a literal backslash.

```ev run 2
module main

fn main() -> i32 {
    let s = "\\q"
    return i32(len(s))
}
```

### types.raw-text

Backticks delimit raw text, preserving backslashes.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let s = `a\nb
}
```

Why: The raw literal needs a closing backtick.

Fix: Close the raw literal after the last byte.

```ev run 4
module main

fn main() -> i32 {
    let s = `a\nb`
    return i32(len(s))
}
```

### types.nil-pointer

`nil` denotes absence for an optional pointer. A plain pointer requires a target.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let p *i32 = nil
    return 0
}
```

Why: A plain pointer must point to a value.

Fix: Use `?*T` and check for absence before reading it.

```ev run 1
module main

fn main() -> i32 {
    let p ?*i32 = nil
    if p == nil { return 1 }
    return 0
}
```

### types.separators

A single underscore may separate two digits of a decimal integer.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    return 1__000
}
```

Why: Consecutive underscores leave a separator without an adjacent digit.

Fix: Keep one underscore between groups of digits.

```ev run 1000
module main

fn main() -> i32 {
    return 1_000
}
```

### types.text-bytes

`[]byte(s)` converts text to bytes. `text(bytes)` converts them back.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let bs []byte = "abc"
    return 0
}
```

Why: The two types require an explicit conversion.

Fix: Convert the text with `[]byte` before using slice operations.

```ev run 3
module main

fn main() -> i32 {
    let bs []byte = []byte("abc")
    return i32(len(text(bs)))
}
```

### types.narrow

Explicit integer conversions check the destination range. Out-of-range constants fail at compile time and out-of-range runtime values trap.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n = byte(300)
    return 0
}
```

Why: The conversion cannot represent 300 as one byte.

Fix: Choose a type wide enough for 300. Check bounds before narrowing unknown inputs.

```ev run 300
module main

fn main() -> i32 {
    let n = u16(300)
    return i32(n)
}
```

Tests: reject m71IntegerTypes/m71_integer_types_test.ev:TestM71Case7149Conversions

### types.mixed-operands

A mixed integer operation may widen one operand if the other type can hold its entire range.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let a i8 = 1
    let b u8 = 2
    return a + b
}
```

Why: Neither `i8` nor `u8` contains the full range of the other.

Fix: Convert one operand to a common type that holds both ranges.

```ev run 3
module main

fn main() -> i32 {
    let a i8 = 1
    let b u8 = 2
    return i16(a) + b
}
```

### types.text-index

Indexing text with an integer selects a stored byte.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let b byte = "A"["0"]
    return 0
}
```

Why: The position must be an integer.

Fix: Use a byte offset within the text.

```ev run 65
module main

fn main() -> i32 {
    let b byte = "A"[0]
    return b
}
```

### types.type-name

`typeName` reports a managed category or a record's declared name as text.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let x interface = "abc"
    let name i32 = typeName(x)
    return 0
}
```

Why: The returned name describes a value and cannot be assigned to an integer.

Fix: Compare the returned text with the expected category.

```ev run 1
module main

fn main() -> i32 {
    let x interface = "abc"
    let name text = typeName(x)
    if name == "text" { return 1 }
    return 0
}
```

### types.integer-widths

Signed and unsigned integers have 8, 16, 32 or 64 bits. Unsigned values start at zero.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n u16 = -1
    return 0
}
```

Why: A negative value is outside the unsigned range.

Fix: Use a signed type for negative numbers.

```ev run 0
module main

fn main() -> i32 {
    let n i16 = -1
    return i32(n) + 1
}
```

### types.widen

An integer converts implicitly only to a type that can represent every value of its type.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let big i64 = 7
    let small i32 = big
    return small
}
```

Why: An `i64` may exceed the `i32` range even when its current value is small.

Fix: Keep a wide destination or check bounds before an explicit conversion. Here the source only needs a byte.

```ev run 7
module main

fn main() -> i32 {
    let small u8 = 7
    return small
}
```

### types.first-use

The first typed use fixes the type of a local initialized by an untyped integer literal.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let n = 7
    let wide i64 = n
    return n
}
```

Why: The first use chose `i64`, so returning the local as `i32` may lose data.

Fix: Declare `i32` at initialization when that is the intended domain. It widens at the other use.

```ev run 7
module main

fn main() -> i32 {
    let n i32 = 7
    let wide i64 = n
    return n
}
```

### types.new-type

`type Name Base` creates a distinct type over a supported simple base.

```ev reject EV102 line=2
module main
type Id []i32

fn main() -> i32 {
    return 0
}
```

Why: A slice cannot serve as this base.

Fix: Declare the new type for individual elements and collect them in a slice.

```ev run 7
module main

type Id i32

fn main() -> i32 {
    let xs = []Id{Id(7)}
    return i32(xs[0])
}
```

### types.new-conversion

Conversion between a distinct type and its base must be written explicitly.

```ev reject EV102 line=7
module main

type Id i32

fn main() -> i32 {
    let n i32 = 7
    let id Id = n
    return 0
}
```

Why: The base value has no distinct identity.

Fix: Construct an `Id` at the boundary after validating the input.

```ev run 7
module main

type Id i32

fn main() -> i32 {
    let n i32 = 7
    let id Id = Id(n)
    return i32(id)
}
```

### types.new-operators

Values of the same distinct type support equality. Arithmetic requires conversion to the base.

```ev reject EV102 line=7
module main

type Count i32

fn main() -> i32 {
    let a = Count(2)
    let sum = a + a
    return 0
}
```

Why: Addition does not preserve the domain of a distinct type automatically.

Fix: For arithmetic, convert the operands to their base first.

```ev run 4
module main

type Count i32

fn main() -> i32 {
    let a = Count(2)
    if a == Count(2) { return i32(a) + i32(a) }
    return 0
}
```

### types.generic-interface

A generic body cannot turn an unresolved type parameter into an `interface`.

```ev reject EV102 line=2
module main
fn same<T>(x T) -> interface { return x }

fn main() -> i32 {
    return 0
}
```

Why: The generic body cannot assume its parameter is a managed value.

Fix: Return the generic value and convert in the caller once its type is known.

```ev run 1
module main

fn same<T>(x T) -> T { return x }

fn main() -> i32 {
    let x interface = same("a")
    return 1
}
```

Tests: reject m82NilAndInterface/m82_nil_interface_test.ev:TestM82Case8232GenericBodies

### types.unknown-escape

Double-quoted text takes only the listed escapes: `\n`, `\r`, `\t`, `\\`, `\"`, `\'` and `\xNN` with two hexadecimal digits.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let word = "\q"
    return i32(len(word))
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let word = "\xZZ"
    return i32(len(word))
}
```

Why: The backslash would disappear, and the text would not be what you wrote. Interpolated text already refuses it.

Fix: Write `\\` for a backslash, or use raw text in backquotes.

```ev run 2
module main

fn main() -> i32 {
    let word = "\\q"
    return i32(len(word))
}
```
