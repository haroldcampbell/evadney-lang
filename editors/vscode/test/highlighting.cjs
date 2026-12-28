const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const { Registry, INITIAL } = require("vscode-textmate");
const oniguruma = require("vscode-oniguruma");

const extension = path.join(__dirname, "..");
const readJSON = (name) => JSON.parse(readFileSync(path.join(extension, name), "utf8"));

async function main() {
  const manifest = readJSON("package.json");
  const [language] = manifest.contributes.languages;
  const [contribution] = manifest.contributes.grammars;
  assert.equal(language.id, "evadney");
  assert.deepEqual(language.extensions, [".ev"]);
  assert.equal(contribution.language, language.id);
  assert.deepEqual(readJSON(language.configuration).comments, {
    lineComment: "//",
    blockComment: ["/*", "*/"]
  });

  await oniguruma.loadWASM(readFileSync(require.resolve("vscode-oniguruma/release/onig.wasm")));
  const registry = new Registry({
    onigLib: Promise.resolve({
      createOnigScanner: oniguruma.createOnigScanner,
      createOnigString: oniguruma.createOnigString
    }),
    loadGrammar: async () => readJSON(contribution.path)
  });
  const grammar = await registry.loadGrammar(contribution.scopeName);
  assert.equal(contribution.scopeName, "source.evadney");
  const lines = [
    ...readFileSync(path.join(__dirname, "highlighting.ev"), "utf8").split("\n"),
    // The formatter would join these on one line.
    "from auth use {",
    "  web, // tokens",
    "  client.linux as native,",
    "} // end",
    "type Scope enum<text> {}",
    "alias type Handler = fn(i32) -> bool",
    "let alias = 3",
    "type OrderId i64",
    'type Reports enum<authority.Scope> { Write: "reports.write" }',
    "fn write(values mut []i32) { values[0] = 42 }",
    "fn forward(values mut []i32) {",
    "  let callback fn(mut []i32) = write",
    "  callback(mut values)",
    "}",
    "fn attach(list ?*mut Node, done *mut i64) {",
    "  let node = list ?? &mut Node{}",
    "}",
    "let any interface = value"
  ];
  let state = INITIAL;
  const tokens = lines.map((line) => {
    const result = grammar.tokenizeLine(line, state);
    state = result.ruleStack;
    return result.tokens;
  });

  function check(lineStart, fragment, expected) {
    const lineIndex = lines.findIndex((line) => line.trimStart().startsWith(lineStart));
    assert.ok(lineIndex >= 0, lineStart);
    const start = lines[lineIndex].indexOf(fragment);
    assert.ok(start >= 0, fragment);
    for (let offset = start; offset < start + fragment.length; offset += 1) {
      const token = tokens[lineIndex].find(({ startIndex, endIndex }) =>
        startIndex <= offset && offset < endIndex
      );
      assert.equal(token?.scopes[0], contribution.scopeName);
      assert.equal(token?.scopes.at(-1), expected, `${lineStart}: ${fragment} at ${offset}`);
    }
  }

  check("type Scope", "enum", "storage.type.evadney");
  // M84: aliases and new types.
  check("alias type", "alias", "storage.modifier.evadney");
  check("alias type", "type", "storage.type.declaration.evadney");
  check("alias type", "Handler", "entity.name.type.evadney");
  check("let alias", "alias", "source.evadney");
  check("type OrderId", "OrderId", "entity.name.type.evadney");
  check("type OrderId", "i64", "support.type.primitive.evadney");
  check("type Reports", "authority.Scope", "entity.name.type.evadney");
  check("module", "main", "entity.name.namespace.evadney");
  check("use", "std.syntax", "entity.name.namespace.evadney");
  check("from data", "from", "keyword.other.module.evadney");
  check("from data", "data", "entity.name.namespace.evadney");
  check("from data", "use", "keyword.other.module.evadney");
  check("from data", "db.rows", "entity.name.namespace.evadney");
  check("from data", "as", "keyword.other.module.evadney");
  check("from data", "store", "entity.name.namespace.evadney");
  check("from auth", "from", "keyword.other.module.evadney");
  check("from auth", "auth", "entity.name.namespace.evadney");
  check("from auth", "use", "keyword.other.module.evadney");
  check("from auth", "{", "punctuation.section.block.begin.evadney");
  check("web,", "web", "entity.name.namespace.evadney");
  check("web,", ",", "punctuation.separator.evadney");
  check("web,", "// tokens", "comment.line.double-slash.evadney");
  check("client.linux", "client.linux", "entity.name.namespace.evadney");
  check("client.linux", "as", "keyword.other.module.evadney");
  check("client.linux", "native", "entity.name.namespace.evadney");
  check("} // end", "}", "punctuation.section.block.end.evadney");
  check("let from", "from", "source.evadney");
  check("let as", "as", "source.evadney");
  check("let as", "from", "source.evadney");
  check("/*", "Nested-looking /* delimiters end here", "comment.block.evadney");
  check("/*", "Score", "entity.name.type.evadney");
  check("/*", "42", "constant.numeric.integer.evadney");
  check("//", '"not text"', "comment.line.double-slash.evadney");
  check("macro", "Twice", "entity.name.function.evadney");
  check("macro", "i32", "support.type.primitive.evadney");
  check("return quote", "quote!", "keyword.other.quote.evadney");
  check("return quote", "splice", "support.function.splice.evadney");
  check("fn main", "main", "entity.name.function.evadney");
  check("let return_value", "return_value", "source.evadney");
  check("let return_value", "quote!", "string.quoted.double.evadney");
  check("let return_value", '\\"', "constant.character.escape.evadney");
  check("let return_value", "/* delimiter */", "string.quoted.double.evadney");
  check("let raw", "// literal", "string.quoted.other.raw.evadney");
  check("line two", "\\n /* literal */", "string.quoted.other.raw.evadney");
  check("let marker", "\\x41", "constant.character.escape.evadney");
  check("let quote", "quote", "source.evadney");
  check("let quote", "true", "constant.language.evadney");
  check("if quote", "len", "support.function.builtin.evadney");
  check("return Twice!", "Twice!", "entity.name.function.macro.evadney");
  check("return Twice!", "|>", "keyword.operator.evadney");
  check("fn attach", "?*", "keyword.operator.evadney");
  check("fn attach", "mut", "storage.modifier.evadney");
  // any is no type since M82 (case 8253).
  check("let any", "any", "source.evadney");
  check("let any", "interface", "support.type.primitive.evadney");
  check("let node", "??", "keyword.operator.evadney");
  check("let node", "&", "keyword.operator.evadney");
  check("let node", "mut", "storage.modifier.evadney");
  check("let mask", "0xff_ff", "constant.numeric.integer.evadney");
  check("fn total", "...", "keyword.operator.evadney");
  check("fn total", "i32", "support.type.primitive.evadney");
  check("fn total", "i64", "support.type.primitive.evadney");
  check("let each", "...", "keyword.operator.evadney");
  check("return len([] i32", "...", "keyword.operator.evadney");
  check("fn write", "mut", "storage.modifier.evadney");
  check("let callback", "mut", "storage.modifier.evadney");
  check("callback(mut", "mut", "storage.modifier.evadney");
  check("let shown", "mask ", "string.interpolated.evadney");
  check("let shown", "${", "punctuation.section.embedded.begin.evadney");
  check("let shown", ":#010x", "constant.other.placeholder.evadney");
  check("let shown", "len", "support.function.builtin.evadney");
  check("let shown", ":4", "constant.other.placeholder.evadney");
  check("let shown", '"<3', "constant.other.placeholder.evadney");
  check("let shown", "width", "variable.other.evadney");
  console.log("48 highlighting checks passed");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
