#!/bin/sh
set -e
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
${CLANG:-clang} -std=gnu2x -O2 -fno-math-errno -Wall -Wextra -Wno-unused-parameter -Wno-unused-function -o "$work/compare" "$here/compare.c" -lm
sh "$here/../../build.sh" "$work/replay.wasm" "$here/replay.c" > /dev/null
for sweep in 'l 1' 'v 1' 'm 20' 'd 20' 'x 8' 'c 20'; do
  { "$work/compare" $sweep "${1:-1}" tell 2> "$work/found" || touch "$work/failed"; } | node "$here/replay.mjs" "$work/replay.wasm" || touch "$work/failed"
  cat "$work/found"
done
[ ! -e "$work/failed" ]
