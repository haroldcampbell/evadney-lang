# Fixtures without `any`

M82 removed the type `any`. The programs in `adapted/` are copies of earlier
fixtures with a concrete type, a type parameter or `interface` in its place.
Each has the path of its original under `testdata/`, which is kept unchanged as
history and no longer builds:

| Copy | Change |
| --- | --- |
| `m26/boundaries.ev` | `Through` has a type parameter |
| `m43-concurrency/opaque_capture.ev` | the captured variable is an `interface` |
| `m55/eq/array_boundaries.ev` | copied from `m70-records-are-values/adapted/`; `boxed` is an `interface` |
| `m55/eq/byte_overflow.ev` | `boxed` is a `byte`; the mode `any` is `value` |
| `m62-formatted-interpolation/6217-plain.ev` | `anything` is an `i32` |
| `m65-variadics-and-spread/6524-callee-storage.ev` | `Log` takes `...interface` |
| `m78-generic-types/7803-modules/` | the variant `Any` holds an `i32` |

`testdata/m55/eq/any_*.ev`, `testdata/m41/452-any.ev` and `testdata/m22/any.ev`
test `any` itself. They have no copy.
