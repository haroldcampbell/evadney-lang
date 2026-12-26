#!/bin/sh
set -eu

if [ "$#" -ne 1 ]; then
  echo 'usage: scripts/install.sh PREFIX' >&2
  exit 2
fi
mkdir -p "$1/bin"
prefix=$(CDPATH= cd -- "$1" && pwd -P)
release=
if [ -n "${EV_RELEASE_DIR:-}" ]; then
  release=$(CDPATH= cd -- "$EV_RELEASE_DIR" && pwd -P)
fi
CDPATH= cd -- "$(dirname "$0")/.."
release=${release:-$PWD/release/darwin-arm64}
if [ "$(uname -s)" != Darwin ] || [ "$(uname -m)" != arm64 ]; then
  echo 'install: the M6 prebuilt distribution supports darwin/arm64' >&2
  exit 2
fi
(cd "$release" && shasum -a 256 -c SHA256SUMS >/dev/null)
runner_source=${EV_INSTALL_RUNNER:-$release/ev}
test -x "$runner_source"
mkdir -p "$prefix/lib/ev/src/stdlib" "$prefix/share/ev"
cp "$runner_source" "$prefix/bin/ev"
cp "$release/compiler.evb" "$prefix/lib/ev/compiler.evb"
cp "$release/toolchain.evb" "$prefix/lib/ev/toolchain.evb"
cp -R "$release/src/stdlib/." "$prefix/lib/ev/src/stdlib/"
cp "$release/VERSION.json" "$release/PROVENANCE.md" "$release/PROVENANCE.json" "$release/LICENSE-NOTICE" "$release/ACTIVE-SOURCES.txt" "$release/HOST-ABI.json" "$prefix/share/ev/"
cp -R "$release/bootstrap" "$release/scripts" "$release/toolchain" "$prefix/share/ev/"
chmod 755 "$prefix/bin/ev"
chmod 755 "$prefix/share/ev/scripts/rebuild-m61.sh"
chmod 755 "$prefix/share/ev/scripts/rebuild-m62.sh"
