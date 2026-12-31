# 1 · Source text

Each rule pairs a program that should be rejected with a working alternative.
Run the examples with `ev verify spec --chapter 1`. A failing rule records a
difference between the contract and the compiler.

### source.header

A file starts with one `module` line that names its module.

```ev reject EV101 line=1
fn main() -> i32 { return 4 }
```

```ev reject EV101 line=2
module main
module other

fn main() -> i32 { return 4 }
```

Why: The compiler needs the name of the module before anything in it.

Fix: Write one `module` line, first.

```ev run 4
module main

fn main() -> i32 { return 4 }
```

### source.header-comments

Comments and empty lines can come before the `module` line.

```ev run 4
// Prints four.

/* The entry
   of a program. */
module main

fn main() -> i32 { return 4 }
```

Nothing to reject: A comment never changes what a program means.

### source.imports-first

The `use` lines follow the `module` line, before every declaration.

```ev reject EV101 line=5
module main

fn four() -> i32 { return 4 }

use std.cli

fn main() -> i32 { return four() }
```

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    use std.cli
    cli.Out("a")
    return count
}
```

Why: A reader finds everything a file depends on in one place.

Fix: Move the line to the top of the file.

```ev run a4
module main

use std.cli

fn four() -> i32 { return 4 }

fn main() -> i32 {
    cli.Out("a")
    return four()
}
```

### source.top-level

Outside functions, a file holds only declarations: functions, types, aliases, constraints and macros. `let`, `var` and statements belong in a function.

```ev reject EV101 line=3
module main

let count = 4

fn main() -> i32 {
    return 4
}
```

```ev reject EV101 line=3
module main

var count = 4

fn main() -> i32 {
    return count
}
```

```ev reject EV101 line=3
module main

print(4)

fn main() -> i32 {
    return 4
}
```

Why: Nothing runs before `main`, and modules share no variables.

Fix: Move it into a function.

```ev run 4
module main

fn count() -> i32 {
    let count = 4
    return count
}

fn main() -> i32 {
    return count()
}
```

### source.inner-declarations

Functions and types are declared at the top level, not inside a function.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    fn four() -> i32 { return 4 }
    return four()
}
```

```ev reject EV102 line=4
module main

fn main() -> i32 {
    type Point struct { X i32 }
    return 0
}
```

Why: A declaration belongs to the module, not to a block.

Fix: Move it out, or put a function literal in a variable.

```ev run 4
module main

type Point struct { X i32 }

fn main() -> i32 {
    let four = fn() -> i32 { return 4 }
    return Point{X: four()}.X
}
```

### source.line-comment

`//` starts a comment that ends with the line.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    # count
    return 4
}
```

Why: `#` doesn't start a comment.

Fix: Write `//`.

```ev run 4
module main

fn main() -> i32 {
    // return 1
    return 4 // return 2
}
```

### source.block-comment

`/*` starts a comment that ends at the first `*/`, on the same line or a later one. It can stand between any two words.

```ev reject EV101 line=5
module main

fn main() -> i32 {
    let count = 4
    /* never closed
    return count
}
```

Why: Everything up to the end of the file would be a comment.

Fix: Close it with `*/`.

```ev run 4
module main

fn main() -> i32 {
    let count /* how
    many */ = 1 + /* three */ 3
    return count
}
```

### source.nested-comment

Block comments don't nest.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    /* outer /* inner */ rest */
    return 4
}
```

Why: The first `*/` ends the comment, so `rest */` is code.

Fix: Use `//` around text that holds a block comment.

```ev run 4
module main

fn main() -> i32 {
    // outer /* inner */ rest
    return 4
}
```

### source.comment-in-text

In a text or character literal, `//` and `/*` are ordinary characters.

```ev run // a /* b *//*4
module main

use std.cli

fn main() -> i32 {
    cli.Out("// a /* b */")
    cli.Out(`/*`)
    return 4
}
```

Nothing to reject: A literal ends only at its closing quote.

### source.name

A name consists of the letters `a` to `z` and `A` to `Z`, digits and `_`. It doesn't start with a digit.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let 1st = 4
    return 4
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let first-count = 4
    return 4
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let café = 4
    return 4
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let count$ = 4
    return 4
}
```

Why: Other characters are operators, or look alike in some fonts.

Fix: Use letters, digits and `_`.

```ev run 4
module main

fn main() -> i32 {
    let _first = 1
    let count_2nd = 3
    return _first + count_2nd
}
```

### source.name-case

Names that differ in upper and lower case are different names.

```ev reject EV102 line=5
module main

fn main() -> i32 {
    let count = 4
    return Count
}
```

Why: `Count` was never declared.

Fix: Use the same letters as the declaration.

```ev run 45
module main

fn main() -> i32 {
    let count = 4
    let Count = 5
    return count * 10 + Count
}
```

### source.syntax-words

A language keyword can't be a name: `module`, `use`, `fn`, `macro`, `type`, `struct`, `enum`, `constraint`, `map`, `let`, `var`, `return`, `if`, `else`, `switch`, `case`, `default`, `match`, `for`, `break`, `continue`, `try`, `catch`, `finally`, `throw` and `defer`. The error says that the word is a keyword.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let if = 1
    return if
}
```

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let type = 1
    return type
}
```

```ev reject EV101 line=3
module main

fn same(for i32) -> i32 { return for }

fn main() -> i32 {
    return same(4)
}
```

```ev reject EV101 line=3
module main

type match struct { X i32 }

fn main() -> i32 {
    return 4
}
```

Why: A word that means two things is hard to read.

Fix: Choose another name, such as `kind` for `type`.

```ev run 4
module main

fn main() -> i32 {
    let kind = 4
    return kind
}
```

### source.semicolon

A `;` can end a statement. It is needed only to separate statements on one line, and doesn't stand alone.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    let count = 4;;
    return count
}
```

Why: There is no empty statement.

Fix: Write one `;`, or none.

```ev run 4
module main

fn main() -> i32 {
    let left = 1; let right = 3; return left + right;
}
```

### source.same-line

Two statements on one line need a `;` between them. This holds after a block too: a statement that starts on the line where an `if` or a `for` ends needs one. No `;` is needed before `}`.

```ev reject EV101 line=4
module main

fn main() -> i32 {
    var count = 1 count = 2
    return count
}
```

```ev reject EV101 line=4
module main

fn pick(ready bool) -> i32 {
    if ready { return 4 } return 1
}

fn main() -> i32 {
    return pick(true)
}
```

Why: Without it, the end of the first statement is hard to see.

Fix: Write the `;`, or start a new line.

```ev run 2
module main

fn main() -> i32 {
    var count = 1; count = 2
    return count
}
```

### source.continuation

An expression, a call or a list can go on over several lines. A line that starts with an operator, `.` or `(` continues the line before it.

```ev reject EV102 line=6
module main

fn four() -> i32 { return 4 }

fn main() -> i32 {
    let read = four
    (1 + 3)
    return 0
}
```

Why: This calls `four(1 + 3)`, and `four` takes no arguments.

Fix: End the line before with `;`, or remove the parentheses.

```ev run 4
module main

type Point struct { X i32 }

fn add(
    a i32,
    b i32
) -> i32 {
    return a +
        b
}

fn main() -> i32 {
    let point = Point{X: 1}
    return add(
        point
            .X,
        1
            + 2
    )
}
```

### source.brace-line

An opening brace can start the next line. So can `else`.

```ev run 4
module main

fn main() -> i32 {
    if false
    {
        return 1
    }
    else
    {
        return 4
    }
}
```

Nothing to reject: Spaces and line breaks between words have no meaning here. `ev fmt` chooses one layout.

### source.text-line-break

Text in double quotes ends on the line where it starts, with or without `$`.

```ev reject EV101 line=6
module main

use std.cli

fn main() -> i32 {
    cli.Out("one
    two")
    return 0
}
```

```ev reject EV101 line=7
module main

use std.cli

fn main() -> i32 {
    let n = 1
    cli.Out($"one ${n}
    two")
    return 0
}
```

Why: A forgotten closing quote would take in the lines that follow.

Fix: Write `\n` for a line break, or use raw text in backquotes, which can span lines.

```ev run 7
module main

fn main() -> i32 {
    return i32(len("one\ntwo"))
}
```

```ev run 7
module main

fn both() -> text { return `one
two` }

fn main() -> i32 {
    return i32(len(both()))
}
```
