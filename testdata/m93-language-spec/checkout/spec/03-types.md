# Types

### types.value

A function returns a value of its result type.

Why: Another type could lose information.
Fix: Return a number.

```ev reject EV102 line=2
module main
fn main() -> i32 { return false }
```

```ev run 7
module main
fn main() -> i32 { return 7 }
```

### types.linked

Integers can be added.

Nothing to reject: this rule only shows a linked test.
Tests: accept sample/sample_test.ev:TestLinked

### types.future

Undecided: Should this work? Today it fails.
