# 13 · Macros

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 13`. A failing rule records a
difference between the contract and the compiler.

### quotes.value

`quote! { expression }` gives the expression itself as data, a `syntax.Node`. It is never calculated.

```ev reject EV102 line=4
module main

fn main() -> i32 {
    let node = quote! { 1 + 2 }
    return 0
}
```

```ev reject EV101 line=6
module main

use std.syntax

fn main() -> i32 {
    let node = quote! { }
    return 0
}
```

```ev reject EV101 line=6
module main

use std.syntax

fn main() -> i32 {
    let node = quote! { let count = 1 }
    return 0
}
```

```ev reject EV101 line=6
module main

use std.syntax

fn main() -> i32 {
    let node = quote ! { 1 + 2 }
    return 0
}
```

Why: It holds one expression, needs `use std.syntax`, and has no space before the `!`.

Fix: Import the module, and quote an expression.

```ev run 4
module main

use std.cli
use std.syntax

fn say() -> i32 {
    cli.Out("a")
    return 1
}

fn main() -> i32 {
    let node = quote! { say() + 2 }
    if node.Kind == "binary" && len(node.Children) == 2 { return 4 }
    return 0
}
```

### quotes.checked

The expression in a quote is checked like any other.

```ev reject EV102 line=6
module main

use std.syntax

fn main() -> i32 {
    let node = quote! { 1 && true }
    return 0
}
```

```ev reject EV102 line=6
module main

use std.syntax

fn main() -> i32 {
    let node = quote! { missing + 1 }
    return 0
}
```

Why: The data describes a correct expression, with its types.

Fix: Correct the expression.

```ev run 4
module main

use std.syntax

fn main() -> i32 {
    let count = 1
    let node = quote! { count > 0 && true }
    if node.Kind == "" { return 0 }
    return 4
}
```

### macros.declaration

`macro Name(value T) -> R { return quote! { ... } }` declares a macro. It has typed parameters, one result, and nothing but the `return` of a quote.

```ev reject EV102 line=3
module main

macro Same(value i32) -> i32 { return value }

fn main() -> i32 {
    return 0
}
```

```ev reject EV101 line=4
module main

macro Same(value i32) -> i32 {
    let count = 1
    return quote! { splice(value) }
}

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

macro Same(value i32) { return quote! { splice(value) } }

fn main() -> i32 {
    return 0
}
```

```ev reject EV102 line=3
module main

macro Same(value i32) -> (i32, i32) { return quote! { splice(value) } }

fn main() -> i32 {
    return 0
}
```

Why: A macro is a pattern for one expression.

Fix: Put steps in a function, and call it from the quote.

```ev run 4
module main

macro Twice(value i32) -> i32 {
    return quote! { splice(value) + splice(value) }
}

fn main() -> i32 {
    return Twice!(2)
}
```

### macros.result

The quoted expression must have the type of the result. This is checked even when nobody uses the macro.

```ev reject EV102 line=4
module main

macro Positive(value i32) -> bool {
    return quote! { splice(value) + 1 }
}

fn main() -> i32 {
    return 0
}
```

Why: An `i32` isn't a `bool`.

Fix: Correct the type or the expression.

```ev run 4
module main

macro Positive(value i32) -> bool {
    return quote! { splice(value) > 0 }
}

fn main() -> i32 {
    if Positive!(1) { return 4 }
    return 0
}
```

### macros.splice

`splice(name)` stands for the argument of that parameter. It works only in the quote of a macro, and takes only the name of a parameter.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 1
    return splice(count)
}
```

```ev reject EV102 line=3
module main

macro Next(value i32) -> i32 { return quote! { splice(other) } }

fn main() -> i32 {
    return Next!(1)
}
```

```ev reject EV102 line=3
module main

macro Next(value i32) -> i32 { return quote! { splice(value + 1) } }

fn main() -> i32 {
    return Next!(1)
}
```

```ev reject EV102 line=3
module main

macro Next(value i32) -> i32 { return quote! { value + 1 } }

fn main() -> i32 {
    return Next!(1)
}
```

Why: In the quote, the parameter itself has no value.

Fix: Write `splice(value) + 1`.

```ev run 4
module main

macro Next(value i32) -> i32 { return quote! { splice(value) + 1 } }

fn main() -> i32 {
    return Next!(3)
}
```

### macros.once

Each argument is calculated once, in the order of the call, however often the macro uses it.

```ev run ab4
module main

use std.cli

macro Difference(a i32, b i32) -> i32 {
    return quote! { splice(b) - splice(a) + splice(b) - splice(a) }
}

fn count(word text, value i32) -> i32 {
    cli.Out(word)
    return value
}

fn main() -> i32 {
    return Difference!(count("a", 1), count("b", 3))
}
```

Nothing to reject: It works like the arguments of a function.

### macros.call

`Name!(...)` uses a macro, and `Name(...)` calls a function. The arguments are counted and checked in the same way.

```ev reject EV102 line=8
module main

macro Twice(value i32) -> i32 {
    return quote! { splice(value) + splice(value) }
}

fn main() -> i32 {
    return Twice(2)
}
```

```ev reject EV102 line=6
module main

fn twice(value i32) -> i32 { return value * 2 }

fn main() -> i32 {
    return twice!(2)
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    return Twice!(2)
}
```

```ev reject EV102 line=8
module main

macro Twice(value i32) -> i32 {
    return quote! { splice(value) + splice(value) }
}

fn main() -> i32 {
    return Twice!(2, 3)
}
```

```ev reject EV102 line=8
module main

macro Twice(value i32) -> i32 {
    return quote! { splice(value) + splice(value) }
}

fn main() -> i32 {
    return Twice!("a")
}
```

Why: The `!` shows that the code is built when the program is checked.

Fix: Write `!` for macros only, and pass what the declaration lists.

```ev run 4
module main

macro Twice(value i32) -> i32 {
    return quote! { splice(value) + splice(value) }
}

macro FourTimes(value i32) -> i32 { return quote! { Twice!(Twice!(splice(value))) } }

fn main() -> i32 {
    return FourTimes!(1)
}
```

### macros.names

Names in the quote mean what they mean where the macro is declared, not where it is used.

```ev reject EV102 line=3
module main

macro Add(value i32) -> i32 { return quote! { splice(value) + count } }

fn main() -> i32 {
    let count i32 = 3
    return Add!(1)
}
```

Why: `count` doesn't exist at the macro.

Fix: Pass it as an argument.

```ev run 49
module main

macro Add(value i32) -> i32 { return quote! { splice(value) + more() } }

fn more() -> i32 { return 3 }

fn main() -> i32 {
    let more = fn() -> i32 { return 9 }
    return Add!(1) * 10 + more()
}
```

### macros.statements

A quote can hold a function literal, and so statements.

```ev run 4
module main

macro Next(value i32) -> i32 {
    return quote! { fn(count i32) -> i32 {
        let more = count + 1
        return more
    }(splice(value)) }
}

fn main() -> i32 {
    return Next!(3)
}
```

Nothing to reject: A function literal is an expression.

### macros.limit

A macro that uses itself is refused when the expansion gets too large.

```ev reject EV105 line=3
module main

macro Again(value i32) -> i32 { return quote! { Again!(splice(value)) } }

fn main() -> i32 {
    return Again!(1)
}
```

Why: It would never end.

Fix: Use a function to repeat something.

```ev run 10
module main

fn sum(count i32) -> i32 {
    if count == 0 { return 0 }
    return count + sum(count - 1)
}

macro Sum(value i32) -> i32 { return quote! { sum(splice(value)) } }

fn main() -> i32 {
    return Sum!(4)
}
```
