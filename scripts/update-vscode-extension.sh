#!/bin/sh
set -eu

# Package the VS Code extension from this checkout and install it.
#   sh scripts/update-vscode-extension.sh             package and install
#   sh scripts/update-vscode-extension.sh --package   package only
# Needs Node.js 22.11 or newer and npm. Installing also needs VS Code's `code`
# command. Set EV_CODE to use another editor's command, such as cursor.
# Extra options for that command go in EV_CODE_OPTIONS.
fail() { printf 'update-vscode-extension: %s\n' "$*" >&2; exit 1; }

install=yes
case "$#:${1:-}" in
  0:) ;;
  1:--package) install= ;;
  *) echo 'usage: sh scripts/update-vscode-extension.sh [--package]' >&2; exit 2 ;;
esac

cd -- "$(dirname "$0")/../editors/vscode"
code=${EV_CODE:-code}
command -v node >/dev/null || fail 'Node.js is not on PATH'
[ -z "$install" ] || command -v "$code" >/dev/null ||
  fail "$code is not on PATH; in VS Code run \"Shell Command: Install 'code' command in PATH\""

name=$(node -p 'const p = require("./package.json"); p.publisher + "." + p.name')
version=$(node -p 'require("./package.json").version')
vsix=$PWD/evadney-language-$version.vsix

[ -x node_modules/.bin/vsce ] || npm ci --no-audit --no-fund
# Node 22.11 loads the packaging tool only with this option; later versions accept it.
NODE_OPTIONS="${NODE_OPTIONS:-} --experimental-require-module" \
  node_modules/.bin/vsce package --allow-missing-repository --out "$vsix"
[ -n "$install" ] || { printf 'Packaged %s\n' "$vsix"; exit 0; }

# --force also replaces an installed copy of the same version.
# shellcheck disable=SC2086
"$code" ${EV_CODE_OPTIONS:-} --install-extension "$vsix" --force
# shellcheck disable=SC2086
"$code" ${EV_CODE_OPTIONS:-} --list-extensions --show-versions | grep -qx "$name@$version" ||
  fail "$name@$version is not installed"
printf 'Installed %s@%s. Run "Developer: Reload Window" in open windows.\n' "$name" "$version"
