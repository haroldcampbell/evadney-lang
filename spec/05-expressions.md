# 5 · Expressions

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 5`. A failing rule records a
difference between the contract and the compiler.

### expressions.precedence

Operators in a higher row of this table are calculated first.

| Row | Operators |
| --- | --- |
| 1 | `f(x)`, `value.Field`, `value[at]`, `value[lo:hi]` |
| 2 | `+x`, `-x`, `!x`, `~x`, `&x`, `*p` |
| 3 | `*`, `/`, `%`, `<<`, `>>`, `&` |
| 4 | `+`, `-`, `\|`, `^` |
| 5 | `??` |
| 6 | `==`, `!=`, `<`, `<=`, `>`, `>=` |
| 7 | `&&` |
| 8 | `\|\|` |
| 9 | `\|>` |

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let bits = 6
    if bits & 2 == 2 && bits { return 4 }
    return 0
}
```

Why: `&&` is calculated last here, so both of its sides must be a `bool`.

Fix: Write `bits != 0`.

```ev run 4
module main

fn code(ok bool) -> i32 { if ok { return 4 } else { return 5 } }

fn main() -> i32 {
    let a = 2
    if -a * 3 + 10 != 4 { return 1 }
    if 1 + 2 << 1 != 5 { return 2 }
    if 6 | 1 & 3 != 7 { return 3 }
    if !(true || false && false) { return 6 }
    var total i32 = 4
    let place ?*i32 = nil
    if !(place ?? &total == &total) { return 7 }
    return 1 + 1 == 2 |> code
}
```

### expressions.left

Operators of one row are calculated from left to right.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    if 0 < count < 9 { return count }
    return 0
}
```

Why: `0 < count` is calculated first, and a `bool` can't be compared with 9.

Fix: Write `0 < count && count < 9`.

```ev run 13
module main

fn main() -> i32 {
    return 20 - 5 - 3 * 4 / 6 % 4
}
```

### expressions.parentheses

Parentheses hold one expression, which is calculated first.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let count = (1, 3)
    return count
}
```

Why: There is no value made of two values.

Fix: Use a record or a fixed array.

```ev run 4
module main

fn main() -> i32 {
    return (1 + 3) * (2 - 1)
}
```

### expressions.order

The left side of an operator is calculated before the right side, and keeps its value.

```ev run abc4
module main

use std.cli

fn say(word text, value i32) -> i32 {
    cli.Out(word)
    return value
}

fn set(items mut []i32) -> i32 {
    items[0] = 9
    return 1
}

fn main() -> i32 {
    let items = []i32{3}
    let total = say("a", 1) + say("b", 2) * say("c", 3)
    return items[0] + set(mut items)
}
```

Nothing to reject: The order is fixed, so every program can rely on it.

### expressions.select

`value.Field` reads a field of a record.

```ev reject EV102 line=7
module main

type Point struct { X i32 }

fn main() -> i32 {
    let point = Point{X: 4}
    return point.Y
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    return count.X
}
```

Why: The type has no such field.

Fix: Use a field of the record.

```ev run 4
module main

type Point struct { X i32 }

fn main() -> i32 {
    let point = Point{X: 4}
    return point.X
}
```

### expressions.empty-index

An index is written between `[` and `]`.

```ev reject EV101 line=5
module main

fn main() -> i32 {
    let items = []i32{4}
    let first = items[]
    return first
}
```

Why: Nothing says which element is meant.

Fix: Write `items[0]`, or `items[:]` for all of them.

```ev run 4
module main

fn main() -> i32 {
    let items = []i32{4}
    return items[0]
}
```

### expressions.other-operators

There is no other operator. `? :`, `**`, `and`, `&^` and `++` inside an expression don't exist.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let count = true ? 4 : 5
    return count
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return 2 ** 2
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    if true and true { return 4 }
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let bits i32 = 7
    return bits &^ 3
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    var count = 3
    return count++
}
```

Why: Each has a form that is as short and easier to read.

Fix: Use `if`, `*`, `&&`, `& ~` and a separate statement.

```ev run 4
module main

fn main() -> i32 {
    var count = 0
    if true && true { count = 2 * 2 }
    let bits i32 = 7
    return count + bits & ~7
}
```

### numbers.plus

`+value` is the number itself.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = +"a"
    return 0
}
```

Why: Text has no sign.

Fix: Remove the `+`.

```ev run 4
module main

fn main() -> i32 {
    let count = 4
    return +count
}
```

### numbers.minus

`-value` changes the sign of a number. An unsigned number has no sign.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = -"a"
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count u8 = 4
    let other = -count
    return 0
}
```

Why: The result couldn't be a value of the type.

Fix: Convert to a signed type first.

```ev run 4
module main

fn main() -> i32 {
    let count u8 = 4
    return 8 + -i32(count)
}
```

### numbers.add

`+` adds two numbers.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let count = true + true
    return 0
}
```

Why: A `bool` isn't a number.

Fix: Count with an integer.

```ev run 4
module main

fn main() -> i32 {
    return 1 + 3
}
```

### numbers.subtract

`-` subtracts the right number from the left one.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = "ab" - "b"
    return 0
}
```

Why: Text can be joined, but not subtracted.

Fix: Subtract numbers, or use a function from `std.text`.

```ev run 4
module main

fn main() -> i32 {
    return 5 - 1
}
```

### numbers.multiply

`*` multiplies two numbers.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = "ab" * 2
    return 0
}
```

Why: Text isn't a number.

Fix: Write `"ab" + "ab"`.

```ev run 4
module main

fn main() -> i32 {
    return 2 * 2
}
```

### numbers.divide

`/` divides two integers. The part after the decimal point is dropped, so `-7 / 2` is -3.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = "ab" / 2
    return 0
}
```

Why: Text isn't a number.

Fix: Divide numbers.

```ev run 4
module main

fn main() -> i32 {
    var count i32 = -7
    return 9 / 2 - count / 2 - 3
}
```

### numbers.remainder

`%` gives what is left after the division. It has the sign of the left number, so `-7 % 2` is -1.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = "ab" % 2
    return 0
}
```

Why: Text isn't a number.

Fix: Use numbers.

```ev run 39
module main

fn main() -> i32 {
    var count i32 = -7
    return 9 % 5 * 10 + count % 2
}
```

### numbers.divide-by-zero

Dividing by zero stops the program. `%` does too.

```ev stop division by zero
module main

fn main() -> i32 {
    var count i32 = 0
    return 4 / count
}
```

```ev stop division by zero
module main

fn main() -> i32 {
    var count i32 = 0
    return 4 % count
}
```

Why: There is no such number.

Fix: Check the divisor first.

```ev run 4
module main

fn main() -> i32 {
    var count i32 = 0
    if count == 0 { return 4 }
    return 4 / count
}
```

### numbers.constant-divide

Dividing by the constant 0 is an error when the program is checked. The same holds for `%`, `/=` and `%=`.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return 1 / 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return 1 % 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var total = 4
    total /= 0
    return total
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var total = 4
    total %= 0
    return total
}
```

Why: It can never work.

Fix: Correct the number. Check a divisor that is calculated before dividing.

```ev run 4
module main

fn main() -> i32 {
    var parts = 2
    if parts == 0 { return 0 }
    return 8 / parts
}
```

### numbers.overflow

A result that doesn't fit the type stops the program. The check refuses it when both sides are constants.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return 2147483647 + 1
}
```

```ev stop i32 overflow
module main

fn main() -> i32 {
    var count i32 = 2147483647
    return count + 1
}
```

```ev stop i32 overflow
module main

fn main() -> i32 {
    var count i32 = -2147483648
    return count - 1
}
```

```ev stop i32 overflow
module main

fn main() -> i32 {
    var count i32 = 1073741824
    return count * 2
}
```

```ev stop i32 overflow
module main

fn main() -> i32 {
    var count i32 = -2147483648
    return count / -1
}
```

```ev stop i32 overflow
module main

fn main() -> i32 {
    var count i32 = -2147483648
    return -count
}
```

```ev stop u32 overflow
module main

fn main() -> i32 {
    var count u32 = 4
    let left = count - 5
    return 0
}
```

Why: A number that wraps around would be wrong without anyone noticing.

Fix: Use a wider type.

```ev run 4
module main

fn main() -> i32 {
    var count i32 = 2147483647
    let more = i64(count) + 1
    if more == 2147483648 { return 4 }
    return 0
}
```

### numbers.char-arithmetic

`+`, `-`, `*`, `/`, `%`, a leading `-`, the compound assignments, `++` and `--` don't work on a `char`, also when every operand is a constant. A character literal beside a `byte` is a `byte`, so `line[i] - '0'` is `byte` arithmetic and stays allowed. Comparing two `char` values is allowed.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let next = 'a' + 1
    return i32(next)
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var letter = 'c'
    let gap = letter - 'a'
    return i32(gap)
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    var letter = 'a'
    letter++
    return i32(letter)
}
```

Why: A `char` names a character. The sum or the distance of two characters is a number, and the result often has no character.

Fix: Convert to a number first, and back to `char` if the result is a character.

```ev run 2
module main

fn main() -> i32 {
    let letter = 'c'
    let next = char(i32('a') + 1)
    let line = "7"
    let digit = line[0] - '0'
    if next != 'b' || digit != 7 || letter < 'a' { return 0 }
    return i32(letter) - i32('a')
}
```

### numbers.char-range

A `char` holds a number from 0 to 255. Converting a constant outside this range to `char` is an error when the program is checked. Converting a variable outside it is a runtime error.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let letter = char(300)
    return i32(letter)
}
```

```ev stop byte overflow
module main

fn main() -> i32 {
    var code = 300
    return i32(char(code))
}
```

Why: No character has such a number.

Fix: Check the number before converting it, or keep it as a number.

```ev run 4
module main

fn main() -> i32 {
    var code = 300
    if code > 255 { return 4 }
    return i32(char(code))
}
```

### bits.and

`&` keeps the bits that are set in both integers.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if true & true { return 4 }
    return 0
}
```

Why: A `bool` has no bits.

Fix: Write `&&`.

```ev run 4
module main

fn main() -> i32 {
    return 6 & 12
}
```

### bits.or

`|` keeps the bits that are set in either integer.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if false | true { return 4 }
    return 0
}
```

Why: A `bool` has no bits.

Fix: Write `||`.

```ev run 5
module main

fn main() -> i32 {
    return 4 | 1
}
```

### bits.xor

`^` keeps the bits that are set in exactly one of two integers.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if false ^ true { return 4 }
    return 0
}
```

Why: A `bool` has no bits.

Fix: Write `!=`.

```ev run 5
module main

fn main() -> i32 {
    return 6 ^ 3
}
```

### bits.complement

`~value` changes every bit of an integer.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = ~"a"
    return 0
}
```

Why: Text has no bits.

Fix: Use an integer. `!` is for a `bool`.

```ev run 244
module main

fn main() -> i32 {
    let count i32 = 5
    let small u8 = 5
    return i32(~small) + ~count
}
```

### bits.shift-left

`<<` moves the bits of an integer to the left. Each place doubles the value, and losing a bit stops the program.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return "a" << 1
}
```

```ev stop i32 overflow
module main

fn main() -> i32 {
    var count i32 = 1073741824
    return count << 1
}
```

Why: Text has no bits, and the doubled value doesn't fit.

Fix: Use an integer that is wide enough.

```ev run 4
module main

fn main() -> i32 {
    let places i64 = 2
    let count i32 = 1
    return count << places
}
```

### bits.shift-right

`>>` moves the bits of an integer to the right. A negative number stays negative.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return "a" >> 1
}
```

Why: Text has no bits.

Fix: Use an integer.

```ev run 4
module main

fn main() -> i32 {
    let count i32 = -8
    return 32 >> 2 + count >> 1
}
```

### bits.shift-count

The number of places is at least 0 and less than the width of the type.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return 1 << 32
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return 1 << -1
}
```

```ev stop fixed-width shift count out of range
module main

fn main() -> i32 {
    var places = 32
    let count i32 = 1
    return count << places
}
```

```ev stop fixed-width shift count out of range
module main

fn main() -> i32 {
    var places = -1
    let count i32 = 1
    return count >> places
}
```

Why: Every bit would be gone, or the direction would change.

Fix: Check the count, or use a wider type.

```ev run 4
module main

fn main() -> i32 {
    let count i64 = 1
    return i32(count << 34 >> 32)
}
```

### text.join

`+` joins two texts. An integer or a `bool` next to a text is written as text, with the digits of its type, also in generic code.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = "a" + nil
    return 0
}
```

Why: `nil` has no text.

Fix: Join texts, integers and `bool` values.

```ev run ab1true2c4
module main

use std.cli

fn main() -> i32 {
    cli.Out("a" + "b" + 1 + true)
    cli.Out(2 + "c")
    return 4
}
```

```ev run v18446744073709551615 v-128 4
module main

use std.cli

fn show<T: Integer>(value T) -> text { return "v" + value }

fn main() -> i32 {
    let big u64 = 18446744073709551615
    cli.Out(show(big) + " " + show(i8(-128)) + " ")
    return 4
}
```

### text.join-order

Joining goes from left to right, so numbers before the first text are added.

```ev run 3a124
module main

use std.cli

fn main() -> i32 {
    cli.Out(1 + 2 + "a" + 1 + 2)
    return 4
}
```

Nothing to reject: It follows [expressions.left](#expressionsleft). Use parentheses to add first.

### text.join-other

Records, slices, maps, pointers and functions can't be joined to a text.

```ev reject EV102 line=8
module main

use std.cli

type Point struct { X i32 }

fn main() -> i32 {
    cli.Out("point: " + Point{X: 1})
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let items = []i32{1}
    let word = "items: " + items
    return 0
}
```

Why: They have no text form. Interpolation refuses them too.

Fix: Join the fields that matter.

```ev run point: 1 4
module main

use std.cli

type Point struct { X i32 }

fn main() -> i32 {
    let point = Point{X: 1}
    cli.Out("point: " + point.X + " ")
    return 4
}
```

### compare.equal

`==` is true when two values are equal.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if 4 == "4" { return 4 }
    return 0
}
```

Why: A number and a text can't be compared.

Fix: Compare values of one type.

```ev run 4
module main

fn main() -> i32 {
    if 4 == 4 && !(4 == 5) { return 4 }
    return 0
}
```

### compare.unequal

`!=` is true when two values differ.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if 4 != "4" { return 4 }
    return 0
}
```

Why: A number and a text can't be compared.

Fix: Compare values of one type.

```ev run 4
module main

fn main() -> i32 {
    if 4 != 5 && !(4 != 4) { return 4 }
    return 0
}
```

### compare.less

`<` is true when the left value comes first.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if 4 < "4" { return 4 }
    return 0
}
```

Why: A number and a text can't be compared.

Fix: Compare values of one type.

```ev run 4
module main

fn main() -> i32 {
    if 4 < 5 && !(4 < 4) { return 4 }
    return 0
}
```

### compare.less-equal

`<=` is true when the left value comes first or both are equal.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if 4 <= "4" { return 4 }
    return 0
}
```

Why: A number and a text can't be compared.

Fix: Compare values of one type.

```ev run 4
module main

fn main() -> i32 {
    if 4 <= 4 && !(5 <= 4) { return 4 }
    return 0
}
```

### compare.greater

`>` is true when the right value comes first.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if 4 > "4" { return 4 }
    return 0
}
```

Why: A number and a text can't be compared.

Fix: Compare values of one type.

```ev run 4
module main

fn main() -> i32 {
    if 5 > 4 && !(4 > 4) { return 4 }
    return 0
}
```

### compare.greater-equal

`>=` is true when the right value comes first or both are equal.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if 4 >= "4" { return 4 }
    return 0
}
```

Why: A number and a text can't be compared.

Fix: Compare values of one type.

```ev run 4
module main

fn main() -> i32 {
    if 4 >= 4 && !(4 >= 5) { return 4 }
    return 0
}
```

### compare.order

Text and characters are compared by their bytes, so `"B"` comes before `"a"`. `false` comes before `true`.

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn main() -> i32 {
    if Point{X: 1} < Point{X: 2} { return 4 }
    return 0
}
```

Why: Records have no order. [equality.order](08-records-and-enums.md#equalityorder) lists the types that have none.

Fix: Compare a field.

```ev run 4
module main

fn main() -> i32 {
    if "B" < "a" && "a" < "ab" && 'a' < 'b' && false < true { return 4 }
    return 0
}
```

### compare.no-assignment

A single `=` doesn't compare.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    if count = 4 { return count }
    return 0
}
```

Why: `=` sets a variable.

Fix: Write `==`.

```ev run 4
module main

fn main() -> i32 {
    let count = 4
    if count == 4 { return count }
    return 0
}
```

### logic.not

`!value` changes `true` to `false` and `false` to `true`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 0
    if !count { return 4 }
    return 0
}
```

Why: A number doesn't stand for true or false.

Fix: Write `count == 0`.

```ev run 4
module main

fn main() -> i32 {
    if !false && !!true { return 4 }
    return 0
}
```

### logic.and

`&&` is true when both sides are. If the left side is false, the right side isn't calculated, but its type is still checked.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if false && 1 { return 4 }
    return 0
}
```

Why: Both sides are a `bool`.

Fix: Compare the number.

```ev run acd4
module main

use std.cli

fn ask(word text, answer bool) -> bool {
    cli.Out(word)
    return answer
}

fn main() -> i32 {
    if ask("a", false) && ask("b", true) { return 1 }
    if ask("c", true) && ask("d", true) { return 4 }
    return 0
}
```

### logic.or

`||` is true when at least one side is. If the left side is true, the right side isn't calculated, but its type is still checked.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    if true || 1 { return 4 }
    return 0
}
```

Why: Both sides are a `bool`.

Fix: Compare the number.

```ev run abc4
module main

use std.cli

fn ask(word text, answer bool) -> bool {
    cli.Out(word)
    return answer
}

fn main() -> i32 {
    if ask("a", false) || ask("b", false) { return 1 }
    if ask("c", true) || ask("d", true) { return 4 }
    return 0
}
```

### pipelines.call

`value |> f(more)` means `f(value, more)`.

```ev reject EV102 line=6
module main

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return 1 |> add
}
```

```ev reject EV102 line=6
module main

fn size(word text) -> i32 { return 4 }

fn main() -> i32 {
    return 1 |> size()
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return 1 |> missing(3)
}
```

Why: It is checked like the call it stands for.

Fix: Give the other arguments in the parentheses.

```ev run 4
module main

fn subtract(a i32, b i32) -> i32 { return a - b }

fn main() -> i32 {
    return 9 |> subtract(3) |> subtract(2)
}
```

### pipelines.name

A function that needs nothing more can be written without parentheses.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    return 1 |> 3
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    return 1 |> fn(a i32) -> i32 { return a + 3 }
}
```

```ev reject EV101 line=6
module main

fn double(a i32) -> i32 { return a * 2 }

fn main() -> i32 {
    return 1 |> double + 2
}
```

Why: A call or the name of a function follows `|>`.

Fix: Name the function. Put the pipeline in parentheses to go on with its result.

```ev run 9
module main

type Rule struct { Run fn(i32) -> i32 }

fn double(a i32) -> i32 { return a * 2 }

fn main() -> i32 {
    let rule = Rule{Run: double}
    let twice = double
    return (1 |> double |> rule.Run |> twice) + 1
}
```

### pipelines.module

The function can belong to a module.

```ev reject EV102 line=6
module main

use std.text

fn main() -> i32 {
    return "a" |> text.Missing
}
```

Why: `std.text` has no such function.

Fix: Use a public function of the module.

```ev run 4
module main

use std.text

fn main() -> i32 {
    return i32("abcd" |> text.ByteLen)
}
```

### pipelines.order

The value is calculated first, once, and then the other arguments.

```ev run ab4
module main

use std.cli

fn say(word text, value i32) -> i32 {
    cli.Out(word)
    return value
}

fn add(a i32, b i32) -> i32 { return a + b }

fn main() -> i32 {
    return say("a", 1) |> add(say("b", 3))
}
```

Nothing to reject: It is the order of [calls.order](07-functions.md#callsorder).

### pipelines.mut

A pipeline can't pass its value with `mut`.

```ev reject EV102 line=7
module main

fn set(items mut []i32) { items[0] = 4 }

fn main() -> i32 {
    let items = []i32{1}
    items |> set
    return items[0]
}
```

```ev reject EV101 line=7
module main

fn set(items mut []i32) { items[0] = 4 }

fn main() -> i32 {
    let items = []i32{1}
    mut items |> set
    return items[0]
}
```

Why: There is no place to write `mut`.

Fix: Write an ordinary call.

```ev run 4
module main

fn set(items mut []i32) { items[0] = 4 }

fn main() -> i32 {
    let items = []i32{1}
    set(mut items)
    return items[0]
}
```

### interpolation.values

Text that starts with `$"` puts the value of each `${...}` into the text. The value is a text, an integer, a `bool` or a `text.Cell`.

```ev reject EV102 line=6
module main

type Point struct { X i32 }

fn main() -> i32 {
    let word = $"${Point{X: 1}}"
    return 0
}
```

```ev reject EV102 line=6
module main

type Color enum { Red Blue }

fn main() -> i32 {
    let word = $"${Color.Red}"
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = $"${'a'}"
    return 0
}
```

```ev reject EV102 line=6
module main

fn note() { }

fn main() -> i32 {
    let word = $"${note()}"
    return 0
}
```

```ev reject EV102 line=6
module main

fn pair() -> (i32, i32) { return 1, 2 }

fn main() -> i32 {
    let word = $"${pair()}"
    return 0
}
```

Why: Other values have no text form, and a call must give exactly one value.

Fix: Put in a field, or a text that you made from the value.

```ev run 4 a true 5, 4
module main

use std.cli

fn main() -> i32 {
    let count = 4
    let word = "a"
    cli.Out($"${count} ${word} ${true} ${count + 1}, ")
    return 4
}
```

### interpolation.prefix

Without the `$` before the quote, `${...}` is ordinary text. Raw text has no interpolated form.

```ev reject EV101 line=5
module main

fn main() -> i32 {
    let count = 4
    let word = $`${count}`
    return 0
}
```

Why: Only `$"` starts interpolated text.

Fix: Write `$"..."`.

```ev run ${count}${count}4
module main

use std.cli

fn main() -> i32 {
    let count = 4
    cli.Out("${count}" + `${count}`)
    return count
}
```

### interpolation.escape

In interpolated text, `\${` stands for the characters `${`. Two backslashes stand for one, so a value can follow them.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let word = $"${}"
    return 0
}
```

```ev reject EV101 line=5
module main

fn main() -> i32 {
    let count = 4
    let word = $"${count"
    return 0
}
```

Why: Every `${` that isn't escaped needs an expression and a `}`.

Fix: Write `\${`, or complete it.

```ev run ${count} \4 $ {} 4
module main

use std.cli

fn main() -> i32 {
    let count = 4
    cli.Out($"\${count} \\${count} $ {} ")
    return count
}
```

### interpolation.nesting

The expression ends at its own `}`. Quotes, braces, comments and interpolated text inside it are read as usual.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let word = $"${len("}")"
    return 0
}
```

Why: The `}` in the inner text doesn't end the expression.

Fix: Add the `}` after the expression.

```ev run <4> 1 2 4
module main

use std.cli

type Point struct { X i32 }

fn main() -> i32 {
    let count = 4
    cli.Out($"${$"<${count}>"} ${len("}") /* } */} ${Point{X: 2}.X} ")
    return count
}
```

### interpolation.lines

Interpolated text ends on the line it starts on.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let word = $"a
    b"
    return 0
}
```

Why: A quote that was forgotten is found on its own line.

Fix: Write `\n`, or join two texts.

```ev run 4
module main

use std.text

fn main() -> i32 {
    let count = 4
    return i32(text.ByteLen($"a\n${count}b"))
}
```

### interpolation.order

The expressions are calculated from left to right, each once.

```ev run ab124
module main

use std.cli

fn say(word text, value i32) -> i32 {
    cli.Out(word)
    return value
}

fn main() -> i32 {
    cli.Out($"${say("a", 1)}${say("b", 2)}")
    return 4
}
```

Nothing to reject: The order is fixed.

### interpolation.checked

The expression follows the same rules as anywhere else.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = $"${missing(1)}"
    return 0
}
```

```ev reject EV102 line=6
module main

use std.cli

fn main() -> i32 {
    let word = $"${cli.Missing(1)}"
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = $"${1 + true}"
    return 0
}
```

Why: Being part of a text changes nothing about it.

Fix: Correct the expression.

```ev run 4 4
module main

use std.cli
use std.text

fn main() -> i32 {
    cli.Out($"${text.ByteLen("abc") + 1} ")
    return 4
}
```

### formats.spec

After a `:`, a format describes how the value is written: `[[fill]align][+][#][0][width][.precision][type]`, in this order.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    let word = $"${count:}"
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 4
    let word = $"${count:x08}"
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 4
    let word = $"${count:q}"
    return 0
}
```

Why: The parts could otherwise be read in two ways.

Fix: Write them in order, or remove the `:`.

```ev run 0x000a 4
module main

use std.cli

fn main() -> i32 {
    let count i32 = 10
    cli.Out($"${count:#06x} ")
    return 4
}
```

### formats.colon

The format starts at the first `:` that isn't inside brackets or quotes.

```ev run    2 4
module main

use std.cli

fn main() -> i32 {
    let items = []i32{1, 2, 3}
    cli.Out($"${len(items[1:3]):4} ")
    return 4
}
```

Nothing to reject: No other operator is written with a `:`.

### formats.width

A width from 1 to 255 fills up short values with spaces. Text and `bool` values go to the left, and numbers to the right.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 4
    let word = $"${count:256}"
    return 0
}
```

Why: A larger width is most likely a mistake.

Fix: Use at most 255.

```ev run   42|ab  |true  |abcde|4
module main

use std.cli

fn main() -> i32 {
    let count i32 = 42
    cli.Out($"${count:4}|${"ab":4}|${true:6}|${"abcde":2}|")
    return 4
}
```

### formats.align

`<`, `>` and `^` put the value to the left, to the right and in the middle. A character before it replaces the spaces.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 4
    let word = $"${count:*<05}"
    return 0
}
```

Why: `0` fills up too, so there would be two fills.

Fix: Use one of them.

```ev run 42  |  ab|*ab*|4
module main

use std.cli

fn main() -> i32 {
    let count i32 = 42
    cli.Out($"${count:<4}|${"ab":>4}|${"ab":*^4}|")
    return 4
}
```

### formats.sign

`+` writes the sign of a positive number too, and `0` fills up with zeros after the sign.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 4
    let word = $"${count:-}"
    return 0
}
```

Why: A minus sign is always written.

Fix: Remove the `-`.

```ev run +42|00042|-0042|4
module main

use std.cli

fn main() -> i32 {
    let count i32 = 42
    let less i32 = -42
    cli.Out($"${count:+}|${count:05}|${less:05}|")
    return 4
}
```

### formats.base

`x`, `X`, `o` and `b` write an integer in base 16, 8 and 2. `#` adds `0x`, `0o` or `0b`.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let word = "a"
    let more = $"${word:x}"
    return 0
}
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 4
    let word = $"${count:#}"
    return 0
}
```

Why: Text has no base, and `#` belongs to one of these letters.

Fix: Use an integer and a letter.

```ev run ff FF 377 11111111 0xff -ff 4
module main

use std.cli

fn main() -> i32 {
    let count i32 = 255
    cli.Out($"${count:x} ${count:X} ${count:o} ${count:b} ${count:#x} ${-count:x} ")
    return 4
}
```

### formats.precision

`.count` cuts a text after that many characters.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 4
    let word = $"${count:.3}"
    return 0
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let word = $"${true:.2}"
    return 0
}
```

Why: A cut number would be a different number.

Fix: Use it for text only.

```ev run ab a   |4
module main

use std.cli

fn main() -> i32 {
    cli.Out($"${"abcd":.2} ${"abcd":4.1}|")
    return 4
}
```

### formats.variable-width

`{name}` in place of the width uses an `i32` or `i64` variable.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let width = "4"
    let word = $"${1:{width}}"
    return 0
}
```

Why: A width is a number.

Fix: Use an integer variable.

```ev run   4|4
module main

use std.cli

fn main() -> i32 {
    let width i32 = 3
    let count i32 = 4
    cli.Out($"${count:{width}}|")
    return 4
}
```

### formats.character

`c` writes a `byte` as the character with that number.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count i32 = 97
    let word = $"${count:c}"
    return 0
}
```

Why: Only a `byte` surely stands for a character.

Fix: Write `byte(count)`.

```ev run a4
module main

use std.cli

fn main() -> i32 {
    let count i32 = 97
    cli.Out($"${byte(count):c}")
    return 4
}
```
