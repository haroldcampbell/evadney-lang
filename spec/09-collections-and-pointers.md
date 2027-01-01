# 09 · Collections and pointers

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 9`. A failing rule records
a difference between the contract and the compiler.

### arrays.length

An array literal has exactly as many elements as its type says. An array without a value holds zeros.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let a = [2]i32{1, 2, 3}
    return a[0]
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let a = [3]i32{1, 2}
    return a[0]
}
```

Why: The length is part of the type, and a missing element could be a mistake.

Fix: Give every element, or change the length.

```ev run 5
module main

fn main() -> i32 {
    var zeros [3]i32
    let a = [2]i32{1, 2}
    return a[1] + zeros[2] + i32(len(zeros))
}
```

### arrays.conversion

`[]T(array)` and `array[lo:hi]` copy elements of a fixed array into a new slice. No conversion makes a fixed array.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{1, 2, 3}
    let a = [3]i32(items)
    return a[0]
}
```

Why: A slice can have any length, and an array has exactly one.

Fix: Write the elements in an array literal, or keep the slice.

```ev run 122
module main

fn main() -> i32 {
    var a = [3]i32{1, 2, 3}
    let all = []i32(a)
    let part = a[1:]
    all[0] = 9
    part[0] = 9
    return a[0] * 100 + a[1] * 10 + i32(len(part))
}
```

### arrays.copy

An array copies when you bind, assign, store or return it, with the arrays inside it. Later changes to the original don't reach the copy.

```ev run 4
module main

type Box struct { Pair [2]i32 }

fn same(pair [2]i32) -> [2]i32 { return pair }

fn main() -> i32 {
    var a = [2]i32{1, 2}
    let bound = a
    var assigned [2]i32
    assigned = a
    let box = Box{Pair: a}
    let items = [][2]i32{a}
    var result = same(a)
    result[0] = 8
    var grid = [1][2]i32{a}
    var other = grid
    other[0][0] = 7
    if grid[0][0] != 1 || a[0] != 1 { return 0 }
    a[0] = 9
    return bound[0] + assigned[0] + box.Pair[0] + items[0][0]
}
```

Nothing to reject: A copy is always allowed. A program that expects a shared array gets an old value instead of an error.

### arrays.read-only

An element of a `let` array or of an array parameter can't be assigned.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = [2]i32{1, 2}
    a[0] = 5
    return a[0]
}
```

```ev reject EV102 line=4
module main

fn clear(a [2]i32) {
    a[0] = 0
}

fn main() -> i32 {
    return 0
}
```

Why: `let` fixes the whole array, and a parameter reads the caller's array.

Fix: Copy the array to a `var` and change that. Return it if the caller needs it.

```ev run 1
module main

fn cleared(a [2]i32) -> [2]i32 {
    var copy = a
    copy[0] = 0
    return copy
}

fn main() -> i32 {
    let a = [2]i32{1, 2}
    return cleared(a)[0] * 10 + a[0]
}
```

### arrays.read-only-fields

The same holds for the fields of records in such an array.

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn change(points [1]Point) {
    points[0].X = 4
}

fn main() -> i32 {
    let points = [1]Point{Point{X: 1}}
    change(points)
    return points[0].X
}
```

Why: The records are part of the array, so the write would change the caller's value.

Fix: Copy the array to a `var` and change that.

```ev run 41
module main

type Point struct { X i32 }

fn main() -> i32 {
    let points = [1]Point{Point{X: 1}}
    var copy = points
    copy[0].X = 4
    return copy[0].X * 10 + points[0].X
}
```

### arrays.read-only-copy

`copy` can't write into such an array.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = [1]i32{1}
    copy(a, []i32{7})
    return a[0]
}
```

Why: `copy` assigns the elements of its first argument.

Fix: Declare the array with `var`, or copy into a new slice.

```ev run 7
module main

fn main() -> i32 {
    var a = [1]i32{1}
    copy(a, []i32{7})
    return a[0]
}
```

### arrays.constant-index

A constant position outside a fixed array is refused.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = [2]i32{1, 2}
    return a[5]
}
```

Why: The length is part of the type, so the mistake is visible before the program runs.

Fix: Use a position from 0 to the length minus 1.

```ev run 2
module main

fn main() -> i32 {
    let a = [2]i32{1, 2}
    return a[1]
}
```

### slices.literal

A slice literal lists values of its element type. Slice and array literals take no keys.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let items = []i32{1, "2"}
    return items[0]
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let items = []i32{0: 1}
    return items[0]
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let items = [1]i32{0: 1}
    return items[0]
}
```

Why: Every element has the same type, and its position is its place in the list.

Fix: List values of one type, in order.

```ev run 2
module main

fn main() -> i32 {
    let items = []i32{1, 2}
    return items[1]
}
```

### slices.share

Binding, assigning or passing a slice copies no elements. Every name refers to the same slice.

```ev run 7
module main

fn first(items []i32) -> i32 { return items[0] }

fn main() -> i32 {
    let a = []i32{1, 2}
    let b = a
    var c = []i32{}
    c = a
    b[0] = 7
    if c[0] != 7 { return 0 }
    return first(a)
}
```

Nothing to reject: Sharing is always allowed. Write `[]i32{a...}` for a slice with its own elements.

### slices.bounds

`items[lo:hi]` takes the elements from `lo` up to but not including `hi`, from a slice, fixed array or `text`. Both bounds are integers. The result has its own elements.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{1, 2, 3, 4}
    let part = items["1":3]
    return part[0]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = map[text]i32{"a": 1}
    let part = items[0:1]
    return 0
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    let items = []i32{1, 2, 3, 4}
    let part = items[0:1:2]
    return part[0]
}
```

Why: A bound is a position. A map has none, and there is no third bound for capacity.

Fix: Use two integer positions.

```ev run 32
module main

fn main() -> i32 {
    let items = []i32{1, 2, 3, 4}
    let part = items[1:3]
    part[0] = 9
    let pair = [3]i32{5, 6, 7}
    if items[1] != 2 || pair[0:2][1] != 6 || "abcd"[1:3] != "bc" { return 0 }
    return part[1] * 10 + i32(len(part))
}
```

### slices.omitted-bounds

A bound that is left out means 0 at the start and the length at the end.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{1, 2, 3}
    let part = items[:"2"]
    return part[0]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{1, 2, 3}
    let part = items[true:]
    return part[0]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let n i32 = 3
    let part = n[:]
    return 0
}
```

Why: The bound that is written still has to be an integer, and the value still needs elements.

Fix: Write an integer position, or leave out the bound.

```ev run 223
module main

fn main() -> i32 {
    let items = []i32{1, 2, 3}
    return i32(len(items[:2])) * 100 + i32(len(items[1:])) * 10 + i32(len(items[:]))
}
```

### slices.range

A bound outside the value, or a start after the end, stops the program with `slice bounds out of range`. A position outside a slice stops it with `index out of range`.

```ev run 7
module main

fn main() -> i32 {
    let items = []i32{1, 2}
    let at i32 = 2
    if at < i32(len(items)) { return items[at] }
    return 7
}
```

Tests: reject m77IndexTypes/m77_index_types_test.ev:TestM77Case7702SliceBounds

### slices.nil-bounds

Slicing a slice that is `nil` stops the program with `value is not sliceable`.

```ev run 5
module main

fn main() -> i32 {
    var items []i32
    if items == nil { items = []i32{4, 5} }
    let part = items[:]
    return part[1]
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9320NilSlice

### collections.index

`items[i]` reads the element at a position that starts at 0, in a slice, fixed array or `text`. The position has any integer type.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{5, 6}
    return items["0"]
}
```

```ev reject EV102 line=7
module main

type Place enum { First Second }

fn main() -> i32 {
    let items = []i32{5, 6}
    return items[Place.First]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let n i32 = 4
    return n[0]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let x interface = "a"
    let y = x[0]
    return 0
}
```

Why: A position is a number, and only a collection or text has positions.

Fix: Use an integer position in a collection.

```ev run 67
module main

fn main() -> i32 {
    let items = []i32{5, 6}
    let pair = [2]i32{7, 8}
    let i u8 = 1
    let j i64 = 0
    if "ab"[0] != 97 { return 0 }
    return items[i] * 10 + pair[j]
}
```

### collections.index-range

A position outside a fixed array that is known only when the program runs stops it with `index out of range`.

```ev run 6
module main

fn main() -> i32 {
    let pair = [2]i32{5, 6}
    let at i32 = 1
    if at < i32(len(pair)) { return pair[at] }
    return 0
}
```

Tests: reject m77IndexTypes/m77_index_types_test.ev:TestM77Case7702ArrayBounds

### collections.text-read-only

The bytes of a `text` can't be assigned.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var word = "ab"
    word[0] = 'c'
    return 0
}
```

Why: A text never changes, so other names for it stay the same.

Fix: Convert to `[]byte`, change that, and convert back.

```ev run 1
module main

fn main() -> i32 {
    var bytes = []byte("ab")
    bytes[0] = 99
    if text(bytes) == "cb" { return 1 }
    return 0
}
```

### collections.spread

`values...` in a slice or array literal adds every element of a slice or fixed array with the same element type. A fixed-array literal takes only fixed arrays, and its count must match.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let words = []text{"a"}
    let items = []i32{words...}
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let more = []i32{1, 2}
    let pair = [2]i32{more...}
    return pair[0]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let pair = [2]i32{1, 2}
    let all = [2]i32{0, pair...}
    return all[0]
}
```

Why: The result has one element type, and an array's length must be known before the program runs.

Fix: Spread values of the element type. Use a slice literal when a length is not known.

```ev run 425
module main

fn main() -> i32 {
    let pair = [2]i32{1, 2}
    let more = []i32{3, 4}
    let items = []i32{0, pair..., more...}
    let all = [3]i32{0, pair...}
    return items[4] * 100 + all[2] * 10 + i32(len(items))
}
```

### collections.spread-new

A literal with spreads has its own elements and is never `nil`. Its elements run once, from left to right.

```ev run 122
module main

fn next(count mut []i32) -> i32 {
    count[0] += 1
    return count[0]
}

fn main() -> i32 {
    let a = []i32{1}
    let b = []i32{a...}
    a[0] = 9
    let none []i32 = nil
    let empty = []i32{none...}
    if b[0] != 1 || empty == nil { return 0 }
    var count = []i32{0}
    let items = []i32{next(mut count), a..., next(mut count)}
    return items[0] * 100 + items[2] * 10 + count[0]
}
```

Nothing to reject: Building a new slice is always allowed.

### collections.spread-places

A spread is allowed only in slice and array literals, in the elements of `append` and in variadic arguments.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1}
    let n = map[text]i32{m...}
    return 0
}
```

```ev reject EV102 line=7
module main

type Pair struct { X i32 Y i32 }

fn main() -> i32 {
    let a = [2]i32{1, 2}
    let p = Pair{a...}
    return p.X
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = []i32{1}
    return i32(len(a...))
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    let a = []i32{1}
    let b = []i32{0}
    copy(b, a...)
    return b[0]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let a = []byte{65}
    let word = text(a...)
    return 0
}
```

Why: These take a fixed number of values.

Fix: Pass the slice itself, or give each value.

```ev run 23
module main

fn count(items ...i32) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    let a = []i32{1, 2}
    var b = []i32{0}
    b = append(b, a...)
    return count(a...) * 10 + i32(len(b))
}
```

### maps.literal

A map literal lists keys and values of the declared types.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let m = map[text]i32{"a": "1"}
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let m = map[text]i32{1: 1}
    return 0
}
```

Why: Every key and every value has the declared type.

Fix: Write values of the declared types.

```ev run 2
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1, "b": 2}
    return m["b"]
}
```

### maps.element

Each element of a map literal has a key.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let m = map[text]i32{1}
    return 0
}
```

Why: A value without a key can't be found again.

Fix: Write the key and a colon before the value.

```ev run 1
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1}
    return m["a"]
}
```

### maps.repeated-key

A map literal gives each constant key once. A constant key is a literal, an enum value, a calculation of constants, texts joined with `+`, or a new type made from a constant, such as `Id(1)`.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1, "a": 2}
    return m["a"]
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let m = map[i32]i32{1: 1, 1: 2}
    return m[1]
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let m = map[text]i32{"a" + "b": 1, "ab": 2}
    return m["ab"]
}
```

Why: One of the two values would be lost.

Fix: Remove one entry, or use the key that you meant.

```ev run 12
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1, "b": 2}
    return m["a"] * 10 + m["b"]
}
```

### maps.lookup

`m[key]` gives the value, or the value type's zero value when the key is missing. The key has the map's key type.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1}
    let word text = m["a"]
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1}
    return m[1]
}
```

Why: The result has the value type, and no entry of this map has a number as its key.

Fix: Use the types of the map. Write `let value, found = m[key]` to know whether the key exists.

```ev run 5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 5}
    let words = map[text]text{}
    let lists = map[text][]i32{}
    let links = map[text]*i32{}
    if words["x"] != "" || lists["x"] != nil || *links["x"] != 0 { return 1 }
    return m["a"] + m["b"]
}
```

### maps.presence

`let value, found = m[key]` also tells whether the key exists. The second result is a `bool`. Only a map has this form.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{1}
    let value, found = items[0]
    return value
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 0}
    let value, found, extra = m["a"]
    return value
}
```

```ev reject EV102 line=7
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 0}
    var value i32 = 0
    var found i32 = 0
    value, found = m["a"]
    return value
}
```

Why: Only a map can miss a key, and the answer is yes or no.

Fix: Receive the value and a `bool` from a map. Check a slice position against its length.

```ev run 1
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 0}
    let value, found = m["a"]
    let other, missing = m["b"]
    if found && !missing && value == 0 && other == 0 { return 1 }
    return 0
}
```

### maps.update

`m[key] = value` adds an entry or replaces its value. The key and value have the map's types.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 0}
    m["a"] = "5"
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 0}
    m[1] = 5
    return 0
}
```

Why: The entry would not match the type of the map.

Fix: Convert the key or the value first.

```ev run 56
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 0}
    m["a"] = 5
    m["b"] = 6
    return m["a"] * 10 + m["b"]
}
```

### maps.share

Binding or passing a map copies no entries. Every name refers to the same map.

```ev run 37
module main

fn add(m map[text]i32) { m["b"] = 3 }

fn main() -> i32 {
    let a = map[text]i32{"a": 1}
    let b = a
    b["a"] = 7
    add(a)
    return b["b"] * 10 + a["a"]
}
```

Nothing to reject: Sharing is always allowed.

### maps.unset

Adding an entry to a map that never received a value is an error when the program is checked, as reading one is ([maps.unset-read](#mapsunset-read)). Where the checker can't tell, it stops the program with `value is not indexable`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var m map[text]i32
    m["a"] = 7
    return 0
}
```

```ev stop value is not indexable
module main

fn add(m map[text]i32) { m["a"] = 7 }

fn main() -> i32 {
    var m map[text]i32
    add(m)
    return 0
}
```

Why: There is no map yet to hold the entry.

Fix: Create the map first.

```ev run 7
module main

fn main() -> i32 {
    var m map[text]i32
    if m == nil { m = make(map[text]i32) }
    m["a"] = 7
    return m["a"]
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9320UnsetMap

### maps.unset-read

Reading an entry of a map that was never given a value is an error when the program is checked, also with two results, as in `let v, ok = ages["Ann"]`. The checker refuses it when the map is a local declared without a value and no path gives it one first: no assignment, `mut` argument or `&` comes before the read, and none comes later in a loop that repeats the read. Where the checker can't tell, such as for a map that comes from a parameter or a field, or one given a value on only some paths, the read stops the program with `value is not indexable`. `len` of such a map is 0, and `delete` does nothing.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var ages map[text]i32
    return ages["Ann"]
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var ages map[text]i32
    let age, found = ages["Ann"]
    if found { return age }
    return 4
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var ages map[text]i32
    let age = ages["Ann"]
    ages = make(map[text]i32)
    return age
}
```

```ev stop value is not indexable
module main

fn main() -> i32 {
    var ages map[text]i32
    var ready = false
    if ready { ages = make(map[text]i32) }
    return ages["Ann"]
}
```

```ev stop value is not indexable
module main

fn age(ages map[text]i32) -> i32 { return ages["Ann"] }

fn main() -> i32 {
    var ages map[text]i32
    if len(ages) == 0 { return age(ages) }
    return 4
}
```

Why: There is no map yet. An unset slice stops the program too.

Fix: Create the map with `make` or a literal first, or ask `isNil`.

```ev run 4
module main

fn main() -> i32 {
    var ages map[text]i32
    if isNil(ages) { ages = make(map[text]i32) }
    ages["Ann"] = 4
    return ages["Ann"]
}
```

### collections.len

`len` counts the elements of a slice or fixed array, the entries of a map or the bytes of a `text`, as an `i64`. A `nil` slice has length 0.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let n i32 = 4
    return i32(len(n))
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n i32 = len([]i32{1})
    return n
}
```

Why: A number has no elements, and an `i64` may not fit an `i32`.

Fix: Pass a collection or text, and convert the result when a smaller type is needed.

```ev run 8
module main

fn main() -> i32 {
    let none []i32 = nil
    if len(none) != 0 { return 0 }
    let total i64 = len([]i32{1, 2}) + len([3]i32{1, 2, 3}) + len(map[text]i32{"a": 1}) + len("é")
    return i32(total)
}
```

### collections.cap

`cap` gives the capacity of a slice or fixed array. On this release that is its length.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{}
    return i32(cap(m))
}
```

Why: A map has no fixed room for elements.

Fix: Use `len` for the number of entries.

```ev run 21
module main

fn main() -> i32 {
    let none []i32 = nil
    return i32(cap([]i32{1, 2}) * 10 + cap([1]i32{1}) + cap(none))
}
```

### collections.make

`make` takes a type and creates a slice of a given length filled with zero values, or an empty map. A capacity after the length has no effect. A negative length stops the program.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let items = make(5, 3)
    return 0
}
```

Why: `5` is not a type.

Fix: Name the type first.

```ev run 301
module main

fn main() -> i32 {
    let items = make([]i32, 3)
    let m = make(map[text]i32)
    let roomy = make([]i32, 1, 10)
    return i32(len(items)) * 100 + i32(len(m)) * 10 + i32(len(roomy)) + items[2]
}
```

Tests: reject languageSpec/m88_language_spec_test.ev:TestM93Case9320NegativeLength

### collections.make-type

The type that `make` takes is a slice or map type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let items = make([2]i32, 3)
    return i32(len(items))
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let n = make(i32, 3)
    return 0
}
```

Why: A fixed array has the length in its type, and a number has no elements.

Fix: Use a slice type, or declare the array or number with `var`.

```ev run 32
module main

fn main() -> i32 {
    let items = make([]i32, 3)
    var pair [2]i32
    return i32(len(items)) * 10 + i32(len(pair))
}
```

### collections.make-length

The length and capacity that `make` takes are integers.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let items = make([]i32, "3")
    return 0
}
```

Why: Text is not a number of elements.

Fix: Pass an integer.

```ev run 3
module main

fn main() -> i32 {
    let n u8 = 3
    let items = make([]i32, n)
    return i32(len(items))
}
```

### collections.append

`append(items, value, ...)` adds one or more values, or every element of a spread slice or fixed array, and gives the grown slice. The values have the element type.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var items = []i32{1}
    items = append(items, "2")
    return items[0]
}
```

Why: The slice holds `i32` values.

Fix: Convert the value first.

```ev run 105
module main

fn main() -> i32 {
    var items = []i32{1}
    items = append(items, 2, 3)
    items = append(items, [2]i32{4, 5}...)
    items = append(items, items...)
    return i32(len(items)) * 10 + items[4]
}
```

### collections.append-result

The result of `append` is assigned back to the same variable, field or entry, or returned from the function that owns the slice.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var items = []i32{1}
    let more = append(items, 2)
    return i32(len(more))
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var items = []i32{1}
    append(items, 2)
    return i32(len(items))
}
```

```ev reject EV102 line=7
module main

fn count(items []i32) -> i32 { return i32(len(items)) }

fn main() -> i32 {
    var items = []i32{1}
    return count(append(items, 2))
}
```

```ev reject EV102 line=4
module main

fn grown(items []i32) -> []i32 {
    return append(items, 2)
}

fn main() -> i32 {
    return 0
}
```

Why: `append` grows the slice itself, and other uses would hide that.

Fix: Assign the result back, or build a new slice with `[]i32{items..., 2}`.

```ev run 32
module main

type List struct { Items []i32 }

fn pair(n i32) -> []i32 {
    var items = []i32{n}
    return append(items, n)
}

fn grow(items mut []i32) -> []i32 { return append(items, 3) }

fn main() -> i32 {
    var list = List{Items: pair(1)}
    list.Items = append(list.Items, 2)
    let m = map[text][]i32{"a": []i32{1}}
    m["a"] = append(m["a"], 2)
    var own = []i32{1}
    if len(grow(mut own)) != 2 { return 0 }
    return i32(len(list.Items)) * 10 + i32(len(m["a"]))
}
```

### collections.append-shared

`append` changes the length for every name of the slice. A literal with a spread leaves the first slice as it is.

```ev run 443
module main

fn main() -> i32 {
    var a = []i32{1, 2}
    let alias = a
    let b = []i32{a..., 3}
    a = append(a, 4)
    a = append(a, 5)
    return i32(len(a)) * 100 + i32(len(alias)) * 10 + i32(len(b))
}
```

Nothing to reject: Both forms are allowed. They differ in which slice grows.

### collections.append-target

`append` grows a slice, not a fixed array.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var pair = [2]i32{1, 2}
    pair = append(pair, 3)
    return i32(len(pair))
}
```

Why: The length of a fixed array is part of its type.

Fix: Build a slice from the array.

```ev run 3
module main

fn main() -> i32 {
    let pair = [2]i32{1, 2}
    var items = []i32{pair...}
    items = append(items, 3)
    return i32(len(items))
}
```

### collections.append-nil

`append` to a slice that is `nil` starts a new slice. A missing map entry works the same way.

```ev run 45
module main

fn main() -> i32 {
    var items []i32
    items = append(items, 4)
    let lists = map[text][]i32{}
    lists["a"] = append(lists["a"], 5)
    return items[0] * 10 + lists["a"][0]
}
```

Nothing to reject: A `nil` slice has length 0, so there is nothing that the new element could disagree with.

### collections.copy

`copy(to, from)` writes elements into an existing slice and returns how many, up to the shorter length. A read-only slice parameter can't receive them.

```ev reject EV102 line=3
module main

fn fill(to []i32) { copy(to, []i32{1}) }

fn main() -> i32 {
    return 0
}
```

Why: A plain slice parameter only reads the caller's elements.

Fix: Declare the parameter `mut`.

```ev run 2159
module main

fn fill(to mut []i32) -> i64 { return copy(to, []i32{4, 5}) }

fn main() -> i32 {
    var long = []i32{0, 0, 9}
    var short = []i32{0}
    let n = fill(mut long)
    let m = copy(short, long)
    return i32(n * 1000 + m * 100) + long[1] * 10 + long[2]
}
```

### collections.copy-type

Both arguments of `copy` have the same element type.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let counts = []i32{0}
    copy(counts, []text{"abc"})
    return 0
}
```

Why: The elements are copied as they are, without conversion.

Fix: Convert each element in a loop.

```ev run 3
module main

fn main() -> i32 {
    let words = []text{"abc"}
    let counts = make([]i32, len(words))
    for var i = 0; i < len(words); i++ { counts[i] = i32(len(words[i])) }
    return counts[0]
}
```

### collections.delete

`delete(m, key)` removes an entry. A key that is missing changes nothing. The key has the map's key type.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1}
    delete(m, 1)
    return 0
}
```

Why: No entry of this map can have a number as its key.

Fix: Pass a key of the map's key type.

```ev run 1
module main

fn main() -> i32 {
    let m = map[text]i32{"a": 1, "b": 2}
    delete(m, "a")
    delete(m, "z")
    let value, found = m["a"]
    if found { return 0 }
    return i32(len(m))
}
```

### collections.new

`new(T)` gives a `*mut T` to a new variable that holds the zero value of `T`. It takes a type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let p = new(5)
    return 0
}
```

Why: `5` is a value, not a type.

Fix: Name a type, and assign the value through the pointer.

```ev run 7
module main

fn main() -> i32 {
    let p = new(i32)
    *p += 7
    let word = new(text)
    if *word != "" { return 0 }
    return *p
}
```

### collections.built-in-calls

A built-in operation takes the arguments that its description names. `make` needs a length for a slice and none for a map, `len` takes one value, and `delete` takes a map.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let items = make([]i32)
    return i32(len(items))
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return i32(len([]i32{1}, []i32{2}))
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{1}
    delete(items, 0)
    return 0
}
```

Why: A missing or extra argument has no meaning.

Fix: Give exactly the arguments of the operation.

```ev run 2
module main

fn main() -> i32 {
    let items = make([]i32, 2)
    let m = make(map[text]i32)
    delete(m, "a")
    return i32(len(items))
}
```

### pointers.address

`&x` gives a `*T` to a `var`. A `let`, a parameter, a call result, an element, a map entry and a field have no address.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let x i32 = 1
    let p = &x
    return *p
}
```

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn keep(p mut Point) {
    let q = &p
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn keep(p Point) {
    let q = &p
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=6
module main

fn one() -> i32 { return 1 }

fn main() -> i32 {
    let p = &one()
    return *p
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var items = []i32{1}
    let p = &items[0]
    return *p
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var m = map[text]i32{"a": 1}
    let p = &m["a"]
    return *p
}
```

```ev reject EV102 line=7
module main

type Point struct { X i32 }

fn main() -> i32 {
    var a = Point{X: 1}
    let p = &a.X
    return *p
}
```

Why: The value has no variable of its own, or the variable must not change or belongs to the caller.

Fix: Put the value in a `var`, or point to the whole record.

```ev run 5
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &x
    x = 5
    return *p
}
```

### pointers.write

`&mut x` gives a `*mut T`, which also writes with `*p = v`, `*p += v` and `*p++`. A `*T` only reads.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &x
    *p = 5
    return x
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &x
    *p++
    return x
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let x i32 = 1
    let p = &mut x
    return *p
}
```

Why: `&x` asks only to read, and a `let` never changes.

Fix: Take the pointer with `&mut` from a `var`.

```ev run 8
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &mut x
    *p = 5
    *p += 2
    *p++
    return x
}
```

### pointers.permission

A `*mut T` fits where a `*T` is expected. A `*T` doesn't become a `*mut T`, and a slice of one doesn't become a slice of the other.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 7
    let q = &x
    let p *mut i32 = q
    return *p
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 7
    let a = []*mut i32{&mut x}
    let b []*i32 = a
    return 0
}
```

Why: Permission to write can be given up, but not gained.

Fix: Take a writable pointer with `&mut`, or build a new slice.

```ev run 7
module main

fn main() -> i32 {
    var x i32 = 7
    let p *i32 = &mut x
    return *p
}
```

### pointers.default

A plain pointer that never received a value points to a shared zero value. Reading it gives zero. Writing through it stops the program with `cannot write through a pointer to a frozen zero value`.

```ev run 4
module main

fn main() -> i32 {
    var p *mut i32
    if !isNil(p) || *p != 0 { return 0 }
    p = new(i32)
    *p = 4
    return *p
}
```

Tests: reject incremental/m17/incremental_test.ev:TestM90Case9004FrozenTargets

### pointers.spelling

A pointer type is written with `*`. `&` only takes an address.

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var x i32 = 1
    let p &i32 = &x
    return *p
}
```

Why: `&i32` is not a type.

Fix: Write `*i32`, or `*mut i32` for a pointer that writes.

```ev run 1
module main

fn main() -> i32 {
    var x i32 = 1
    let p *i32 = &x
    return *p
}
```

### pointers.new-value

`&` and `&mut` before a record or collection literal, or before a variant with data, make a new variable and point to it. Each evaluation makes another one. A number has no such form.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let p = &5
    return *p
}
```

Why: `5` is not a literal that can have its own variable.

Fix: Store the number in a `var` and point to that.

```ev run 723
module main

type Point struct { X i32 }

type Mark enum { None At(x i32) }

fn origin() -> *Point { return &Point{X: 1} }

fn main() -> i32 {
    if origin() == origin() { return 0 }
    let p = &mut Point{X: 1}
    p.X = 7
    let items = &[]i32{1, 2}
    let mark = &Mark.At(3)
    match *mark {
        nil { return 0 }
        None { return 0 }
        At(x) { return p.X * 100 + (*items)[1] * 10 + x }
    }
}
```

### pointers.field

`p.Field` means `(*p).Field`, also in a longer path. A `*mut T` can write the field.

```ev reject EV102 line=7
module main

type Point struct { X i32 }

fn main() -> i32 {
    let p = &Point{X: 7}
    return p.Y
}
```

```ev reject EV102 line=7
module main

type Point struct { X i32 }

fn main() -> i32 {
    let p = &Point{X: 7}
    p.X = 8
    return p.X
}
```

Why: `Point` has no field `Y`, and `&` gives a pointer that only reads.

Fix: Use a declared field, and `&mut` to write it.

```ev run 453
module main

type Inner struct { N i32 }

type Outer struct { X i32 Part Inner Items []i32 }

fn main() -> i32 {
    var a = Outer{X: 1, Items: []i32{3}}
    let p = &mut a
    p.X = 4
    p.Part.N = 5
    if (*p).X != p.X { return 0 }
    return a.X * 100 + a.Part.N * 10 + p.Items[0]
}
```

### pointers.path

A write through a pointer also needs a writable path to it. A `*mut T` reached through a plain parameter or a `*T` only reads.

```ev reject EV102 line=6
module main

type Job struct { Done *mut i32 }

fn reset(job Job) {
    *job.Done = 0
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=9
module main

type Job struct { Done *mut i32 }

fn main() -> i32 {
    var n i32 = 0
    var job = Job{Done: &mut n}
    let p = &job
    *p.Done = 5
    return n
}
```

Why: A function that may only read a record must not change what the record leads to.

Fix: Declare the parameter `mut`, or reach the record through a `*mut T`.

```ev run 7
module main

type Job struct { Done *mut i32 }

fn finish(job mut Job) { *job.Done = 7 }

fn main() -> i32 {
    var n i32 = 0
    var job = Job{Done: &mut n}
    finish(mut job)
    return n
}
```

### pointers.grant

`f(mut *p)` passes the record behind a `*mut T` to a `mut` parameter.

```ev reject EV102 line=10
module main

type Point struct { X i32 }

fn move(p mut Point) { p.X = 7 }

fn main() -> i32 {
    var a = Point{X: 1}
    let q = &a
    move(mut *q)
    return a.X
}
```

Why: `q` only reads, so it can't give permission to write.

Fix: Take the pointer with `&mut`.

```ev run 7
module main

type Point struct { X i32 }

fn move(p mut Point) { p.X = 7 }

fn main() -> i32 {
    var a = Point{X: 1}
    let q = &mut a
    move(mut *q)
    return a.X
}
```

### pointers.binding

`let` fixes which variable a pointer refers to, not the value of that variable.

```ev reject EV102 line=7
module main

fn main() -> i32 {
    var a i32 = 1
    var b i32 = 2
    let p = &a
    p = &b
    return *p
}
```

Why: The assignment would make `p` refer to another variable.

Fix: Declare the pointer with `var`.

```ev run 52
module main

fn main() -> i32 {
    var a i32 = 1
    var b i32 = 2
    var p = &a
    p = &b
    let q = &mut a
    *q = 5
    return a * 10 + *p
}
```

### pointers.optional

`?*T` is a pointer that may be `nil`. It must be checked before its value, a field of it or a plain pointer is taken from it. A plain pointer fits where a `?*T` is expected.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 7
    let p ?*i32 = &x
    return *p
}
```

```ev reject EV102 line=8
module main

type Point struct { X i32 }

fn main() -> i32 {
    var a = Point{X: 7}
    let p ?*Point = &a
    return p.X
}
```

```ev reject EV102 line=8
module main

fn read(p *i32) -> i32 { return *p }

fn main() -> i32 {
    var x i32 = 7
    let p ?*i32 = &x
    return read(p)
}
```

Why: `p` may be `nil`, and then there is nothing to read.

Fix: Check `p != nil` first, or use `p ?? fallback`.

```ev run 7
module main

fn read(p *i32) -> i32 { return *p }

fn main() -> i32 {
    var x i32 = 7
    let p ?*i32 = &x
    if p != nil { return read(p) }
    return 0
}
```

### pointers.narrow

After a check for `nil`, the variable is a plain pointer wherever it can't be `nil`. An assignment ends that. A field is not narrowed.

```ev reject EV102 line=8
module main

fn main() -> i32 {
    var x i32 = 7
    var p ?*i32 = &x
    if p != nil {
        p = nil
        return *p
    }
    return 0
}
```

```ev reject EV102 line=8
module main

type Node struct { Value i32 Next ?*Node }

fn main() -> i32 {
    var a = Node{Value: 7}
    let b = Node{Next: &a}
    if b.Next != nil { return b.Next.Value }
    return 0
}
```

Why: The value that was checked may no longer be there.

Fix: Check again, or copy the field to a `let` and check that.

```ev run 317
module main

type Node struct { Value i32 Next ?*Node }

fn main() -> i32 {
    var a = Node{Value: 3}
    var b = Node{Value: 4, Next: &a}
    var node ?*Node = &b
    var total i32 = 0
    for node != nil {
        total += node.Value
        node = node.Next
    }
    let next = b.Next
    if next != nil && next.Value == 3 { total += 10 }
    if next == nil { return 0 }
    return total + next.Value * 100
}
```

### pointers.fallback

`p ?? q` gives `p`, or `q` when `p` is `nil`. `p` is a `?*T`. The result may be `nil` only when `q` may be.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 7
    let p = &x
    let q = p ?? &x
    return *q
}
```

```ev reject EV102 line=8
module main

fn main() -> i32 {
    var x i32 = 7
    let p ?*i32 = nil
    let r ?*i32 = &x
    let q = p ?? r
    return *q
}
```

Why: A plain pointer never needs a fallback, and a fallback that may be `nil` settles nothing.

Fix: Remove `??` for a plain pointer. Use a plain pointer as the fallback.

```ev run 75
module main

fn main() -> i32 {
    var x i32 = 7
    var y i32 = 5
    let none ?*i32 = nil
    let some ?*i32 = &y
    let p = none ?? &x
    let q = some ?? &x
    return *p * 10 + *q
}
```

### pointers.no-arithmetic

A pointer can't be moved with arithmetic.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &x
    let q = p + 1
    return *q
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    var p = &x
    p++
    return *p
}
```

Why: A pointer refers to one variable, and nothing says what comes after it.

Fix: Use a slice and a position.

```ev run 2
module main

fn main() -> i32 {
    let items = []i32{1, 2}
    var at = 0
    at++
    return items[at]
}
```

### pointers.no-index

A pointer can't be indexed. A pointer to a collection or text is dereferenced first, as in `(*p)[0]`.

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var x i32 = 1
    let p = &x
    return p[0]
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var items = []i32{7}
    let p = &items
    return p[0]
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var pair = [1]i32{7}
    let p = &pair
    return p[0]
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var m = map[text]i32{"a": 7}
    let p = &m
    return p["a"]
}
```

```ev reject EV102 line=6
module main

fn main() -> i32 {
    var word = "ab"
    let p = &word
    return i32(p[0])
}
```

Why: A pointer to one value has no other elements.

Fix: Use a slice for several values, or dereference the pointer.

```ev run 7
module main

fn main() -> i32 {
    var items = []i32{7}
    let p = &items
    return (*p)[0]
}
```

### pointers.exclusive

One call can't use the same variable twice when one of the two uses can write it. A pointer that was made earlier is allowed, and each read sees the last write.

```ev reject EV102 line=9
module main

type Point struct { X i32 }

fn both(a mut Point, b *Point) -> i32 { return b.X }

fn main() -> i32 {
    var x = Point{X: 1}
    return both(mut x, &x)
}
```

```ev reject EV102 line=7
module main

fn both(a *mut i32, b *mut i32) -> i32 { return *a }

fn main() -> i32 {
    var x i32 = 1
    return both(&mut x, &mut x)
}
```

Why: The function would see one argument change through the other.

Fix: Pass two variables, or pass the variable once.

```ev run 55
module main

fn both(a *i32, b *mut i32) -> i32 {
    *b = 5
    return *a
}

fn main() -> i32 {
    var x i32 = 1
    var y i32 = 2
    let p = &x
    return both(p, &mut x) * 10 + both(&x, &mut y)
}
```

### pointers.lifetime

A pointer keeps its variable alive, also after the function that declared it returns.

```ev run 76
module main

fn counter() -> *mut i32 {
    var n i32 = 6
    return &mut n
}

fn main() -> i32 {
    let p = counter()
    let q = counter()
    *p += 1
    return *p * 10 + *q
}
```

Nothing to reject: Returning a pointer to a local variable is allowed.

### pointers.generic-default

Generic code gives a plain pointer the same default as other code, also from `make` and a missing map entry.

```ev run 4
module main

fn first<T>() -> T {
    let items = make([]T, 1)
    return items[0]
}

fn get<T>(m map[text]T) -> T { return m["a"] }

fn main() -> i32 {
    return *first<*i32>() + *get(map[text]*i32{}) + 4
}
```

Nothing to reject: Every type has a zero value, so generic code can always make one.
