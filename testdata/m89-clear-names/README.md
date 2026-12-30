# M89 fixtures

`adapted/` holds copies of earlier fixtures, changed for the M89 rules.

- `m15/helper.ev` is `testdata/m15/local/src/helper.ev` with `math.AddTwo`. The original stays.
- `403/` is `testdata/m4/403-visibility-ambiguity`, its `ambiguous` and `variants` cases, in
  today's module layout and type names. A bare name of an imported function is now refused, so
  `ambiguous.ev` and `single-import.ev` expect the new message, and `local-clash.ev` runs the
  program's own function. The originals are in Git history.

`310-cli-stdin.ev`, `read-limit_test.ev` and `format.expected.ev` come from
`testdata/m41/regressions/m3`, for cases 8946–8948. `type-names.txt` lists the built-in type
names in the reference's "Types and literals" table; `removed_forms_test.ev` accepts only these.
