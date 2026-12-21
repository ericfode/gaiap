#!/usr/bin/env bash
set -euo pipefail

work=$(realpath "$1")
packs=$(realpath "$2")
shift 2
cd "$work/rattle"
source bootstrap/steps.sh
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache

machine() {
  lscpu | grep -E 'Model name|^CPU\(s\)'
  free -m
  df -h / /mnt
}

swap() {
  local file=${SWAPFILE:-/mnt/rattle.swap}
  sudo fallocate -l "$1" "$file"
  sudo chmod 600 "$file"
  sudo mkswap "$file" > /dev/null
  sudo swapon "$file"
}

unpack() {
  local pack
  mkdir -p build
  for pack in "$packs"/*.tar.zst; do
    [ -e "$pack" ] || continue
    tar --extract --zstd --file "$pack" --directory build
    rm "$pack"
  done
}

pack() {
  tar --create --use-compress-program 'zstd -T0 -3' --file "$packs/$1.tar.zst" --directory build "${@:2}"
  ls -l "$packs"
}

antt_job() {
  (cd ../antt && rustup toolchain install && rustup target add x86_64-unknown-linux-musl)
  mkdir -p build/stage{1..5}
  build_antt
  generate_sources
  bootstrap/mounts/generate.sh
  sha256sum build/cargo/release/antt
  pack antt cargo/release/antt cargo/antt compiler mounts call-table x86-model
}

timed_stage1() {
  source bootstrap/steps.sh
  export TIME="/usr/bin/time -a -o $PWD/build/stage1/times -f %e,%U,%M,%x,%C"
  compile_with_antt build/stage1/bootstrap
}

relay_job() {
  local status=0
  swap 24G
  export JOBS=4 room=36GiB
  export -f timed_stage1
  timeout --kill-after 60 "$2" bash -c timed_stage1 || status=$?
  sed -E 's/,[^,]*nf .*src\/Step/ /; s/\.antt value$//' build/stage1/times
  ls build/stage1/bootstrap.work | sed -E 's/[0-9].*//' | sort | uniq -c
  du -sh build/stage1/*
  pack "$1" cargo/release/antt cargo/antt compiler mounts call-table x86-model stage1
  [ "$status" = 0 ] || [ "$status" = 124 ]
}

machine
unpack
"$1_job" "${@:2}"
machine
