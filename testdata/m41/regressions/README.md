# M4.1 regression adaptations of earlier fixtures

These are the M1–M4 regression inputs that current tests run, in the
lowercase spellings that M4.1 introduced. In M2 case 218, `text("wrong")`
replaces `Bool(false)` to keep testing an actual lowered token at the same
byte span.

M89 deleted the originals in `testdata/conformance`, `m2`, `m3` and `m4`, and
the copies that no test ran. Commit `188bb90` (M94) is the last on `main` that
has them all.
