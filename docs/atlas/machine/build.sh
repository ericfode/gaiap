#!/bin/sh
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-$here/core.wasm}
source=${2:-$here/core/core.c}
${CLANG:-clang} --target=wasm32 -std=c2x -O2 -nostdlib -ffreestanding -fno-math-errno -fvisibility=hidden \
  -mbulk-memory -msign-ext -mnontrapping-fptoint -mmutable-globals -mmultivalue \
  -Wall -Wextra -Wno-unused-parameter \
  -Wl,--no-entry -Wl,-O3 -Wl,--strip-all -Wl,--gc-sections -Wl,--stack-first -Wl,-z,stack-size=262144 -Wl,--export=__stack_pointer \
  -o "$out" "$source"
chmod 644 "$out"
ls -l "$out"
[ $# -gt 0 ] || node "$here/pack.mjs"
