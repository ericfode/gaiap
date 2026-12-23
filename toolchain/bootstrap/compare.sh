#!/usr/bin/env bash
set -euo pipefail

stages=$1
made=$2
pinned=$3
summary=${GITHUB_STEP_SUMMARY:-/dev/null}
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT

digest() {
  sha256sum "$1" | cut -d ' ' -f 1
}

rows() {
  local stage
  echo "| Compiler | SHA-256 |"
  echo "|---|---|"
  for stage in 3 4 5; do
    echo "| Stage $stage | \`$(awk '$2 == "./rattle" { print $1 }' "$stages/stage$stage.sums")\` |"
  done
  echo "| Pinned | \`$(digest "$pinned")\` |"
}

fixed_point() {
  local files changed
  files=$(wc -l < "$stages/stage5.sums")
  changed=$(diff "$stages/stage4.sums" "$stages/stage5.sums" | awk '/^[<>]/ { print $3 }' | sort -u)
  if [ -z "$changed" ]; then
    echo "The compiler reproduces itself: stages 4 and 5 agree in all $files files."
  else
    echo "The compiler does not reproduce itself. Files of stages 4 and 5 that differ: $(wc -l <<< "$changed") of $files."
    sed -n '1,20s/^/- /p' <<< "$changed"
  fi
  [ -z "$changed" ]
}

sections() {
  readelf --sections --wide "$1" | sed -nE 's/^ *\[ *[0-9]+\] (\.[^ ]+) +([A-Z_]+) +[0-9a-f]+ ([0-9a-f]+) ([0-9a-f]+) .*/\1 \2 \3 \4/p' | while read -r section kind offset size; do
    [ "$kind" = NOBITS ] || echo "$section $size $(dd if="$1" bs=1M iflag=skip_bytes,count_bytes skip=$((16#$offset)) count=$((16#$size)) status=none | sha256sum | cut -c 1-16)"
  done
}

causes() {
  echo
  echo "Sizes: $(stat --format %s "$made") made, $(stat --format %s "$pinned") pinned."
  echo "Bytes that differ: $(cmp --verbose "$made" "$pinned" 2> /dev/null | wc -l)."
  sections "$made" > "$work/made"
  sections "$pinned" > "$work/pinned"
  echo "Sections that differ: $(diff "$work/made" "$work/pinned" | awk '/^[<>]/ { print $2 }' | sort -u | tr '\n' ' ')"
  strings --bytes 8 "$made" | sort -u > "$work/made"
  strings --bytes 8 "$pinned" | sort -u > "$work/pinned"
  echo "Text only in the made one: $(comm -23 "$work/made" "$work/pinned" | wc -l), only in the pinned one: $(comm -13 "$work/made" "$work/pinned" | wc -l)."
  echo '```'
  comm -3 "$work/made" "$work/pinned" | grep -E '/|\.rs|version' | sed -n 1,20p | cut -c 1-160 || true
  echo '```'
}

compare() {
  local status=0
  rows
  echo
  fixed_point || status=1
  if cmp --silent "$made" "$pinned"; then
    echo "**Equal:** the pinned compiler is byte for byte the one built here."
  else
    echo "**Not equal:** the pinned compiler is not the one built here."
    causes
    status=1
  fi
  return $status
}

status=0
compare > "$work/report" || status=1
tee -a "$summary" < "$work/report"
exit $status
