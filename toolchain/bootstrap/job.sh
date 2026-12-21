#!/usr/bin/env bash
set -euo pipefail

here=$(dirname "$(realpath "$0")")
mkdir -p "$2/made"
packs=$(realpath "$2")
cd "$1/rattle"
job=$3
shift 3
source bootstrap/steps.sh
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache
work=build/stage1/bootstrap.work
small=(compiler mounts call-table x86-model)
top=compiler/cli/rattle

machine() {
  lscpu | grep -E 'Model name|^CPU\(s\)'
  free -m
  df -h /
}

make_room() {
  sudo fallocate -l 24G /swap.rattle
  sudo chmod 600 /swap.rattle
  sudo mkswap /swap.rattle > /dev/null
  sudo swapon /swap.rattle
  [ -x /usr/bin/time ] || sudo apt-get install --yes time
}

make_jail() {
  command -v bwrap > /dev/null || { sudo apt-get update --quiet; sudo apt-get install --yes bubblewrap; }
  sudo sysctl --quiet --write kernel.apparmor_restrict_unprivileged_userns=0
}

unpack() {
  local pack
  mkdir -p build/stage{1..5}
  find "$packs" -name '*.tar.zst' | sort | while read -r pack; do
    tar --extract --zstd --file "$pack" --directory build
    rm "$pack"
  done
  if [ -d $work/src ]; then
    find $work/src -maxdepth 1 -name '*.antt' -printf 'pub mod %f\n' | sed 's/\.antt$//' | grep -vx 'pub mod Lib' | sort > build/modules
    sort -u build/modules $work/src/Lib.antt > build/modules.new
    mv build/modules.new $work/src/Lib.antt
  fi
  touch build/unpacked
}

pack() {
  tar --create --use-compress-program 'zstd -T0 -3' --file "$packs/made/state.tar.zst" --directory build "$@"
  ls -l "$packs/made"
}

pack_new() {
  (cd build && find "$1" -type f -newer unpacked ! -path '*/src/Lib.antt') > build/new
  wc -l < build/new
  pack --files-from "$PWD/build/new"
}

slowest() {
  [ -e "$1" ] || return 0
  echo "steps $(wc -l < "$1"), seconds, CPU seconds, peak KiB, command:"
  sort -t, -k1 -rn "$1" | cut -c 1-240 | sed -n "1,${2:-25}p"
}

antt_job() {
  (cd ../antt && rustup toolchain install && rustup target add $musl)
  build_antt
  generate_sources
  bootstrap/mounts/generate.sh
  sha256sum build/cargo/release/antt
  advance parse
  pack cargo/release/antt cargo/antt "${small[@]}" stage1
}

stage1() {
  source bootstrap/steps.sh
  export TIME="/usr/bin/time -a -o $PWD/build/steps.csv -f %e,%U,%M,%C"
  compile_with_antt build/stage1/bootstrap
}

advance() {
  local status=0
  export HOLD=$1 SHARE=${2:-} JOBS=4 room=36GiB
  export -f stage1
  timeout --kill-after 60 330m bash -c stage1 || status=$?
  slowest build/steps.csv
  du -sh build/stage1/* $work/src
  case $status in
    0 | 75) ;;
    124) echo "::warning::Stopped at the time limit before $HOLD";;
    *) tail -n 40 $work/errors || true; exit "$status";;
  esac
}

advance_job() {
  advance "$@"
  if [ "${2:-}" ]; then
    find $work/src -name 'Mir*.antt' -newer build/unpacked | xargs -r -P 4 -n 1 antt check --step-limit 400000000000 > build/checked
    pack_new stage1
  else
    pack cargo/release/antt cargo/antt "${small[@]}" stage1
  fi
}

first_job() {
  advance none
  sha256sum build/stage1/bootstrap
  pack "${small[@]}" stage1/bootstrap
}

plan() {
  local compiler=$1 folder=$2 crate stem step dependency needs
  printf '.DELETE_ON_ERROR:\n'
  for crate in $(crates "$3"); do
    stem=$folder/$(name "$crate") needs=
    for dependency in $(dependencies "$crate"); do
      dependency=$folder/$(name "$dependency")
      needs+=" $dependency.interface $dependency.codegen-interface"
    done
    for step in interface codegen-interface object bodies; do
      printf '%s.%s:%s\n\t@%s/step.sh source_step %s %s %s %s\n' "$stem" "$step" "$needs" "$here" "$compiler" "$folder" "$crate" "$step"
    done
  done
}

files() {
  local crate step
  for crate in $(crates "$2"); do
    for step in "${@:3}"; do echo "$1/$(name "$crate").$step"; done
  done
}

run_plan() {
  local status=0
  export RUN_UNDER="/usr/bin/time -a -o $PWD/build/steps.csv -f %e,%U,%M,%C $here/../sandbox.sh --ro $PWD --rw $PWD/$1 --"
  shift
  timeout --kill-after 60 330m make --jobs 4 --keep-going --file build/plan "$@" || status=$?
  slowest build/steps.csv 40
  [ "$status" = 0 ] || [ "$status" = 124 ]
}

given_job() {
  make_jail
  bash "$here/../fetch.sh" "$packs/given"
  mkdir -p build/given
  mv "$packs/given/rattle/rattle/build/rattle" build/given/rattle
  rm -rf "$packs/given"
  top=compiler/cli/bootstrap
  plan build/given/rattle build/stage1 $top > build/plan
  run_plan build/stage1 $(files build/stage1 $top interface codegen-interface object)
  link build/given/rattle build/stage1 bootstrap
  sha256sum build/stage1/bootstrap
  pack "${small[@]}" stage1/bootstrap
}

interfaces_job() {
  make_jail
  plan build/stage1/bootstrap build/stage2 $top > build/plan
  run_plan build/stage2 $(files build/stage2 $top interface codegen-interface)
  pack "${small[@]}" stage1/bootstrap stage2
}

objects_job() {
  local crate
  make_jail
  plan build/stage1/bootstrap build/stage2 $top > build/plan
  for crate in $(crates $top); do
    echo "$(find "$(dirname "$(root "$crate")")" -name '*.rt' -print0 | xargs -0 cat | wc -c) build/stage2/$(name "$crate").object"
  done | sort -rn | awk -v share="$1" 'BEGIN { split(share, part, "/") } NR % part[2] == part[1] % part[2] { print $2 }' > build/own
  run_plan build/stage2 $(cat build/own)
  pack_new stage2
}

second_job() {
  make_jail
  plan build/stage1/bootstrap build/stage2 $top > build/plan
  run_plan build/stage2 $(files build/stage2 $top interface codegen-interface object)
  source_step build/stage1/bootstrap build/stage2 compiler/antt shims
  step build/stage1/bootstrap build/stage2 rattle imports build/stage2/*.object
  (cd ../antt && rustup toolchain install && rustup target add $musl)
  lay_out_image
  env -C ../antt cargo fetch --target $musl --manifest-path "$PWD/$workspace/Cargo.toml"
  build_image
  link build/stage1/bootstrap build/stage2 rattle --image $image
  sha256sum $image build/stage2/rattle
  pack "${small[@]}" $(realpath --relative-to build $image) stage2/rattle
}

optimize_job() {
  local stage=$1 compiler=build/stage$(($1 - 1))/rattle folder=build/stage$1 crate options=()
  [ "$stage" = 3 ] || options=(-O3 --profile compiler/cli/rattle/profile.txt)
  make_jail
  plan "$compiler" "$folder" $top > build/plan
  run_plan "$folder" $(files "$folder" $top interface codegen-interface bodies)
  crates $top | xargs -P 4 -I {} "$here/step.sh" optimize_crate "$compiler" "$folder" {} "${options[@]}"
  slowest build/steps.csv 40
  link "$compiler" "$folder" rattle --image $image
  (cd "$folder" && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "build/stage$stage.sums"
  grep '/rattle$' "build/stage$stage.sums"
  pack "${small[@]}" $(realpath --relative-to build $image) "stage$stage/rattle" stage*.sums
}

machine
make_room
unpack
git -C .. apply --unidiff-zero --directory rattle "$here/share.patch"
"${job}_job" "$@"
machine
