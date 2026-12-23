#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export PATH="$(bash compiler.sh):$PATH"

if git grep --untracked -nE '(^|[^:"])//' -- '*.blood'; then
  echo "gate: comments are forbidden in blood/" >&2
  exit 1
fi

scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT

blood pkg fetch
blood test
blood check
blood lint > "$scratch/lint" || true
if grep -E ': (warning|error) ' "$scratch/lint"; then
  exit 1
fi
blood build gaiap_main.main -o "$scratch/gaiap"

export PATH="$scratch:$PATH"
cd ..
python3 -B tests/standard.py
for name in worked plates journal book value close flow wheel manage ecdysis attest seal proofs/arithmetic; do
  echo "tests/$name.py"
  python3 -B "tests/$name.py" "$scratch/gaiap"
done
python3 -B tests/speed.py "$scratch/gaiap" "$scratch/speed" 300
echo "gate ok ($(blood --version))"
