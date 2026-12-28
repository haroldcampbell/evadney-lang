# New types and aliases

M84 made `type Name Base` a new type, spelled aliases `alias type Name = Type`,
and refused an alias of a simple type. `8401-values.ev` and `8412-modules/` are
its own fixtures.

The programs in `adapted/` are copies of earlier fixtures that used
`type Name = Type`. Each has the path of its original under `testdata/`, which
is kept unchanged as history and no longer builds:

| Copy | Change |
| --- | --- |
| `m21/`, `m47/testing/nested_test.ev`, `m51/nested_test.ev`, `m65-variadics-and-spread/6521-variadic-calls.ev`, `m78-generic-types/7801-types.ev` | `alias type` |
| `m25/capabilities/` | copied from `m73-scope-tracing/adapted/`; `alias type` |
| `m26/boundaries.ev` | copied from `m82-remove-any/adapted/`; `i64` in place of `Counter` |
| `m38/3814/resolved/` | `i64` in place of `Count` |
| `m55/vm/g6_i64.ev` | `i64` in place of `Counter` |

`m21/cycle.ev`, `m21/wrong-arity.ev` and `m34/3402-duplicate.ev` are rejected
programs, which the formatter can't read. Their tests write the new form.
